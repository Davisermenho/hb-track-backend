"""
Router FastAPI para Memberships (vínculos user↔organization+role).

FASE 5 - Implementação completa.

Regras RAG aplicadas:
- R6/R7: Vínculo organizacional (pessoa, papel, clube, temporada)
- RDB9: Exclusividade de vínculo ativo
- R25/R26: Permissões por papel e escopo
- R42: Usuários sem vínculo ativo não podem operar
"""

import logging
from datetime import date
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.auth import get_current_context, require_role
from app.core.context import ExecutionContext
from app.core.db import get_db
from app.core.exceptions import NotFoundError, ValidationError
from app.models.membership import Membership as MembershipModel, MembershipStatus
from app.schemas.error import ErrorResponse
from app.schemas.rbac import (
    Membership,
    MembershipCreate,
    MembershipOrderBy,
    MembershipPaginatedResponse,
    MembershipUpdate,
    OrderDirection,
    RoleCode,
)
from app.services.membership_service import MembershipService

logger = logging.getLogger(__name__)

# Router principal para /v1/memberships/{id}
router = APIRouter(
    prefix="/memberships",
    tags=["memberships"],
)

# Router secundário para /v1/organizations/{org_id}/memberships
org_memberships_router = APIRouter(
    prefix="/organizations",
    tags=["memberships"],
)


# =============================================================================
# GET /v1/organizations/{organization_id}/memberships - Listar vínculos por organização
# =============================================================================

@org_memberships_router.get(
    "/{organization_id}/memberships",
    response_model=MembershipPaginatedResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Token inválido ou ausente"},
        403: {"model": ErrorResponse, "description": "Permissão insuficiente"},
    },
    summary="Listar vínculos por organização (paginado)",
    description="""
Lista paginada de vínculos (memberships) de uma organização.

**Regras aplicáveis:** R6/R7, RDB9, R25/R26
""",
)
async def list_memberships_by_organization(
    organization_id: UUID,
    db: Session = Depends(get_db),
    context: ExecutionContext = Depends(require_role(["dirigente", "coordenador"])),
    page: int = Query(1, ge=1, description="Número da página"),
    limit: int = Query(50, ge=1, le=100, description="Itens por página"),
    order_by: MembershipOrderBy = Query(
        MembershipOrderBy.CREATED_AT,
        description="Campo para ordenação"
    ),
    order_dir: OrderDirection = Query(
        OrderDirection.DESC,
        description="Direção da ordenação"
    ),
    is_active: Optional[bool] = Query(None, description="Filtrar por status ativo/inativo"),
    role_code: Optional[RoleCode] = Query(None, description="Filtrar por papel"),
):
    """
    Lista vínculos por organização (paginado).
    Ref: R6/R7, RDB9, R25/R26
    """
    service = MembershipService(db)
    
    # Converter role_code para role_id
    role_id = None
    if role_code:
        role_map = {"dirigente": 1, "coordenador": 2, "treinador": 3, "atleta": 4}
        role_id = role_map.get(role_code.value)
    
    # Converter is_active para status
    membership_status = None
    if is_active is not None:
        membership_status = MembershipStatus.ativo if is_active else MembershipStatus.inativo
    
    memberships, total = service.list_memberships(
        organization_id,
        role_id=role_id,
        status=membership_status,
        page=page,
        limit=limit,
    )
    
    pages = (total + limit - 1) // limit if total > 0 else 0
    
    return MembershipPaginatedResponse(
        items=[Membership.model_validate(m) for m in memberships],
        total=total,
        page=page,
        limit=limit,
        pages=pages,
    )


# =============================================================================
# POST /v1/organizations/{organization_id}/memberships - Criar vínculo
# =============================================================================

@org_memberships_router.post(
    "/{organization_id}/memberships",
    response_model=Membership,
    status_code=status.HTTP_201_CREATED,
    responses={
        401: {"model": ErrorResponse, "description": "Token inválido ou ausente"},
        403: {"model": ErrorResponse, "description": "Permissão insuficiente"},
        409: {"model": ErrorResponse, "description": "Vínculo ativo duplicado (RDB9)"},
        422: {"model": ErrorResponse, "description": "Payload inválido"},
    },
    summary="Criar vínculo para organização",
    description="""
Cria um novo vínculo (membership) user↔organization+role.

**Regras aplicáveis:** R6/R7, RDB9 (exclusividade)
""",
)
async def create_membership_for_organization(
    organization_id: UUID,
    payload: MembershipCreate,
    db: Session = Depends(get_db),
    context: ExecutionContext = Depends(require_role(["dirigente"])),
):
    """
    Cria vínculo para organização.
    Ref: R6/R7, RDB9
    """
    service = MembershipService(db)
    
    # Converter role_code para role_id
    role_map = {"dirigente": 1, "coordenador": 2, "treinador": 3, "atleta": 4}
    role_id = role_map.get(payload.role_code.value, 4)
    
    try:
        membership = service.create(
            organization_id=organization_id,
            user_id=payload.user_id,
            role_id=role_id,
            season_id=payload.season_id,
            start_date=payload.start_date,
        )
        db.commit()
        db.refresh(membership)
        
        logger.info(
            f"Created membership {membership.id} for user {payload.user_id} "
            f"in org {organization_id}"
        )
        
        return Membership.model_validate(membership)
        
    except ValueError as e:
        db.rollback()
        if "conflict_membership_active" in str(e):
            raise ValidationError("Usuário já possui vínculo ativo nesta organização (RDB9)")
        if "season_required" in str(e):
            raise ValidationError("season_id é obrigatório")
        raise


