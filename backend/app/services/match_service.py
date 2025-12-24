"""
Service para gerenciamento de Partidas (Matches).

Regras RAG aplicadas:
- R19: Estrutura de partida com opponent_name, status, etc.
- RF14: Status finalizado bloqueia edições normais
- RF15: Apenas SuperAdmin pode reabrir partida finalizada
- RDB13: Tabela matches com controle de status
- 6.1.2: Fluxo rascunho -> em_revisao -> finalizado
"""

import logging
from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.context import ExecutionContext
from app.core.exceptions import (
    NotFoundError,
    ValidationError,
    ForbiddenError,
)
from app.models.match import Match, MatchStatus, MatchType
from app.models.team import Team
from app.schemas.matches import MatchCreate, MatchUpdate, MatchStatusUpdate

logger = logging.getLogger(__name__)


class MatchService:
    """
    Service de Partidas.
    Ref: R19, RF14, RF15, RDB13, 6.1.2
    """

    def __init__(self, db: AsyncSession, context: ExecutionContext):
        self.db = db
        self.context = context

    async def get_all(
        self,
        *,
        team_id: Optional[UUID] = None,
        season_id: Optional[UUID] = None,
        status: Optional[MatchStatus] = None,
        include_deleted: bool = False,
        page: int = 1,
        size: int = 20,
    ) -> tuple[list[Match], int]:
        """
        Lista partidas com filtros.
        Ref: RDB14 - Paginação padrão
        """
        query = select(Match).where(
            Match.organization_id == self.context.organization_id
        )

        if not include_deleted:
            query = query.where(Match.deleted_at.is_(None))

        if team_id:
            query = query.where(Match.team_id == team_id)

        if season_id:
            query = query.where(Match.season_id == season_id)

        if status:
            query = query.where(Match.status == status)

        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total = await self.db.scalar(count_query) or 0

        # Paginate
        query = query.order_by(Match.match_date.desc())
        query = query.offset((page - 1) * size).limit(size)

        result = await self.db.execute(query)
        matches = list(result.scalars().all())

        logger.info(
            f"Listed {len(matches)} matches for org {self.context.organization_id}"
        )
        return matches, total

    async def get_by_id(
        self,
        match_id: UUID,
        *,
        include_deleted: bool = False,
        with_events: bool = False,
    ) -> Match:
        """
        Busca partida por ID.
        Ref: RDB2 - UUID como PK
        """
        query = select(Match).where(
            and_(
                Match.id == match_id,
                Match.organization_id == self.context.organization_id,
            )
        )

        if not include_deleted:
            query = query.where(Match.deleted_at.is_(None))

        if with_events:
            query = query.options(selectinload(Match.events))

        result = await self.db.execute(query)
        match = result.scalar_one_or_none()

        if not match:
            raise NotFoundError(f"Match {match_id} not found")

        return match

    async def create(self, data: MatchCreate) -> Match:
        """
        Cria nova partida.
        Ref: R19 - Partida inicia com status 'rascunho'
        Ref: RF6 - Partida vinculada a team que tem season e organization
        """
        # Buscar team para obter season_id e organization_id
        team_query = select(Team).where(Team.id == data.team_id)
        team_result = await self.db.execute(team_query)
        team = team_result.scalar_one_or_none()

        if not team:
            raise NotFoundError(f"Team {data.team_id} not found")

        if team.organization_id != self.context.organization_id:
            raise ForbiddenError("Team belongs to another organization")

        match = Match(
            organization_id=team.organization_id,
            season_id=team.season_id,
            team_id=team.id,
            match_date=data.match_date,
            opponent_name=data.opponent_name,
            match_type=data.match_type,
            is_home=data.is_home,
            location=data.location,
            status=MatchStatus.rascunho,  # R19: Status inicial
        )

        self.db.add(match)
        await self.db.flush()
        await self.db.refresh(match)

        logger.info(
            f"Created match {match.id} for team {team.id} "
            f"by user {self.context.user_id}"
        )
        return match

    async def update(self, match_id: UUID, data: MatchUpdate) -> Match:
        """
        Atualiza partida.
        Ref: RF14 - Não pode editar se status == finalizado (exceto SuperAdmin)
        """
        match = await self.get_by_id(match_id)

        # RF14: Verificar se pode editar
        if match.status == MatchStatus.finalizado:
            if not self.context.is_superadmin:
                raise ForbiddenError(
                    "Cannot edit finalized match. Only SuperAdmin can reopen."
                )

        # Atualizar campos fornecidos
        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(match, field, value)

        await self.db.flush()
        await self.db.refresh(match)

        logger.info(
            f"Updated match {match_id} by user {self.context.user_id}"
        )
        return match

    async def update_status(
        self,
        match_id: UUID,
        data: MatchStatusUpdate,
    ) -> Match:
        """
        Atualiza status da partida.
        Ref: 6.1.2 - Fluxo de status
        Ref: RF14/RF15 - Regras de transição
        
        Transições permitidas:
        - rascunho -> em_revisao: Treinador ou superior
        - em_revisao -> finalizado: Admin ou SuperAdmin
        - em_revisao -> rascunho: Admin (voltar para correções)
        - finalizado -> em_revisao: APENAS SuperAdmin (reopen)
        """
        match = await self.get_by_id(match_id)
        old_status = match.status
        new_status = data.status

        # Validar transição
        self._validate_status_transition(match, new_status, data.admin_note)

        # Aplicar mudança
        match.status = new_status

        if new_status == MatchStatus.finalizado:
            match.finalized_at = datetime.utcnow()
        elif new_status == MatchStatus.em_revisao and old_status == MatchStatus.finalizado:
            # RF15: Reopen
            match.reopened_at = datetime.utcnow()
            match.admin_note = data.admin_note

        await self.db.flush()
        await self.db.refresh(match)

        logger.info(
            f"Match {match_id} status changed: {old_status} -> {new_status} "
            f"by user {self.context.user_id}"
        )
        return match

    def _validate_status_transition(
        self,
        match: Match,
        new_status: MatchStatus,
        admin_note: Optional[str],
    ) -> None:
        """
        Valida transição de status.
        Ref: 6.1.2, RF14, RF15
        """
        old_status = match.status

        # Mesma status = noop
        if old_status == new_status:
            return

        # RF15: Reabrir partida finalizada requer SuperAdmin + justificativa
        if old_status == MatchStatus.finalizado:
            if not self.context.is_superadmin:
                raise ForbiddenError(
                    "Only SuperAdmin can reopen finalized matches"
                )
            if not admin_note:
                raise ValidationError(
                    "admin_note is required when reopening finalized match"
                )
            if new_status != MatchStatus.em_revisao:
                raise ValidationError(
                    "Finalized match can only be reopened to 'em_revisao'"
                )
            return

        # Transições válidas de rascunho
        if old_status == MatchStatus.rascunho:
            if new_status not in [MatchStatus.em_revisao]:
                raise ValidationError(
                    f"Invalid transition: {old_status} -> {new_status}"
                )
            return

        # Transições válidas de em_revisao
        if old_status == MatchStatus.em_revisao:
            if new_status not in [MatchStatus.rascunho, MatchStatus.finalizado]:
                raise ValidationError(
                    f"Invalid transition: {old_status} -> {new_status}"
                )
            # Voltar para rascunho requer admin_note
            if new_status == MatchStatus.rascunho and not admin_note:
                raise ValidationError(
                    "admin_note is required when reverting to rascunho"
                )
            return

        raise ValidationError(f"Invalid transition: {old_status} -> {new_status}")

    async def soft_delete(
        self,
        match_id: UUID,
        reason: str,
    ) -> Match:
        """
        Soft delete de partida.
        Ref: RDB3 - Soft delete com deleted_at e deleted_reason
        """
        match = await self.get_by_id(match_id)

        if match.status == MatchStatus.finalizado and not self.context.is_superadmin:
            raise ForbiddenError("Cannot delete finalized match")

        match.deleted_at = datetime.utcnow()
        match.deleted_reason = reason

        await self.db.flush()
        await self.db.refresh(match)

        logger.info(
            f"Soft deleted match {match_id} by user {self.context.user_id}: {reason}"
        )
        return match

    async def restore(self, match_id: UUID) -> Match:
        """
        Restaura partida deletada.
        Ref: RDB3 - Restauração via nullify de deleted_at
        """
        match = await self.get_by_id(match_id, include_deleted=True)

        if match.deleted_at is None:
            raise ValidationError("Match is not deleted")

        match.deleted_at = None
        match.deleted_reason = None

        await self.db.flush()
        await self.db.refresh(match)

        logger.info(
            f"Restored match {match_id} by user {self.context.user_id}"
        )
        return match

    async def get_by_team_and_date(
        self,
        team_id: UUID,
        match_date,
    ) -> Optional[Match]:
        """
        Busca partida por time e data (para evitar duplicatas).
        """
        query = select(Match).where(
            and_(
                Match.team_id == team_id,
                Match.match_date == match_date,
                Match.deleted_at.is_(None),
            )
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
