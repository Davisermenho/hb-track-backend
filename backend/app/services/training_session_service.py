"""
Service para gerenciamento de Sessões de Treino (Training Sessions).

Regras RAG aplicadas:
- R18: Estrutura de sessão de treino
- R40: Janelas de edição (10 min autor, 24h superior, admin com nota)
- RDB3: Soft delete
- RDB14: Paginação padrão
"""

import logging
from datetime import datetime, timedelta
from typing import Optional
from uuid import UUID

from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.context import ExecutionContext
from app.core.exceptions import (
    NotFoundError,
    ValidationError,
    ForbiddenError,
)
from app.models.training_session import TrainingSession
from app.models.team import Team
from app.schemas.training_sessions import (
    TrainingSessionCreate,
    TrainingSessionUpdate,
)

logger = logging.getLogger(__name__)


class TrainingSessionService:
    """
    Service de Sessões de Treino.
    Ref: R18, R40, RDB3, RDB14
    """

    # R40: Janelas de edição
    AUTHOR_EDIT_WINDOW_MINUTES = 10
    SUPERIOR_EDIT_WINDOW_HOURS = 24

    def __init__(self, db: AsyncSession, context: ExecutionContext):
        self.db = db
        self.context = context

    async def get_all(
        self,
        *,
        team_id: Optional[UUID] = None,
        season_id: Optional[UUID] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        include_deleted: bool = False,
        page: int = 1,
        size: int = 20,
    ) -> tuple[list[TrainingSession], int]:
        """
        Lista sessões de treino com filtros.
        Ref: RDB14 - Paginação padrão
        """
        query = select(TrainingSession).where(
            TrainingSession.organization_id == self.context.organization_id
        )

        if not include_deleted:
            query = query.where(TrainingSession.deleted_at.is_(None))

        if team_id:
            query = query.where(TrainingSession.team_id == team_id)

        if season_id:
            query = query.where(TrainingSession.season_id == season_id)

        if start_date:
            query = query.where(TrainingSession.session_date >= start_date)

        if end_date:
            query = query.where(TrainingSession.session_date <= end_date)

        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total = await self.db.scalar(count_query) or 0

        # Paginate
        query = query.order_by(TrainingSession.session_date.desc())
        query = query.offset((page - 1) * size).limit(size)

        result = await self.db.execute(query)
        sessions = list(result.scalars().all())

        logger.info(
            f"Listed {len(sessions)} training sessions for org {self.context.organization_id}"
        )
        return sessions, total

    async def get_by_id(
        self,
        session_id: UUID,
        *,
        include_deleted: bool = False,
    ) -> TrainingSession:
        """
        Busca sessão de treino por ID.
        """
        query = select(TrainingSession).where(
            and_(
                TrainingSession.id == session_id,
                TrainingSession.organization_id == self.context.organization_id,
            )
        )

        if not include_deleted:
            query = query.where(TrainingSession.deleted_at.is_(None))

        result = await self.db.execute(query)
        session = result.scalar_one_or_none()

        if not session:
            raise NotFoundError(f"Training session {session_id} not found")

        return session

    async def create(self, data: TrainingSessionCreate) -> TrainingSession:
        """
        Cria nova sessão de treino.
        Ref: R18 - Sessão vinculada a team -> season -> organization
        """
        # Buscar team para obter season_id e organization_id
        team_query = select(Team).where(Team.id == data.team_id)
        team_result = await self.db.execute(team_query)
        team = team_result.scalar_one_or_none()

        if not team:
            raise NotFoundError(f"Team {data.team_id} not found")

        if team.organization_id != self.context.organization_id:
            raise ForbiddenError("Team belongs to another organization")

        session = TrainingSession(
            organization_id=team.organization_id,
            season_id=team.season_id,
            team_id=team.id,
            session_date=data.session_date,
            duration_minutes=data.duration_minutes,
            session_type=data.session_type,
            location=data.location,
            notes=data.notes,
            created_by=self.context.user_id,
        )

        self.db.add(session)
        await self.db.flush()
        await self.db.refresh(session)

        logger.info(
            f"Created training session {session.id} for team {team.id} "
            f"by user {self.context.user_id}"
        )
        return session

    async def update(
        self,
        session_id: UUID,
        data: TrainingSessionUpdate,
    ) -> TrainingSession:
        """
        Atualiza sessão de treino.
        Ref: R40 - Janelas de edição
        """
        session = await self.get_by_id(session_id)

        # R40: Verificar janela de edição
        self._validate_edit_permission(session, data)

        # Atualizar campos fornecidos
        update_data = data.model_dump(exclude_unset=True, exclude={"admin_note"})
        for field, value in update_data.items():
            setattr(session, field, value)

        # Se houver admin_note, registrar
        if data.admin_note:
            session.admin_note = data.admin_note

        await self.db.flush()
        await self.db.refresh(session)

        logger.info(
            f"Updated training session {session_id} by user {self.context.user_id}"
        )
        return session

    def _validate_edit_permission(
        self,
        session: TrainingSession,
        data: TrainingSessionUpdate,
    ) -> None:
        """
        Valida permissão de edição conforme R40.
        
        R40: Janelas de edição para sessões de treino:
        - Autor: 10 minutos após criação
        - Superior (coordenador/admin): 24 horas após criação
        - Admin com nota: sempre, mas requer justificativa
        """
        now = datetime.utcnow()
        created_at = session.created_at
        is_author = session.created_by == self.context.user_id

        # Calcular janelas
        author_window_end = created_at + timedelta(minutes=self.AUTHOR_EDIT_WINDOW_MINUTES)
        superior_window_end = created_at + timedelta(hours=self.SUPERIOR_EDIT_WINDOW_HOURS)

        # Autor dentro da janela de 10 minutos
        if is_author and now <= author_window_end:
            return

        # Superior dentro da janela de 24 horas
        if self.context.role in ["admin", "coordinator"] and now <= superior_window_end:
            return

        # Admin/SuperAdmin com nota
        if self.context.is_superadmin or self.context.role == "admin":
            if data.admin_note:
                return
            raise ForbiddenError(
                "Edit window expired. Admin note is required for late edits."
            )

        # Fora de todas as janelas
        raise ForbiddenError(
            "Edit window expired. Contact an administrator."
        )

    async def soft_delete(
        self,
        session_id: UUID,
        reason: str,
    ) -> TrainingSession:
        """
        Soft delete de sessão de treino.
        Ref: RDB3 - Soft delete
        """
        session = await self.get_by_id(session_id)

        session.deleted_at = datetime.utcnow()
        session.deleted_reason = reason

        await self.db.flush()
        await self.db.refresh(session)

        logger.info(
            f"Soft deleted training session {session_id} by user {self.context.user_id}: {reason}"
        )
        return session

    async def restore(self, session_id: UUID) -> TrainingSession:
        """
        Restaura sessão de treino deletada.
        Ref: RDB3 - Restore
        """
        session = await self.get_by_id(session_id, include_deleted=True)

        if session.deleted_at is None:
            raise ValidationError("Training session is not deleted")

        session.deleted_at = None
        session.deleted_reason = None

        await self.db.flush()
        await self.db.refresh(session)

        logger.info(
            f"Restored training session {session_id} by user {self.context.user_id}"
        )
        return session

    async def get_by_team_and_date(
        self,
        team_id: UUID,
        session_date: datetime,
    ) -> Optional[TrainingSession]:
        """
        Busca sessão por time e data (para evitar duplicatas no mesmo dia).
        """
        # Busca sessões no mesmo dia
        start_of_day = session_date.replace(hour=0, minute=0, second=0, microsecond=0)
        end_of_day = start_of_day + timedelta(days=1)

        query = select(TrainingSession).where(
            and_(
                TrainingSession.team_id == team_id,
                TrainingSession.session_date >= start_of_day,
                TrainingSession.session_date < end_of_day,
                TrainingSession.deleted_at.is_(None),
            )
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
