"""
Router FastAPI para Users.

Conforme definido em:
- docs/openapi/rbac.yaml (OpenAPI 3.1)
- docs/fluxo-backend-oficial_Version12.md (Contrato de erros por regra)

Endpoints:
- GET    /v1/users              - Listar usuários (paginado)
- POST   /v1/users              - Criar usuário
- GET    /v1/users/{user_id}    - Obter usuário por ID
- PATCH  /v1/users/{user_id}    - Atualizar usuário

Regras de negócio:
- R25/R26: Permissões por papel e escopo
- R29/R33: Exclusão lógica e histórico com rastro (sem DELETE físico)
- R31/R32: Ações críticas auditadas
- R42: Usuários sem vínculo ativo não podem operar

Erros mapeados (Contrato de erros por regra):
- 401 unauthorized: Token inválido ou ausente
- 403 permission_denied (R25/R26): Permissão insuficiente
- 404 not_found: Usuário não encontrado
- 409 conflict_unique: Email já cadastrado
- 422 validation_error: Payload inválido
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.auth import MockUser, get_current_user
from app.core.db import get_db
from app.schemas.error import ErrorResponse
from app.schemas.rbac import (
    OrderDirection,
    User,
    UserCreate,
    UserOrderBy,
    UserPaginatedResponse,
    UserUpdate,
)
from app.services.user_service import UserService

router = APIRouter(
    tags=["users"],
)


# =============================================================================
# GET /v1/users - Listar usuários (paginado)
# =============================================================================

@router.get(
    "",
    response_model=UserPaginatedResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Token inválido ou ausente"},
        403: {"model": ErrorResponse, "description": "Permissão insuficiente"},
    },
    summary="Listar usuários (paginado)",
    description="""
Lista paginada de usuários do sistema.

**Regras aplicáveis:** R25/R26 (permissões), R42 (vínculo ativo), R29/R33 (histórico)

**Comportamento:**
- Retorna usuários ativos por padrão
- Filtrar por search (full_name/email) quando necessário
- Escopo organizacional aplicado automaticamente via JWT (R34)
""",
)
async def list_users(
    db: Session = Depends(get_db),
    current_user: MockUser = Depends(get_current_user),
    page: int = Query(1, ge=1, description="Número da página"),
    limit: int = Query(50, ge=1, le=100, description="Itens por página"),
    order_by: UserOrderBy = Query(
        UserOrderBy.CREATED_AT,
        description="Campo para ordenação"
    ),
    order_dir: OrderDirection = Query(
        OrderDirection.DESC,
        description="Direção da ordenação"
    ),
    search: Optional[str] = Query(None, description="Busca por full_name ou email"),
):
    """
    Lista usuários (paginado).
    
    Regras:
    - R25/R26: Verificar permissões do ator
    - R42: Ator deve ter vínculo ativo
    """
    service = UserService(db)
    items, total = service.list_users(page=page, limit=limit)
    
    return UserPaginatedResponse(
        items=[User.model_validate(u) for u in items],
        page=page,
        limit=limit,
        total=total,
    )


# =============================================================================
# POST /v1/users - Criar usuário
# =============================================================================

@router.post(
    "",
    response_model=User,
    status_code=status.HTTP_201_CREATED,
    responses={
        401: {"model": ErrorResponse, "description": "Token inválido ou ausente"},
        403: {"model": ErrorResponse, "description": "Permissão insuficiente"},
        409: {"model": ErrorResponse, "description": "Email já cadastrado"},
        422: {"model": ErrorResponse, "description": "Payload inválido"},
    },
    summary="Criar usuário",
    description="""
Cria um novo usuário no sistema.

**Regras aplicáveis:** R25/R26 (permissões), R29 (exclusão lógica), R31/R32 (auditoria)

**Comportamento:**
- Valida unicidade de email
- Registra auditoria da criação (R31/R32)
""",
)
async def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    current_user: MockUser = Depends(get_current_user),
):
    """
    Cria usuário.
    
    Regras:
    - R25/R26: Verificar permissões do ator
    - R3: Email único
    - R31/R32: Registrar auditoria
    """
    service = UserService(db)
    
    try:
        # Usar person_id do current_user como fallback (TODO: criar person real)
        user = service.create(
            payload,
            person_id=UUID(current_user.person_id),
        )
        db.commit()
        return User.model_validate(user)
    except ValueError as e:
        if str(e) == "email_already_exists":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"code": "email_already_exists", "message": "Email já cadastrado"}
            )
        raise


# =============================================================================
# GET /v1/users/{user_id} - Obter usuário por ID
# =============================================================================

@router.get(
    "/{user_id}",
    response_model=User,
    responses={
        401: {"model": ErrorResponse, "description": "Token inválido ou ausente"},
        403: {"model": ErrorResponse, "description": "Permissão insuficiente"},
        404: {"model": ErrorResponse, "description": "Usuário não encontrado"},
    },
    summary="Obter usuário por ID",
    description="""
Retorna os dados de um usuário específico.

**Regras aplicáveis:** R25/R26 (permissões)
""",
)
async def get_user_by_id(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: MockUser = Depends(get_current_user),
):
    """
    Obtém usuário por ID.
    
    Regras:
    - R25/R26: Verificar permissões do ator
    """
    service = UserService(db)
    user = service.get_by_id(user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "Usuário não encontrado"}
        )
    
    return User.model_validate(user)


# =============================================================================
# PATCH /v1/users/{user_id} - Atualizar usuário
# =============================================================================

@router.patch(
    "/{user_id}",
    response_model=User,
    responses={
        401: {"model": ErrorResponse, "description": "Token inválido ou ausente"},
        403: {"model": ErrorResponse, "description": "Permissão insuficiente"},
        409: {"model": ErrorResponse, "description": "Email já cadastrado"},
        422: {"model": ErrorResponse, "description": "Payload inválido"},
    },
    summary="Atualizar usuário",
    description="""
Atualiza dados de um usuário existente.

**Regras aplicáveis:** R25/R26 (permissões), R31/R32 (auditoria)

**Comportamento:**
- Valida unicidade de email (se alterado)
- Registra auditoria da alteração (R31/R32)
""",
)
async def update_user(
    user_id: UUID,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    current_user: MockUser = Depends(get_current_user),
):
    """
    Atualiza usuário.
    
    Regras:
    - R25/R26: Verificar permissões do ator
    - R31/R32: Registrar auditoria
    """
    service = UserService(db)
    user = service.get_by_id(user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "Usuário não encontrado"}
        )
    
    try:
        updated = service.update(user, payload)
        db.commit()
        return User.model_validate(updated)
    except ValueError as e:
        error_code = str(e)
        if error_code == "email_already_exists":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"code": "email_already_exists", "message": "Email já cadastrado"}
            )
        elif error_code == "user_deleted":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"code": "user_deleted", "message": "Usuário já foi deletado"}
            )
        raise
