"""
Router para sessões de treino (Training Sessions).

FASE 5 - Implementação completa.

Regras aplicáveis:
- R18: Treinos são eventos operacionais, editáveis dentro dos limites do sistema.
- R22: Dados de treino são métricas operacionais e não substituem estatísticas primárias de jogo.
- R40: Limite temporal de edição (10min autor; até 24h perfil superior; >24h somente leitura).
- R25/R26: Permissões por papel e escopo.
- RF5.2: Temporada interrompida bloqueia criação/edição.
- R29/R33: Sem DELETE físico; histórico com rastro.
"""

import logging
from datetime import datetime
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_current_context, require_role
from app.core.context import ExecutionContext
from app.core.db import get_db
from app.schemas.training_sessions import (
    TrainingSession,
    TrainingSessionCreate,
    TrainingSessionUpdate,
    TrainingSessionPaginatedResponse,
)
from app.schemas.error import ErrorResponse
from app.services.training_session_service import TrainingSessionService

logger = logging.getLogger(__name__)

router = APIRouter(
    tags=["training-sessions"],
)


@router.get(
    "",
    response_model=TrainingSessionPaginatedResponse,
    summary="Lista sessões de treino",
    responses={
        200: {"description": "Lista paginada de sessões"},
        401: {"description": "Token inválido ou ausente", "model": ErrorResponse},
        403: {"description": "Permissão insuficiente", "model": ErrorResponse},
    },
)
async def list_training_sessions(
    team_id: Optional[UUID] = Query(None, description="Filtrar por time"),
    season_id: Optional[UUID] = Query(None, description="Filtrar por temporada"),
    start_date: Optional[datetime] = Query(None, description="Data inicial"),
    end_date: Optional[datetime] = Query(None, description="Data final"),
    page: int = Query(default=1, ge=1, description="Número da página"),
    limit: int = Query(default=50, ge=1, le=100, description="Itens por página"),
    db: AsyncSession = Depends(get_db),
    context: ExecutionContext = Depends(get_current_context),
):
    """
    Lista paginada de sessões de treino.

    **Regras**: R25/R26 (permissões por papel)
    - Ref: RDB14 - Paginação padrão

    **Filtros disponíveis:**
    - team_id: Filtrar por time
    - season_id: Filtrar por temporada
    - start_date/end_date: Filtros de data
    """
    service = TrainingSessionService(db, context)
    sessions, total = await service.get_all(
        team_id=team_id,
        season_id=season_id,
        start_date=start_date,
        end_date=end_date,
        page=page,
        size=limit,
    )

    pages = (total + limit - 1) // limit if total > 0 else 0

    return TrainingSessionPaginatedResponse(
        items=sessions,
        total=total,
        page=page,
        limit=limit,
        pages=pages,
    )


@router.post(
    "",
    response_model=TrainingSession,
    status_code=status.HTTP_201_CREATED,
    summary="Cria sessão de treino",
    responses={
        201: {"description": "Sessão criada com sucesso"},
        401: {"description": "Token inválido ou ausente", "model": ErrorResponse},
        403: {"description": "Permissão insuficiente", "model": ErrorResponse},
        404: {"description": "Time não encontrado", "model": ErrorResponse},
    },
)
async def create_training_session(
    payload: TrainingSessionCreate,
    db: AsyncSession = Depends(get_db),
    context: ExecutionContext = Depends(require_role(["admin", "coach"])),
):
    """
    Cria uma nova sessão de treino (evento operacional).

    **Regras**:
    - R18: Treinos são eventos operacionais.
    - R22: Métricas operacionais, não substituem estatísticas de jogo.
    - R25/R26: Permissões por papel e escopo.
    """
    service = TrainingSessionService(db, context)
    session = await service.create(payload)
    await db.commit()
    await db.refresh(session)

    return TrainingSession.model_validate(session)


