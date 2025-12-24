"""
Router para Match Teams — FASE 3 Contrato da API.

Endpoints:
- GET  /v1/matches/{match_id}/teams      → listMatchTeams
- POST /v1/matches/{match_id}/teams      → addTeamToMatch
- PATCH /v1/match_teams/{match_team_id}  → updateMatchTeam

Regras de negócio aplicáveis:
- R25/R26: Permissões por papel e escopo
  - Dirigente/Coordenador: acesso administrativo/total
  - Treinador: escopo às suas equipes/competições na temporada
  - Atleta: somente leitura aos próprios dados
- R29/R33: Exclusão lógica obrigatória; histórico com rastro
- RDB13/RF15: Jogo finalizado é somente leitura; reabertura auditável

Constraints:
- UNIQUE (match_id, side) — não pode haver duas equipes "home" ou duas "away"
- UNIQUE (match_id, team_id) — mesma equipe não pode estar dos dois lados

Erros mapeados:
- 401 unauthorized: Token inválido ou ausente
- 403 permission_denied (R25/R26): Permissão insuficiente
- 404 not_found: Jogo ou match_team não encontrado
- 409 edit_finalized_game (RDB13): Jogo finalizado é somente leitura
- 409 conflict_unique: Violação de unicidade (side ou team_id duplicado)
- 422 validation_error: Payload inválido
"""

from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.schemas.matches_subresources import (
    MatchTeam,
    MatchTeamCreate,
    MatchTeamUpdate,
)
from app.schemas.error import ErrorResponse

router = APIRouter(tags=["match-teams"])


@router.get(
    "/matches/{match_id}/teams",
    status_code=status.HTTP_200_OK,
    summary="Listar equipes do jogo",
    operation_id="listMatchTeams",
    response_model=list[MatchTeam],
    responses={
        200: {"description": "Lista de equipes do jogo"},
        401: {"description": "Token inválido ou ausente", "model": ErrorResponse},
        403: {"description": "Permissão insuficiente (R25/R26)", "model": ErrorResponse},
        404: {"description": "Jogo não encontrado", "model": ErrorResponse},
    },
)
def list_match_teams(
    match_id: UUID,
    db: Session = Depends(get_db),
) -> list[MatchTeam]:
    """
    Lista equipes (home/away) e placar do jogo.

    **Regras aplicáveis:**
    - R25/R26: Permissões por papel e escopo
    """
    # TODO: Implementar lógica de listagem
    raise NotImplementedError("Implementar em FASE 4 – Integração")


@router.post(
    "/matches/{match_id}/teams",
    status_code=status.HTTP_201_CREATED,
    summary="Adicionar equipe ao jogo",
    operation_id="addTeamToMatch",
    response_model=MatchTeam,
    responses={
        201: {"description": "Equipe adicionada ao jogo"},
        401: {"description": "Token inválido ou ausente", "model": ErrorResponse},
        403: {"description": "Permissão insuficiente (R25/R26)", "model": ErrorResponse},
        404: {"description": "Jogo ou equipe não encontrado", "model": ErrorResponse},
        409: {
            "description": "Conflito (jogo finalizado ou violação de unicidade)",
            "model": ErrorResponse,
        },
        422: {"description": "Erro de validação", "model": ErrorResponse},
    },
)
def add_team_to_match(
    match_id: UUID,
    payload: MatchTeamCreate,
    db: Session = Depends(get_db),
) -> MatchTeam:
    """
    Adiciona uma equipe ao jogo (home ou away).

    **Regras aplicáveis:**
    - R25/R26: Permissões por papel e escopo
    - R29: Exclusão lógica (sem delete físico)
    - RDB13: Bloquear se jogo finalizado → 409 edit_finalized_game

    **Constraints:**
    - UNIQUE (match_id, side) — 409 conflict_unique
    - UNIQUE (match_id, team_id) — 409 conflict_unique

    **Erros possíveis:**
    - 404 not_found: Jogo ou equipe não existe
    - 409 edit_finalized_game: Jogo finalizado
    - 409 conflict_unique: Side ou team_id já existe para este jogo
    """
    # TODO: Implementar lógica de criação
    # - Verificar se jogo existe e não está finalizado
    # - Handler global deve mapear IntegrityError → 409 conflict_unique
    raise NotImplementedError("Implementar em FASE 4 – Integração")


@router.patch(
    "/match_teams/{match_team_id}",
    status_code=status.HTTP_200_OK,
    summary="Atualizar equipe do jogo",
    operation_id="updateMatchTeam",
    response_model=MatchTeam,
    responses={
        200: {"description": "Equipe atualizada"},
        401: {"description": "Token inválido ou ausente", "model": ErrorResponse},
        403: {"description": "Permissão insuficiente (R25/R26)", "model": ErrorResponse},
        404: {"description": "Match team não encontrado", "model": ErrorResponse},
        409: {"description": "Jogo finalizado (RDB13)", "model": ErrorResponse},
        422: {"description": "Erro de validação", "model": ErrorResponse},
    },
)
def update_match_team(
    match_team_id: UUID,
    payload: MatchTeamUpdate,
    db: Session = Depends(get_db),
) -> MatchTeam:
    """
    Atualiza o placar da equipe no jogo.

    **Campos editáveis:** score
    **Campos NÃO editáveis:** team_id, side

    **Regras aplicáveis:**
    - RDB13/RF15: Bloquear se jogo finalizado → 409 edit_finalized_game
    - R25/R26: Permissões por papel e escopo

    **Erros possíveis:**
    - 404 not_found: Match team não existe
    - 409 edit_finalized_game: Jogo finalizado é somente leitura
    """
    # TODO: Implementar lógica de atualização
    # - Verificar se jogo associado está finalizado
    raise NotImplementedError("Implementar em FASE 4 – Integração")
