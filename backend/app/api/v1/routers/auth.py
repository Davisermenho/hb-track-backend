"""
Router: Autenticação

FASE 6 - Endurecimento e Segurança

Endpoints:
- POST /auth/login - Login com email e senha
- POST /auth/logout - Logout (invalidar token - futuro)
- GET /auth/me - Dados do usuário autenticado
- POST /auth/refresh - Renovar access token (futuro)

Referências RAG:
- R2: Usuário com email único
- R3: Super Admin pode operar sem vínculo
- R42: Vínculo ativo obrigatório (exceto superadmin)
"""
import logging
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr, Field

from app.core.db import get_db
from app.core.security import verify_password, create_access_token, hash_password
from app.core.context import ExecutionContext, get_current_context
from app.models.user import User
from app.models.membership import Membership
from app.models.role import Role
from app.models.person import Person
from app.schemas.error import ErrorCode

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])


# ============================================================================
# Schemas
# ============================================================================

class LoginRequest(BaseModel):
    """Requisição de login"""
    email: str = Field(..., min_length=5, description="Email do usuário")
    password: str = Field(..., min_length=1, description="Senha do usuário")


class LoginResponse(BaseModel):
    """Resposta de login com JWT"""
    access_token: str = Field(..., description="JWT access token")
    token_type: str = Field(default="bearer", description="Tipo do token")
    expires_in: int = Field(..., description="Expiração em segundos")
    user_id: str = Field(..., description="ID do usuário")
    full_name: Optional[str] = Field(None, description="Nome completo")
    email: str = Field(..., description="Email do usuário")
    role_code: str = Field(..., description="Papel do usuário")
    is_superadmin: bool = Field(..., description="Se é superadmin")
    organization_id: Optional[str] = Field(None, description="ID da organização")


class UserMeResponse(BaseModel):
    """Resposta do /auth/me"""
    user_id: str
    person_id: Optional[str]
    email: str
    full_name: Optional[str]
    role_code: str
    is_superadmin: bool
    membership_id: Optional[str]
    organization_id: Optional[str]


class ChangePasswordRequest(BaseModel):
    """Requisição de troca de senha"""
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, description="Nova senha (mínimo 8 caracteres)")


# ============================================================================
# Endpoints
# ============================================================================

@router.post(
    "/login",
    response_model=LoginResponse,
    summary="Login com email e senha",
    description="""
Autentica usuário e retorna JWT access token.

**Regras aplicáveis:**
- R2: Usuário com email único
- R42: Vínculo ativo obrigatório (exceto superadmin)
- R3: Superadmin pode operar sem vínculo
""",
    responses={
        401: {"description": "Email ou senha inválidos"},
        403: {"description": "Usuário sem vínculo ativo (R42)"},
    }
)
async def login(
    credentials: LoginRequest,
    db: Session = Depends(get_db)
) -> LoginResponse:
    """
    Login com email e senha.
    
    Retorna JWT access token.
    
    Ref: R2, R42, R3
    """
    # Buscar usuário por email
    user = db.query(User).filter(
        User.email == credentials.email,
        User.deleted_at.is_(None)
    ).first()
    
    if not user:
        logger.warning(f"Login failed: user not found for email {credentials.email}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error_code": ErrorCode.UNAUTHORIZED.value,
                "message": "Email ou senha inválidos"
            }
        )
    
    # Verificar senha
    if not user.password_hash or not verify_password(credentials.password, user.password_hash):
        logger.warning(f"Login failed: invalid password for user {user.id}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error_code": ErrorCode.UNAUTHORIZED.value,
                "message": "Email ou senha inválidos"
            }
        )
    
    # Verificar se usuário está bloqueado
    if user.is_locked:
        logger.warning(f"Login failed: user {user.id} is locked")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error_code": ErrorCode.UNAUTHORIZED.value,
                "message": "Usuário bloqueado"
            }
        )
    
    # Verificar status do usuário
    if user.status != "ativo":
        logger.warning(f"Login failed: user {user.id} status is {user.status}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error_code": ErrorCode.UNAUTHORIZED.value,
                "message": "Usuário inativo"
            }
        )
    
    # Validar vínculo ativo (exceto superadmin) - R42
    role_code = "dirigente"
    organization_id = None
    membership_id = None
    
    if not user.is_superadmin:
        active_membership = db.query(Membership).filter(
            Membership.person_id == user.person_id,
            Membership.status == "ativo"
        ).first()
        
        if not active_membership:
            logger.warning(f"Login failed: user {user.id} has no active membership (R42)")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "error_code": ErrorCode.NO_ACTIVE_MEMBERSHIP.value,
                    "message": "Usuário sem vínculo ativo não pode fazer login",
                    "details": {"constraint": "R42"}
                }
            )
        
        membership_id = active_membership.id
        organization_id = active_membership.organization_id
        
        # Buscar role code
        role = db.query(Role).filter(Role.id == active_membership.role_id).first()
        role_code = role.code if role else "atleta"
    else:
        # Superadmin: buscar organização única (R34)
        from app.models.organization import Organization
        org = db.query(Organization).filter(Organization.deleted_at.is_(None)).first()
        organization_id = org.id if org else None
    
    # Criar JWT
    from app.core.config import settings
    
    access_token = create_access_token(
        data={
            "sub": str(user.id),
            "person_id": str(user.person_id) if user.person_id else None,
            "role_code": role_code,
            "is_superadmin": user.is_superadmin,
            "organization_id": str(organization_id) if organization_id else None,
            "membership_id": str(membership_id) if membership_id else None,
        }
    )
    
    logger.info(f"Login successful for user {user.id} ({user.email})")
    
    return LoginResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=settings.JWT_EXPIRES_MINUTES * 60,
        user_id=str(user.id),
        full_name=user.full_name,
        email=user.email,
        role_code=role_code,
        is_superadmin=user.is_superadmin,
        organization_id=str(organization_id) if organization_id else None,
    )


