"""
Router para Competitions — FASE 3 Contrato da API.

Endpoints:
- GET  /v1/competitions                   → listCompetitions
- POST /v1/competitions                   → createCompetition
- GET  /v1/competitions/{competition_id}  → getCompetitionById
- PATCH /v1/competitions/{competition_id} → updateCompetition

Regras de negócio aplicáveis:
- R25/R26: Permissões por papel e escopo
  - Dirigente/Coordenador: acesso administrativo/total
  - Treinador: escopo às suas equipes/competições na temporada
  - Atleta: somente leitura aos próprios dados
- R29: Exclusão lógica obrigatória — não há DELETE físico
- R33: Regra de ouro (nada fora de vínculo, nada apagado, histórico com rastro)
- R34: Clube único na V1; contexto organizacional implícito via token
- R42: Modo somente leitura sem vínculo ativo

Campo kind:
- Texto livre na V1
- Exemplos: "official", "friendly", "training-game"

Erros mapeados:
- 401 unauthorized: Token inválido ou ausente
- 403 permission_denied (R25/R26): Permissão insuficiente
- 404 not_found: Competição não encontrada
- 422 validation_error: Payload inválido
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.schemas.competitions import (
    Competition,
    CompetitionCreate,
    CompetitionPaginatedResponse,
    CompetitionUpdate,
)
from app.schemas.error import ErrorResponse

router = APIRouter(tags=["competitions"])


@router.get(
    "/competitions",
    status_code=status.HTTP_200_OK,
    summary="Listar competições",
    operation_id="listCompetitions",
    response_model=CompetitionPaginatedResponse,
    responses={
        200: {"description": "Lista paginada de competições"},
        401: {"description": "Token inválido ou ausente", "model": ErrorResponse},
        403: {"description": "Permissão insuficiente (R25/R26)", "model": ErrorResponse},
    },
)
def list_competitions(
    db: Session = Depends(get_db),
    page: int = Query(
        1,
        ge=1,
        description="Número da página (1-indexed)",
    ),
    limit: int = Query(
        50,
        ge=1,
        le=100,
        description="Itens por página (máximo 100)",
    ),
    order_by: str = Query(
        "created_at",
        description="Campo para ordenação",
        pattern="^(created_at|name|updated_at)$",
    ),
    order_dir: str = Query(
        "desc",
        description="Direção da ordenação",
        pattern="^(asc|desc)$",
    ),
    name: Optional[str] = Query(
        None,
        description="Filtro por nome (case-insensitive)",
    ),
    kind: Optional[str] = Query(
        None,
        description="Filtro por tipo de competição",
    ),
) -> CompetitionPaginatedResponse:
    """
    Lista paginada de competições da organização.

    **Regras aplicáveis:**
    - R25/R26: Permissões por papel e escopo
    - R34: Clube único na V1 (contexto implícito do token)
    - R42: Modo somente leitura sem vínculo ativo

    **Filtros disponíveis:**
    - name: filtro por nome (case-insensitive, ilike)
    - kind: filtro por tipo de competição

    **Ordenação:**
    - order_by: created_at (padrão), name, updated_at
    - order_dir: desc (padrão), asc

    **Paginação:**
    - page: Número da página (1-indexed)
    - limit: Itens por página (1-100, padrão 50)

    **Envelope de resposta:** {items, page, limit, total}
    """
    # TODO: Implementar lógica de listagem
    raise NotImplementedError("Implementar em FASE 4 – Integração")


@router.post(
    "/competitions",
    status_code=status.HTTP_201_CREATED,
    summary="Criar competição",
    operation_id="createCompetition",
    response_model=Competition,
    responses={
        201: {"description": "Competição criada com sucesso"},
        401: {"description": "Token inválido ou ausente", "model": ErrorResponse},
        403: {"description": "Permissão insuficiente (R25/R26)", "model": ErrorResponse},
        422: {"description": "Erro de validação", "model": ErrorResponse},
    },
)
def create_competition(
    payload: CompetitionCreate,
    db: Session = Depends(get_db),
) -> Competition:
    """
    Cria uma nova competição (registro base).

    **Regras aplicáveis:**
    - R25/R26: Permissões por papel e escopo
    - R29: Exclusão lógica (sem delete físico)
    - R34: Clube único na V1

    **Campos obrigatórios:**
    - organization_id: UUID da organização
    - name: Nome da competição

    **Campo kind:**
    Texto livre. Exemplos: "official", "friendly", "training-game"
    """
    # TODO: Implementar lógica de criação
    raise NotImplementedError("Implementar em FASE 4 – Integração")


@router.get(
    "/competitions/{competition_id}",
    status_code=status.HTTP_200_OK,
    summary="Obter competição por ID",
    operation_id="getCompetitionById",
    response_model=Competition,
    responses={
        200: {"description": "Detalhes da competição"},
        401: {"description": "Token inválido ou ausente", "model": ErrorResponse},
        403: {"description": "Permissão insuficiente (R25/R26)", "model": ErrorResponse},
        404: {"description": "Competição não encontrada", "model": ErrorResponse},
    },
)
def get_competition_by_id(
    competition_id: UUID,
    db: Session = Depends(get_db),
) -> Competition:
    """
    Retorna os detalhes de uma competição específica.

    **Regras aplicáveis:**
    - R25/R26: Permissões por papel e escopo
    """
    # TODO: Implementar lógica de busca por ID
    raise NotImplementedError("Implementar em FASE 4 – Integração")


@router.patch(
    "/competitions/{competition_id}",
    status_code=status.HTTP_200_OK,
    summary="Atualizar competição",
    operation_id="updateCompetition",
    response_model=Competition,
    responses={
        200: {"description": "Competição atualizada com sucesso"},
        401: {"description": "Token inválido ou ausente", "model": ErrorResponse},
        403: {"description": "Permissão insuficiente (R25/R26)", "model": ErrorResponse},
        404: {"description": "Competição não encontrada", "model": ErrorResponse},
        422: {"description": "Erro de validação", "model": ErrorResponse},
    },
)
def update_competition(
    competition_id: UUID,
    payload: CompetitionUpdate,
    db: Session = Depends(get_db),
) -> Competition:
    """
    Atualiza campos permitidos de uma competição existente.

    **Campos editáveis:**
    - name: Nome da competição
    - kind: Tipo da competição

    **Campos NÃO editáveis:**
    - organization_id (imutável após criação)

    **Regras aplicáveis:**
    - R25/R26: Permissões por papel e escopo
    - R29: Exclusão lógica (sem delete físico)
    """
    # TODO: Implementar lógica de atualização
    raise NotImplementedError("Implementar em FASE 4 – Integração")
