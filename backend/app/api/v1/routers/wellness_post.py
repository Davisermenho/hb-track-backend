"""
Router para wellness pós-treino (Wellness Post).

Regras aplicáveis:
- R22: Dados de treino são métricas operacionais.
- R40: Limite temporal de edição (10min autor; até 24h perfil superior; >24h somente leitura).
- R25/R26: Permissões por papel e escopo.
- RF5.2: Temporada interrompida bloqueia criação/edição.
- R29/R33: Sem DELETE físico; histórico com rastro.

Constraints:
- UNIQUE (session_id, athlete_id): 1 wellness pós por atleta por sessão.

Regra técnica:
- internal_load = minutes × rpe (calculado por trigger no banco).
"""

from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.schemas.wellness import (
    WellnessPost,
    WellnessPostCreate,
    WellnessPostUpdate,
)

router = APIRouter(tags=["wellness_post"])


@router.get(
    "/training_sessions/{training_session_id}/wellness_post",
    response_model=List[WellnessPost],
    summary="Lista wellness pós-treino da sessão",
    responses={
        200: {"description": "Lista de wellness pós-treino"},
        401: {"description": "Token inválido ou ausente"},
        403: {"description": "Permissão insuficiente"},
        404: {"description": "Sessão não encontrada"},
    },
)
def list_wellness_post_by_session(
    training_session_id: UUID,
    db: Session = Depends(get_db),
    athlete_id: Optional[UUID] = Query(default=None, description="Filtrar por atleta"),
):
    """
    Retorna lista de registros de wellness pós-treino para uma sessão.

    **Regras**: R22 (métricas operacionais), R25/R26 (permissões).

    **Erros mapeados**:
    - 403 permission_denied: Permissão insuficiente.
    - 404 not_found: Sessão não encontrada.
    """
    # TODO: Verificar se sessão existe → 404 se não
    # TODO: Verificar permissões R25/R26
    # TODO: Listar wellness pós com filtro opcional
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Endpoint não implementado",
    )


@router.post(
    "/training_sessions/{training_session_id}/wellness_post",
    response_model=WellnessPost,
    status_code=status.HTTP_201_CREATED,
    summary="Registra wellness pós-treino",
    responses={
        201: {"description": "Wellness pós-treino registrado com sucesso"},
        401: {"description": "Token inválido ou ausente"},
        403: {"description": "Permissão insuficiente"},
        404: {"description": "Sessão não encontrada"},
        409: {"description": "Conflito (duplicidade ou temporada bloqueada)"},
        422: {"description": "Erro de validação"},
    },
)
def add_wellness_post_to_session(
    training_session_id: UUID,
    payload: WellnessPostCreate,
    db: Session = Depends(get_db),
):
    """
    Cria registro de wellness pós-treino para um atleta.
    O campo `internal_load` é calculado automaticamente: `minutes × rpe`.

    **Regras**:
    - R22: Métricas operacionais.
    - RF5.2: Temporada interrompida bloqueia criação.
    - R25/R26: Permissões por papel e escopo.

    **Regra técnica**: O trigger `set_internal_load_wellness_post()` calcula
    `internal_load = minutes * rpe` automaticamente no INSERT/UPDATE.

    **Erros mapeados**:
    - 403 permission_denied: Permissão insuficiente.
    - 404 not_found: Sessão não encontrada.
    - 409 conflict_unique: Wellness pós já registrado para este atleta nesta sessão.
    - 409 season_locked: Temporada interrompida/encerrada.
    - 422 validation_error: Payload inválido ou FK inválida.
    """
    # TODO: Verificar se sessão existe → 404 se não
    # TODO: Verificar permissões R25/R26
    # TODO: Verificar temporada RF5.2
    # TODO: Criar wellness pós (IntegrityError → 409 conflict_unique)
    # NOTA: internal_load será calculado pelo trigger do banco
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Endpoint não implementado",
    )


@router.get(
    "/wellness_post/{wellness_post_id}",
    response_model=WellnessPost,
    summary="Obtém wellness pós-treino por ID",
    responses={
        200: {"description": "Detalhes do wellness pós-treino"},
        401: {"description": "Token inválido ou ausente"},
        403: {"description": "Permissão insuficiente"},
        404: {"description": "Wellness pós-treino não encontrado"},
    },
)
def get_wellness_post_by_id(
    wellness_post_id: UUID,
    db: Session = Depends(get_db),
):
    """
    Retorna detalhes de um registro de wellness pós-treino específico.

    **Regras**: R25/R26 (permissões por papel e escopo).

    **Erros mapeados**:
    - 403 permission_denied: Permissão insuficiente.
    - 404 not_found: Wellness pós-treino não encontrado.
    """
    # TODO: Buscar wellness pós no banco → 404 se não encontrar
    # TODO: Verificar permissões R25/R26
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Endpoint não implementado",
    )


@router.patch(
    "/wellness_post/{wellness_post_id}",
    response_model=WellnessPost,
    summary="Atualiza wellness pós-treino",
    responses={
        200: {"description": "Wellness pós-treino atualizado com sucesso"},
        401: {"description": "Token inválido ou ausente"},
        403: {"description": "Permissão insuficiente"},
        404: {"description": "Wellness pós-treino não encontrado"},
        409: {"description": "Janela de edição expirada (R40) ou conflito (R41) ou temporada bloqueada (RF5.2)"},
        422: {"description": "Erro de validação"},
    },
)
def update_wellness_post(
    wellness_post_id: UUID,
    payload: WellnessPostUpdate,
    db: Session = Depends(get_db),
):
    """
    Atualiza campos de wellness pós-treino.
    O campo `internal_load` é recalculado automaticamente quando `minutes` ou `rpe` são alterados.
    Não é possível alterar session_id, athlete_id, organization_id ou created_by_membership_id.

    **Regra técnica**: O trigger `set_internal_load_wellness_post()` recalcula
    `internal_load = minutes * rpe` automaticamente no UPDATE.

    **Regras de edição (R40)**:
    - ≤10 minutos: autor pode editar livremente.
    - >10 min e ≤24h: exige perfil superior ou aprovação → 403 permission_denied.
    - >24h: somente leitura → 409 edit_window_expired.

    **Outras regras**:
    - R41: Conflito de edição simultânea → 409 edit_conflict.
    - RF5.2/R37: Temporada bloqueada → 409 season_locked.
    - R25/R26: Permissões por papel e escopo.

    **Erros mapeados**:
    - 403 permission_denied: Permissão insuficiente ou edição >10min sem perfil superior.
    - 404 not_found: Wellness pós-treino não encontrado.
    - 409 edit_window_expired: Janela de edição expirada (>24h).
    - 409 edit_conflict: Conflito de edição simultânea (R41).
    - 409 season_locked: Temporada interrompida/encerrada.
    - 422 validation_error: Payload inválido.
    """
    # TODO: Buscar wellness pós no banco → 404 se não encontrar
    # TODO: Verificar permissões R25/R26
    # TODO: Verificar janela de edição R40
    # TODO: Verificar conflito de edição R41
    # TODO: Verificar temporada RF5.2/R37
    # TODO: Atualizar wellness pós
    # NOTA: internal_load será recalculado pelo trigger do banco
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Endpoint não implementado",
    )
