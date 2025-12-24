"""
Router para presenças em sessões de treino (Attendance).

Regras aplicáveis:
- R22: Dados de treino são métricas operacionais.
- R40: Limite temporal de edição (10min autor; até 24h perfil superior; >24h somente leitura).
- R25/R26: Permissões por papel e escopo.
- RF5.2: Temporada interrompida bloqueia criação/edição.
- R37: Edição pós-encerramento apenas via ação administrativa auditada.
- R29/R33: Sem DELETE físico; histórico com rastro.

Constraints:
- UNIQUE (session_id, athlete_id): 1 presença por atleta por sessão.
"""

from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.schemas.attendance import (
    Attendance,
    AttendanceCreate,
    AttendanceUpdate,
)

router = APIRouter(tags=["attendance"])


@router.get(
    "/training_sessions/{training_session_id}/attendance",
    response_model=List[Attendance],
    summary="Lista presenças da sessão",
    responses={
        200: {"description": "Lista de presenças"},
        401: {"description": "Token inválido ou ausente"},
        403: {"description": "Permissão insuficiente"},
        404: {"description": "Sessão não encontrada"},
    },
)
def list_attendance_by_session(
    training_session_id: UUID,
    db: Session = Depends(get_db),
    athlete_id: Optional[UUID] = Query(default=None, description="Filtrar por atleta"),
    status_filter: Optional[str] = Query(
        default=None,
        alias="status",
        enum=["presente", "ausente", "medico", "lesionada"],
        description="Filtrar por status",
    ),
):
    """
    Retorna lista de registros de presença para uma sessão de treino.

    **Regras**: R22 (métricas operacionais), R25/R26 (permissões).

    **Erros mapeados**:
    - 403 permission_denied: Permissão insuficiente.
    - 404 not_found: Sessão não encontrada.
    """
    # TODO: Verificar se sessão existe → 404 se não
    # TODO: Verificar permissões R25/R26
    # TODO: Listar presenças com filtros opcionais
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Endpoint não implementado",
    )


@router.post(
    "/training_sessions/{training_session_id}/attendance",
    response_model=Attendance,
    status_code=status.HTTP_201_CREATED,
    summary="Registra presença na sessão",
    responses={
        201: {"description": "Presença registrada com sucesso"},
        401: {"description": "Token inválido ou ausente"},
        403: {"description": "Permissão insuficiente"},
        404: {"description": "Sessão não encontrada"},
        409: {"description": "Conflito (duplicidade ou temporada bloqueada)"},
        422: {"description": "Erro de validação"},
    },
)
def add_attendance_to_session(
    training_session_id: UUID,
    payload: AttendanceCreate,
    db: Session = Depends(get_db),
):
    """
    Cria registro de presença para um atleta em uma sessão de treino.
    Apenas 1 presença por atleta por sessão (UNIQUE session_id + athlete_id).

    **Regras**:
    - R22: Métricas operacionais.
    - RF5.2: Temporada interrompida bloqueia criação.
    - R25/R26: Permissões por papel e escopo.

    **Erros mapeados**:
    - 403 permission_denied: Permissão insuficiente.
    - 404 not_found: Sessão não encontrada.
    - 409 conflict_unique: Presença já registrada para este atleta nesta sessão.
    - 409 season_locked: Temporada interrompida/encerrada.
    - 422 validation_error: Payload inválido ou FK inválida.
    """
    # TODO: Verificar se sessão existe → 404 se não
    # TODO: Verificar permissões R25/R26
    # TODO: Verificar temporada RF5.2
    # TODO: Criar presença (IntegrityError → 409 conflict_unique)
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Endpoint não implementado",
    )


@router.patch(
    "/attendance/{attendance_id}",
    response_model=Attendance,
    summary="Atualiza registro de presença",
    responses={
        200: {"description": "Presença atualizada com sucesso"},
        401: {"description": "Token inválido ou ausente"},
        403: {"description": "Permissão insuficiente"},
        404: {"description": "Presença não encontrada"},
        409: {"description": "Conflito de estado (R40: janela expirada, RF5.2: temporada)"},
        422: {"description": "Erro de validação"},
    },
)
def update_attendance(
    attendance_id: UUID,
    payload: AttendanceUpdate,
    db: Session = Depends(get_db),
):
    """
    Atualiza status, rpe, internal_load ou notes de um registro de presença.

    **Regras**:
    - R40: Janela de edição (10min/24h).
    - RF5.2/R37: Temporada bloqueada.
    - R25/R26: Permissões por papel e escopo.

    **Erros mapeados**:
    - 403 permission_denied: Permissão insuficiente.
    - 404 not_found: Presença não encontrada.
    - 409 edit_window_expired: Janela de edição expirada (R40).
    - 409 season_locked: Temporada interrompida/encerrada.
    - 422 validation_error: Payload inválido.
    """
    # TODO: Buscar presença no banco → 404 se não encontrar
    # TODO: Verificar permissões R25/R26
    # TODO: Verificar janela de edição R40
    # TODO: Verificar temporada RF5.2/R37
    # TODO: Atualizar presença
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Endpoint não implementado",
    )
