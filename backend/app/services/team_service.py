"""
Service Team - Lógica de negócio para equipes.

Regras:
- RF6: Criação de equipe vinculada à temporada
- RF7: Associação treinador-equipe (⚠️ pendente migration coach_membership_id)
- RF8: Soft delete de equipe (⚠️ pendente migration deleted_at)
- RDB4: deleted_at obrigatório (⚠️ pendente migration)
- R25/R26: Permissões por papel
- R34: Contexto organizacional obrigatório
"""

from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.team import Team
from app.models.season import Season


class TeamService:
    """
    Service para operações de Team.

    Fronteira de transação: chamador (route) controla commit/rollback.
    
    Regras implementadas:
    - RF6: Criação de equipe (dirigente/coordenador)
    - RF7: Troca de treinador responsável
    - RF8: Encerramento/soft delete de equipes
    - RDB4: Exclusão lógica obrigatória
    - R34: Escopo organizacional
    
    Constraints (DB):
    - UNIQUE(season_id, category_id, name)
    """

    def __init__(self, db: Session):
        self.db = db

    # ═══════════════════════════════════════════════════════════════════
    # Operações de Leitura
    # ═══════════════════════════════════════════════════════════════════

    def list_teams(
        self,
        organization_id: UUID,
        *,
        season_id: Optional[UUID] = None,
        page: int = 1,
        limit: int = 50,
        include_deleted: bool = False,
    ) -> tuple[list[Team], int]:
        """
        Lista equipes da organização.
        
        Regras: R25/R26
        
        Args:
            organization_id: UUID da organização (R34)
            season_id: Filtrar por temporada (opcional)
            page: Página atual (≥1)
            limit: Itens por página (1-100)
            include_deleted: Incluir soft-deleted (default False)
            
        Returns:
            Tupla (lista de teams, total de registros)
        """
        query = select(Team).where(Team.organization_id == organization_id)
        
        if season_id:
            query = query.where(Team.season_id == season_id)
        
        # Filtro soft delete (RDB4)
        # TODO: Habilitar após migration adicionar deleted_at
        # if not include_deleted:
        #     query = query.where(Team.deleted_at.is_(None))

        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total = self.db.scalar(count_query) or 0

        # Ordenação e paginação
        query = query.offset((page - 1) * limit).limit(limit)
        query = query.order_by(Team.created_at.desc())

        results = self.db.scalars(query).all()
        return list(results), total

    def get_by_id(self, team_id: UUID) -> Optional[Team]:
        """Busca equipe por ID."""
        return self.db.get(Team, team_id)

    def get_by_season_category_name(
        self,
        season_id: UUID,
        category_id: int,
        name: str,
    ) -> Optional[Team]:
        """
        Busca equipe por constraint única (season_id, category_id, name).
        
        Útil para verificar duplicidade antes de criar.
        
        Args:
            season_id: UUID da temporada
            category_id: ID da categoria
            name: Nome da equipe
            
        Returns:
            Team ou None se não encontrada
        """
        query = select(Team).where(
            Team.season_id == season_id,
            Team.category_id == category_id,
            Team.name == name,
        )
        return self.db.scalar(query)

    # ═══════════════════════════════════════════════════════════════════
    # Operações de Escrita
    # ═══════════════════════════════════════════════════════════════════

    def create(
        self,
        name: str,
        organization_id: UUID,
        season_id: UUID,
        category_id: Optional[int] = None,
        coach_membership_id: Optional[UUID] = None,
        created_by_membership_id: Optional[UUID] = None,
    ) -> Team:
        """
        Cria nova equipe.
        
        Regras:
        - RF6: Equipe vinculada à temporada
        - RF7: Coach opcional na criação
        
        Args:
            name: Nome da equipe
            organization_id: UUID da organização (R34)
            season_id: UUID da temporada
            category_id: ID da categoria (opcional)
            coach_membership_id: UUID do treinador (RF7, opcional)
            created_by_membership_id: UUID de quem está criando (auditoria)
        
        Returns:
            Team criada
            
        Raises:
            ValueError("season_not_found"): se temporada não existe
            ValueError("season_locked"): se temporada interrompida (RF5.2)
        """
        # Verificar temporada
        season = self.db.get(Season, season_id)
        if not season:
            raise ValueError("season_not_found")
        
        # RF5.2: Verificar se temporada está interrompida
        if season.interrupted_at is not None:
            raise ValueError("season_locked")
        
        # Preparar dados do team
        team_data = {
            "name": name,
            "organization_id": organization_id,
            "season_id": season_id,
        }
        
        # Campos opcionais
        if category_id is not None:
            team_data["category_id"] = category_id
        
        if created_by_membership_id is not None:
            team_data["created_by_membership_id"] = created_by_membership_id
        
        # TODO: RF7 - Habilitar após migration
        # if coach_membership_id is not None:
        #     team_data["coach_membership_id"] = coach_membership_id
        
        # TODO: Habilitar após migration
        # team_data["is_active"] = True
        
        team = Team(**team_data)
        self.db.add(team)
        self.db.flush()
        return team

    def update(self, team: Team, **kwargs) -> Team:
        """
        Atualiza equipe.
        
        Regras:
        - RF7: Pode alterar coach_membership_id
        """
        for field, value in kwargs.items():
            if hasattr(team, field) and value is not None:
                setattr(team, field, value)
        
        self.db.flush()
        return team

    # ═══════════════════════════════════════════════════════════════════
    # RF7: Associação Treinador-Equipe
    # ═══════════════════════════════════════════════════════════════════

    def assign_coach(self, team: Team, coach_membership_id: UUID) -> Team:
        """
        Associa treinador à equipe (RF7).
        
        Regras:
        - RF7: Treinador deve ter membership ativo
        
        TODO: Validar se membership é de papel COACH
        """
        team.coach_membership_id = coach_membership_id
        self.db.flush()
        return team

    # ═══════════════════════════════════════════════════════════════════
    # RF8/RDB4: Soft Delete
    # ═══════════════════════════════════════════════════════════════════

    def soft_delete(self, team: Team) -> Team:
        """
        Soft delete (RF8/RDB4).
        
        Regras:
        - R29: Sem delete físico
        - RDB4: deleted_at obrigatório
        """
        team.deleted_at = datetime.now(timezone.utc)
        team.is_active = False
        self.db.flush()
        return team

    # ═══════════════════════════════════════════════════════════════════
    # Métodos Auxiliares
    # ═══════════════════════════════════════════════════════════════════

    def _check_season_locked(self, season_id: UUID) -> None:
        """Verifica se temporada está bloqueada (RF5.2)."""
        season = self.db.get(Season, season_id)
        if season and season.interrupted_at:
            raise ValueError("season_locked")

    def restore(self, team: Team) -> Team:
        """
        Restaura equipe soft-deleted.
        
        Uso administrativo com auditoria.
        """
        team.deleted_at = None
        team.is_active = True
        self.db.flush()
        return team

    def count_by_season(self, season_id: UUID) -> int:
        """
        Conta equipes em uma temporada.
        
        Útil para validações (ex: RF5.1 - temporada tem dados vinculados).
        """
        query = select(func.count()).select_from(Team).where(
            Team.season_id == season_id
        )
        return self.db.scalar(query) or 0

    def exists_in_organization(self, team_id: UUID, organization_id: UUID) -> bool:
        """
        Verifica se equipe pertence à organização.
        
        Útil para validação de permissões (R25/R26).
        """
        query = select(func.count()).select_from(Team).where(
            Team.id == team_id,
            Team.organization_id == organization_id,
        )
        return (self.db.scalar(query) or 0) > 0