@router.get(
    "/me",
    response_model=UserMeResponse,
    summary="Dados do usuário autenticado",
    description="Retorna informações do usuário autenticado a partir do JWT.",
    responses={
        401: {"description": "Token inválido ou ausente"},
    }
)
async def get_me(
    ctx: ExecutionContext = Depends(get_current_context),
) -> UserMeResponse:
    """
    Retorna dados do usuário autenticado.
    
    Ref: R42
    """
    # Buscar dados adicionais se necessário
    from app.core.db import get_db
    
    db: Session = next(get_db())
    try:
        user = db.query(User).filter(User.id == str(ctx.user_id)).first()
        
        return UserMeResponse(
            user_id=str(ctx.user_id),
            person_id=str(ctx.person_id) if ctx.person_id else None,
            email=user.email if user else "",
            full_name=user.full_name if user else None,
            role_code=ctx.role_code,
            is_superadmin=ctx.is_superadmin,
            membership_id=str(ctx.membership_id) if ctx.membership_id else None,
            organization_id=str(ctx.organization_id) if ctx.organization_id else None,
        )
    finally:
        db.close()


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Logout (placeholder)",
    description="""
Endpoint de logout.

**Nota:** Em uma implementação completa, este endpoint invalidaria o token em uma blacklist.
Por ora, o logout é tratado apenas no cliente (descarte do token).
""",
)
async def logout(
    ctx: ExecutionContext = Depends(get_current_context),
):
    """
    Logout do usuário.
    
    Nota: Token blacklist não implementado nesta versão.
    O cliente deve descartar o token localmente.
    """
    logger.info(f"Logout for user {ctx.user_id}")
    # TODO: Implementar token blacklist se necessário
    return None


@router.post(
    "/change-password",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Alterar senha",
    description="Altera a senha do usuário autenticado.",
    responses={
        401: {"description": "Senha atual incorreta"},
    }
)
async def change_password(
    payload: ChangePasswordRequest,
    ctx: ExecutionContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    """
    Altera a senha do usuário autenticado.
    """
    user = db.query(User).filter(User.id == str(ctx.user_id)).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"message": "Usuário não encontrado"}
        )
    
    # Verificar senha atual
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"message": "Senha atual incorreta"}
        )
    
    # Atualizar senha
    user.password_hash = hash_password(payload.new_password)
    user.updated_at = datetime.now(timezone.utc)
    db.commit()
    
    logger.info(f"Password changed for user {ctx.user_id}")
    return None
