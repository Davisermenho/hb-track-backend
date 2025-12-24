"""
Router para Match Roster — FASE 3 Contrato da API.

Endpoints:
- GET  /v1/matches/{match_id}/roster         → listMatchRoster
- POST /v1/matches/{match_id}/roster         → addAthleteToMatch
- PATCH /v1/match_roster/{match_roster_id}   → updateMatchRoster

Regras de negócio aplicáveis:
- R25/R26: Permissões por papel e escopo
  - Dirigente/Coordenador: acesso administrativo/total
  - Treinador: escopo às suas equipes/competições na temporada
  - Atleta: somente leitura aos próprios dados
- RDB13/RF15: Jogo finalizado é somente leitura; reabertura auditável
- RD18: Limite máximo de 16 atletas relacionadas por jogo
- RD4/RD7: Participação oficial exige convocação/lista — vínculo à equipe não implica participação

Constraints:
- UNIQUE (match_id, athlete_id) — atleta não pode ser adicionada duas vezes

Erros mapeados:
- 401 unauthorized: Token inválido ou ausente
- 403 permission_denied (R25/R26): Permissão insuficiente
- 404 not_found: Jogo, equipe, atleta ou match_roster não encontrado
- 409 edit_finalized_game (RDB13): Jogo finalizado é somente leitura
- 409 conflict_unique: Atleta já no roster
- 422 roster_limit_exceeded (RD18): Limite de 16 atletas excedido
- 422 validation_error: Payload inválido
"""

from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.schemas.matches_subresources import (
    MatchRoster,
    MatchRosterCreate,
    MatchRosterUpdate,
)
from app.schemas.error import ErrorResponse

router = APIRouter(tags=["match-roster"])


@router.get(
    "/matches/{match_id}/roster",
    status_code=status.HTTP_200_OK,
    summary="Listar roster do jogo",
    operation_id="listMatchRoster",
    response_model=list[MatchRoster],
    responses={
        200: {"description": "Lista de atletas do jogo"},
        401: {"description": "Token inválido ou ausente", "model": ErrorResponse},
        403: {"description": "Permissão insuficiente (R25/R26)", "model": ErrorResponse},
        404: {"description": "Jogo não encontrado", "model": ErrorResponse},
    },
)
def list_match_roster(
    match_id: UUID,
    db: Session = Depends(get_db),
) -> list[MatchRoster]:
    """
    Lista a relação oficial de atletas convocadas para o jogo.

    **Regras aplicáveis:**
    - RD4/RD7: Participação oficial exige convocação/lista
    - R25/R26: Permissões por papel e escopo
    """
    # TODO: Implementar lógica de listagem
    raise NotImplementedError("Implementar em FASE 4 – Integração")


@router.post(
    "/matches/{match_id}/roster",
    status_code=status.HTTP_201_CREATED,
    summary="Adicionar atleta ao roster",
    operation_id="addAthleteToMatch",
    response_model=MatchRoster,
    responses={
        201: {"description": "Atleta adicionada ao roster"},
        401: {"description": "Token inválido ou ausente", "model": ErrorResponse},
        403: {"description": "Permissão insuficiente (R25/R26)", "model": ErrorResponse},
        404: {"description": "Jogo, equipe ou atleta não encontrado", "model": ErrorResponse},
        409: {
            "description": "Conflito (jogo finalizado ou atleta já no roster)",
            "model": ErrorResponse,
        },
        422: {
            "description": "Erro de validação ou limite excedido (RD18)",
            "model": ErrorResponse,
        },
    },
)
def add_athlete_to_match(
    match_id: UUID,
    payload: MatchRosterCreate,
    db: Session = Depends(get_db),
) -> MatchRoster:
    """
    Adiciona uma atleta à lista oficial do jogo.

    **Regras aplicáveis:**
    - RD18: Limite máximo de 16 atletas por jogo → 422 roster_limit_exceeded
    - RD4: Participação exige convocação
    - RDB13: Bloquear se jogo finalizado → 409 edit_finalized_game
    - R25/R26: Permissões por papel e escopo

    **Constraints:**
    - UNIQUE (match_id, athlete_id) → 409 conflict_unique

    **Erros possíveis:**
    - 404 not_found: Jogo, equipe ou atleta não existe
    - 409 edit_finalized_game: Jogo finalizado
    - 409 conflict_unique: Atleta já está no roster deste jogo
    - 422 roster_limit_exceeded: Limite de 16 atletas por equipe excedido (RD18)
    """
    # TODO: Implementar lógica de criação
    # - Verificar se jogo existe e não está finalizado
    # - Contar atletas no roster para a equipe (RD18: máx 16)
    # - Handler global deve mapear IntegrityError → 409 conflict_unique
    raise NotImplementedError("Implementar em FASE 4 – Integração")


@router.patch(
    "/match_roster/{match_roster_id}",
    status_code=status.HTTP_200_OK,
    summary="Atualizar roster entry",
    operation_id="updateMatchRoster",
    response_model=MatchRoster,
    responses={
        200: {"description": "Roster entry atualizada"},
        401: {"description": "Token inválido ou ausente", "model": ErrorResponse},
        403: {"description": "Permissão insuficiente (R25/R26)", "model": ErrorResponse},
        404: {"description": "Match roster não encontrado", "model": ErrorResponse},
        409: {"description": "Jogo finalizado (RDB13)", "model": ErrorResponse},
        422: {"description": "Erro de validação", "model": ErrorResponse},
    },
)
def update_match_roster(
    match_roster_id: UUID,
    payload: MatchRosterUpdate,
    db: Session = Depends(get_db),
) -> MatchRoster:
    """
    Atualiza informações de uma atleta no roster.

    **Campos editáveis:** is_starter, played
    **Campos NÃO editáveis:** team_id, athlete_id

    **Regras aplicáveis:**
    - RDB13/RF15: Bloquear se jogo finalizado → 409 edit_finalized_game
    - R25/R26: Permissões por papel e escopo

    **Erros possíveis:**
    - 404 not_found: Match roster não existe
    - 409 edit_finalized_game: Jogo finalizado é somente leitura
    """
    # TODO: Implementar lógica de atualização
    # - Verificar se jogo associado está finalizado
    raise NotImplementedError("Implementar em FASE 4 – Integração")