@router.get(
    "/{training_session_id}",
    response_model=TrainingSession,
    summary="Obtém sessão de treino por ID",
    responses={
        200: {"description": "Detalhes da sessão"},
        401: {"description": "Token inválido ou ausente", "model": ErrorResponse},
        404: {"description": "Sessão não encontrada", "model": ErrorResponse},
    },
)
async def get_training_session_by_id(
    training_session_id: UUID,
    db: AsyncSession = Depends(get_db),
    context: ExecutionContext = Depends(get_current_context),
):
    """
    Retorna detalhes de uma sessão de treino específica.

    **Regras**: R25/R26 (permissões por papel e escopo).
    """
    service = TrainingSessionService(db, context)
    session = await service.get_by_id(training_session_id)

    return TrainingSession.model_validate(session)


@router.patch(
    "/{training_session_id}",
    response_model=TrainingSession,
    summary="Atualiza sessão de treino",
    responses={
        200: {"description": "Sessão atualizada com sucesso"},
        401: {"description": "Token inválido ou ausente", "model": ErrorResponse},
        403: {"description": "Janela de edição expirada (R40)", "model": ErrorResponse},
        404: {"description": "Sessão não encontrada", "model": ErrorResponse},
    },
)
async def update_training_session(
    training_session_id: UUID,
    payload: TrainingSessionUpdate,
    db: AsyncSession = Depends(get_db),
    context: ExecutionContext = Depends(require_role(["admin", "coach"])),
):
    """
    Atualiza campos editáveis de uma sessão de treino.

    **Regras de edição (R40)**:
    - ≤10 minutos: autor pode editar livremente.
    - >10 min e ≤24h: exige perfil superior (admin/coordinator).
    - >24h: exige admin_note obrigatório para justificar edição tardia.

    **Outras regras**:
    - R25/R26: Permissões por papel e escopo.
    """
    service = TrainingSessionService(db, context)
    session = await service.update(training_session_id, payload)
    await db.commit()
    await db.refresh(session)

    return TrainingSession.model_validate(session)


@router.delete(
    "/{training_session_id}",
    response_model=TrainingSession,
    summary="Exclui sessão de treino",
    responses={
        200: {"description": "Sessão excluída (soft delete)"},
        401: {"description": "Token inválido ou ausente", "model": ErrorResponse},
        403: {"description": "Permissão insuficiente", "model": ErrorResponse},
        404: {"description": "Sessão não encontrada", "model": ErrorResponse},
    },
)
async def delete_training_session(
    training_session_id: UUID,
    reason: str = Query(..., min_length=5, description="Motivo da exclusão"),
    db: AsyncSession = Depends(get_db),
    context: ExecutionContext = Depends(require_role(["admin"])),
):
    """
    Soft delete de sessão de treino.
    
    **Regras**:
    - R29/R33: Sem DELETE físico, histórico com rastro
    - RDB3: Soft delete com deleted_at e deleted_reason
    """
    service = TrainingSessionService(db, context)
    session = await service.soft_delete(training_session_id, reason)
    await db.commit()
    await db.refresh(session)

    return TrainingSession.model_validate(session)


@router.post(
    "/{training_session_id}/restore",
    response_model=TrainingSession,
    summary="Restaura sessão de treino",
    responses={
        200: {"description": "Sessão restaurada"},
        401: {"description": "Token inválido ou ausente", "model": ErrorResponse},
        403: {"description": "Permissão insuficiente", "model": ErrorResponse},
        404: {"description": "Sessão não encontrada", "model": ErrorResponse},
        422: {"description": "Sessão não está excluída", "model": ErrorResponse},
    },
)
async def restore_training_session(
    training_session_id: UUID,
    db: AsyncSession = Depends(get_db),
    context: ExecutionContext = Depends(require_role(["admin"])),
):
    """
    Restaura sessão de treino excluída.
    
    **Regras**: RDB3 - Restore via nullify de deleted_at
    """
    service = TrainingSessionService(db, context)
    session = await service.restore(training_session_id)
    await db.commit()
    await db.refresh(session)

    return TrainingSession.model_validate(session)