# =============================================================================
# GET /v1/memberships/{membership_id} - Obter vínculo por ID
# =============================================================================

@router.get(
    "/{membership_id}",
    response_model=Membership,
    responses={
        401: {"model": ErrorResponse, "description": "Token inválido ou ausente"},
        403: {"model": ErrorResponse, "description": "Permissão insuficiente"},
        404: {"model": ErrorResponse, "description": "Vínculo não encontrado"},
    },
    summary="Obter vínculo por ID",
    description="""
Retorna os dados de um vínculo específico.

**Regras aplicáveis:** R25/R26 (permissões)
""",
)
async def get_membership_by_id(
    membership_id: UUID,
    db: Session = Depends(get_db),
    context: ExecutionContext = Depends(get_current_context),
):
    """
    Obtém vínculo por ID.
    Ref: R6/R7
    """
    service = MembershipService(db)
    membership = service.get_by_id(membership_id)
    
    if not membership:
        raise NotFoundError(f"Membership {membership_id} not found")
    
    return Membership.model_validate(membership)


# =============================================================================
# PATCH /v1/memberships/{membership_id} - Atualizar vínculo
# =============================================================================

@router.patch(
    "/{membership_id}",
    response_model=Membership,
    responses={
        401: {"model": ErrorResponse, "description": "Token inválido ou ausente"},
        403: {"model": ErrorResponse, "description": "Permissão insuficiente"},
        404: {"model": ErrorResponse, "description": "Vínculo não encontrado"},
        422: {"model": ErrorResponse, "description": "Payload inválido"},
    },
    summary="Atualizar vínculo",
    description="""
Atualiza role_code e/ou is_active de um vínculo existente.

**Regras aplicáveis:** R6/R7, RDB9, R25/R26
""",
)
async def update_membership(
    membership_id: UUID,
    payload: MembershipUpdate,
    db: Session = Depends(get_db),
    context: ExecutionContext = Depends(require_role(["dirigente"])),
):
    """
    Atualiza vínculo.
    Ref: R6/R7, RDB9, R25/R26
    """
    service = MembershipService(db)
    membership = service.get_by_id(membership_id)
    
    if not membership:
        raise NotFoundError(f"Membership {membership_id} not found")
    
    # Atualizar campos fornecidos
    if payload.role_code is not None:
        role_map = {"dirigente": 1, "coordenador": 2, "treinador": 3, "atleta": 4}
        membership.role_id = role_map.get(payload.role_code.value, membership.role_id)
    
    if payload.is_active is not None:
        if payload.is_active:
            membership.status = MembershipStatus.ativo.value
            membership.end_date = None
        else:
            membership.status = MembershipStatus.inativo.value
            membership.end_date = date.today()
    
    db.commit()
    db.refresh(membership)
    
    logger.info(f"Updated membership {membership_id}")
    
    return Membership.model_validate(membership)


@router.post(
    "/{membership_id}/end",
    response_model=Membership,
    summary="Encerrar vínculo",
    description="""
Encerra um vínculo ativo (soft delete via status=inativo).

**Regras aplicáveis:** R7 (encerramento de vínculo)
""",
    responses={
        401: {"model": ErrorResponse, "description": "Token inválido ou ausente"},
        403: {"model": ErrorResponse, "description": "Permissão insuficiente"},
        404: {"model": ErrorResponse, "description": "Vínculo não encontrado"},
    },
)
async def end_membership(
    membership_id: UUID,
    end_date: Optional[date] = Query(None, description="Data de encerramento (default: hoje)"),
    db: Session = Depends(get_db),
    context: ExecutionContext = Depends(require_role(["dirigente"])),
):
    """
    Encerra vínculo.
    Ref: R7
    """
    service = MembershipService(db)
    membership = service.get_by_id(membership_id)
    
    if not membership:
        raise NotFoundError(f"Membership {membership_id} not found")
    
    membership = service.end_membership(membership, end_date)
    db.commit()
    db.refresh(membership)
    
    logger.info(f"Ended membership {membership_id}")
    
    return Membership.model_validate(membership)


# Incluir router secundário no principal
router.include_router(org_memberships_router)
