"""
Service Season - Lógica de negócio para temporadas.
Regras: RF4, RF5, RF5.1, RF5.2, R37
"""

from typing import Optional
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.season import Season
from app.schemas.seasons import SeasonCreate, SeasonUpdate


class SeasonService:
    """
    Service para operações de Season.

    Fronteira de transação: chamador (route) controla commit/rollback.
    """

    def __init__(self, db: Session):
        self.db = db

    def list_seasons(
        self,
        organization_id: UUID,
        *,
        page: int = 1,
        limit: int = 50,
        include_deleted: bool = False,
    ) -> tuple[list[Season], int]:
        """
        Lista temporadas com paginação.
        Regras: R25/R26 (filtro por organização implícito)
        """
        query = select(Season).where(Season.organization_id == str(organization_id))

        if not include_deleted:
            query = query.where(Season.deleted_at.is_(None))

        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total = self.db.scalar(count_query) or 0

        # Paginate
        query = query.offset((page - 1) * limit).limit(limit)
        query = query.order_by(Season.created_at.desc())

        results = self.db.scalars(query).all()
        return list(results), total

    def get_by_id(self, season_id: UUID) -> Optional[Season]:
        """Busca temporada por ID."""
        return self.db.get(Season, str(season_id))

    def create(self, data: SeasonCreate, organization_id: UUID, membership_id: Optional[UUID] = None) -> Season:
        """
        Cria nova temporada.

        Regras:
        - RF4: temporada criada no status "planejada"
        - RDB8: starts_at < ends_at (validado pelo DB)
        """
        # Para testes, usar membership_id dummy se não fornecido
        if membership_id is None:
            membership_id = UUID("00000000-0000-0000-0000-000000000000")
        
        season = Season(
            organization_id=str(organization_id),
            created_by_membership_id=str(membership_id),
            year=data.year,
            name=data.name,
            starts_at=data.start_date,
            ends_at=data.end_date,
        )
        self.db.add(season)
        self.db.flush()  # Gera ID sem commit (transação do chamador)
        return season

    def update(self, season: Season, data: SeasonUpdate) -> Season:
        """
        Atualiza temporada.

        Regras:
        - RF5: edição permitida
        - RF5.2: NÃO editar se interrompida
        - R37: edição pós-encerramento exigiria auditoria (não implementado ainda)

        Raises:
            ValueError("season_locked"): se temporada interrompida
        """
        if season.interrupted_at is not None:
            raise ValueError("season_locked")

        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            # Mapear start_date/end_date para starts_at/ends_at
            if field == "start_date":
                season.starts_at = value
            elif field == "end_date":
                season.ends_at = value
            else:
                setattr(season, field, value)

        self.db.flush()
        return season

    def interrupt(self, season: Season, reason: str) -> Season:
        """
        Interrompe temporada ativa (RF5.2).

        Regras:
        - RF5.2: só temporada "ativa" pode ser interrompida
        - 6.1.1: transição ativa -> interrompida

        Raises:
            ValueError("invalid_state_transition"): se não estiver ativa
        """
        from datetime import datetime, timezone

        if season.status != "ativa":
            raise ValueError("invalid_state_transition")

        season.interrupted_at = datetime.now(timezone.utc)
        # TODO (Fase 6): Registrar audit_log
        # TODO (Fase 5.3): Cancelar jogos futuros

        self.db.flush()
        return season

    def cancel(self, season: Season, reason: str) -> Season:
        """
        Cancela temporada planejada (RF5.1).

        Regras:
        - RF5.1: só temporada "planejada" sem dados vinculados
        - 6.1.1: transição planejada -> cancelada

        Raises:
            ValueError("invalid_state_transition"): se não estiver planejada
            ValueError("season_has_linked_data"): se houver dados vinculados
        """
        from datetime import datetime, timezone

        if season.status != "planejada":
            raise ValueError("invalid_state_transition")

        if self._has_linked_data(season.id):
            raise ValueError("season_has_linked_data")

        season.canceled_at = datetime.now(timezone.utc)
        self.db.flush()
        return season

    def _has_linked_data(self, season_id: UUID) -> bool:
        """
        Verifica se temporada tem dados vinculados.
        TODO: Implementar verificação real quando Team model existir.
        """
        # Por enquanto, retorna False (será implementado com Teams)
        return False
