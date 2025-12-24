"""
Router para wellness pré-treino (Wellness Pre).

Regras aplicáveis:
- R22: Dados de treino são métricas operacionais.
- R40: Limite temporal de edição (10min autor; até 24h perfil superior; >24h somente leitura).
- R25/R26: Permissões por papel e escopo.
- RF5.2: Temporada interrompida bloqueia criação/edição.
- R29/R33: Sem DELETE físico; histórico com rastro.

Constraints:
- UNIQUE (session_id, athlete_id): 1 wellness pré por atleta por sessão.
"""

from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.schemas.wellness import (
    WellnessPre,
    WellnessPreCreate,
    WellnessPreUpdate,
)

router = APIRouter(tags=["wellness_pre"])


@router.get(
    "/training_sessions/{training_session_id}/wellness_pre",
    response_model=List[WellnessPre],
    summary="Lista wellness pré-treino da sessão",
    responses={
        200: {"description": "Lista de wellness pré-treino"},
        401: {"description": "Token inválido ou ausente"},
        403: {"description": "Permissão insuficiente"},
        404: {"description": "Sessão não encontrada"},
    },
)
def list_wellness_pre_by_session(
    training_session_id: UUID,
    db: Session = Depends(get_db),
    athlete_id: Optional[UUID] = Query(default=None, description="Filtrar por atleta"),
):
    """
    Retorna lista de registros de wellness pré-treino para uma sessão.

    **Regras**: R22 (métricas operacionais), R25/R26 (permissões).

    **Erros mapeados**:
    - 403 permission_denied: Permissão insuficiente.
    - 404 not_found: Sessão não encontrada.
    """
    # TODO: Verificar se sessão existe → 404 se não
    # TODO: Verificar permissões R25/R26
    # TODO: Listar wellness pré com filtro opcional
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Endpoint não implementado",
    )


@router.post(
    "/training_sessions/{training_session_id}/wellness_pre",
    response_model=WellnessPre,
    status_code=status.HTTP_201_CREATED,
    summary="Registra wellness pré-treino",
    responses={
        201: {"description": "Wellness pré-treino registrado com sucesso"},
        401: {"description": "Token inválido ou ausente"},
        403: {"description": "Permissão insuficiente"},
        404: {"description": "Sessão não encontrada"},
        409: {"description": "Conflito (duplicidade ou temporada bloqueada)"},
        422: {"description": "Erro de validação"},
    },
)
def add_wellness_pre_to_session(
    training_session_id: UUID,
    payload: WellnessPreCreate,
    db: Session = Depends(get_db),
):
    """
    Cria registro de wellness pré-treino para um atleta (1 por atleta por sessão).

    **Regras**:
    - R22: Métricas operacionais.
    - RF5.2: Temporada interrompida bloqueia criação.
    - R25/R26: Permissões por papel e escopo.

    **Erros mapeados**:
    - 403 permission_denied: Permissão insuficiente.
    - 404 not_found: Sessão não encontrada.
    - 409 conflict_unique: Wellness pré já registrado para este atleta nesta sessão.
    - 409 season_locked: Temporada interrompida/encerrada.
    - 422 validation_error: Payload inválido ou FK inválida.
    """
    # TODO: Verificar se sessão existe → 404 se não
    # TODO: Verificar permissões R25/R26
    # TODO: Verificar temporada RF5.2
    # TODO: Criar wellness pré (IntegrityError → 409 conflict_unique)
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Endpoint não implementado",
    )


@router.get(
    "/wellness_pre/{wellness_pre_id}",
    response_model=WellnessPre,
    summary="Obtém wellness pré-treino por ID",
    responses={
        200: {"description": "Detalhes do wellness pré-treino"},
        401: {"description": "Token inválido ou ausente"},
        403: {"description": "Permissão insuficiente"},
        404: {"description": "Wellness pré-treino não encontrado"},
    },
)
def get_wellness_pre_by_id(
    wellness_pre_id: UUID,
    db: Session = Depends(get_db),
):
    """
    Retorna detalhes de um registro de wellness pré-treino específico.

    **Regras**: R25/R26 (permissões por papel e escopo).

    **Erros mapeados**:
    - 403 permission_denied: Permissão insuficiente.
    - 404 not_found: Wellness pré-treino não encontrado.
    """
    # TODO: Buscar wellness pré no banco → 404 se não encontrar
    # TODO: Verificar permissões R25/R26
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Endpoint não implementado",
    )


@router.patch(
    "/wellness_pre/{wellness_pre_id}",
    response_model=WellnessPre,
    summary="Atualiza wellness pré-treino",
    responses={
        200: {"description": "Wellness pré-treino atualizado com sucesso"},
        401: {"description": "Token inválido ou ausente"},
        403: {"description": "Permissão insuficiente"},
        404: {"description": "Wellness pré-treino não encontrado"},
        409: {"description": "Janela de edição expirada (R40) ou conflito (R41) ou temporada bloqueada (RF5.2)"},
        422: {"description": "Erro de validação"},
    },
)
def update_wellness_pre(
    wellness_pre_id: UUID,
    payload: WellnessPreUpdate,
    db: Session = Depends(get_db),
):
    """
    Atualiza campos de wellness pré-treino.
    Não é possível alterar session_id, athlete_id, organization_id ou created_by_membership_id.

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
    - 404 not_found: Wellness pré-treino não encontrado.
    - 409 edit_window_expired: Janela de edição expirada (>24h).
    - 409 edit_conflict: Conflito de edição simultânea (R41).
    - 409 season_locked: Temporada interrompida/encerrada.
    - 422 validation_error: Payload inválido.
    """
    # TODO: Buscar wellness pré no banco → 404 se não encontrar
    # TODO: Verificar permissões R25/R26
    # TODO: Verificar janela de edição R40
    # TODO: Verificar conflito de edição R41
    # TODO: Verificar temporada RF5.2/R37
    # TODO: Atualizar wellness pré
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Endpoint não implementado",
    )
