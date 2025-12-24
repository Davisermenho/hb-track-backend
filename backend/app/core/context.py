"""
Contexto de execução para rastreabilidade e auditoria

FASE 6 - Autenticação JWT Real

Referências RAG:
- R6: Vínculo organizacional (pessoa, papel, clube, temporada)
- R33: Nada acontece fora de um vínculo
- R31: Ações críticas auditáveis
- R32: Log obrigatório (quem, quando, o quê)
- R3: Super Admin pode operar sem vínculo
- R42: Vínculo ativo obrigatório (exceto superadmin)
- R25/R26: Permissões por papel
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID, uuid4
import logging

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from jose import JWTError

logger = logging.getLogger(__name__)

# HTTP Bearer security scheme
security = HTTPBearer(auto_error=False)


@dataclass
class ExecutionContext:
    """
    Contexto de execução de uma requisição

    Usado para:
    - Auditoria (R31, R32)
    - Validação de permissões (R25, R26)
    - Enforcement de vínculos (R6, R33)

    Attributes:
        user_id: ID do usuário autenticado
        person_id: ID da pessoa (R1)
        membership_id: ID do vínculo ativo (R6)
        organization_id: ID da organização (R34 - único na V1)
        role_code: Código do papel (R4: dirigente, coordenador, treinador, atleta)
        is_superadmin: Se é Super Administrador (R3)
        request_id: ID único da requisição (para correlação de logs)
        timestamp: Timestamp da execução
    """
    user_id: UUID
    person_id: UUID
    membership_id: Optional[UUID]  # None apenas para superadmin (R3)
    organization_id: UUID
    role_code: str
    is_superadmin: bool
    request_id: str
    timestamp: datetime

    def can_bypass_rules(self) -> bool:
        """
        Verifica se pode ignorar travas operacionais

        Referência RAG:
        - R3: Super Administrador pode ignorar travas, mas é auditado
        """
        return self.is_superadmin

    def has_active_membership(self) -> bool:
        """
        Verifica se tem vínculo ativo

        Referência RAG:
        - R42: Usuários sem vínculo não operam (exceto superadmin)
        - RF3: Vínculo ativo obrigatório
        """
        return self.is_superadmin or self.membership_id is not None

    def to_audit_dict(self) -> dict:
        """
        Converte contexto para dict de auditoria

        Usado em audit_logs (R31, R32, RDB5)
        """
        return {
            "actor_user_id": str(self.user_id),
            "actor_person_id": str(self.person_id),
            "actor_membership_id": str(self.membership_id) if self.membership_id else None,
            "actor_organization_id": str(self.organization_id),
            "actor_role": self.role_code,
            "is_superadmin": self.is_superadmin,
            "request_id": self.request_id,
            "timestamp": self.timestamp.isoformat()
        }


async def get_current_context(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    x_request_id: Optional[str] = Header(None, alias="X-Request-ID"),
) -> ExecutionContext:
    """
    Obtém contexto de execução a partir do JWT

    FASE 6: Autenticação JWT Real

    Fluxo:
    1. Decodifica JWT
    2. Busca usuário no banco
    3. Valida vínculo ativo (R42, RF3) exceto superadmin
    4. Retorna ExecutionContext

    Raises:
        HTTPException 401: Token inválido ou ausente
        HTTPException 403: Usuário sem vínculo ativo (R42)
    """
    from app.core.db import get_db
    from app.core.security import decode_access_token
    from app.models.user import User
    from app.models.membership import Membership
    from app.models.organization import Organization
    from app.schemas.error import ErrorCode
    
    # Verificar se token foi fornecido
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error_code": ErrorCode.UNAUTHORIZED.value,
                "message": "Token de autenticação não fornecido"
            },
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    token = credentials.credentials
    request_id = x_request_id or str(uuid4())
    
    try:
        # Decodificar JWT
        payload = decode_access_token(token)
        user_id_str = payload.get("sub")
        
        if not user_id_str:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={
                    "error_code": ErrorCode.UNAUTHORIZED.value,
                    "message": "Token inválido: subject ausente"
                },
                headers={"WWW-Authenticate": "Bearer"}
            )
        
        user_id = UUID(user_id_str)
        
    except JWTError as e:
        logger.warning(f"JWT decode error: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error_code": ErrorCode.UNAUTHORIZED.value,
                "message": "Token inválido ou expirado"
            },
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    # Obter sessão do banco
    db: Session = next(get_db())
    
    try:
        # Buscar usuário
        user = db.query(User).filter(
            User.id == str(user_id),
            User.deleted_at.is_(None)
        ).first()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={
                    "error_code": ErrorCode.UNAUTHORIZED.value,
                    "message": "Usuário não encontrado"
                }
            )
        
        # Validar vínculo ativo (R42, RF3) exceto superadmin (R3)
        if not user.is_superadmin:
            active_membership = db.query(Membership).filter(
                Membership.person_id == user.person_id,
                Membership.status == "ativo"
            ).first()
            
            if not active_membership:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail={
                        "error_code": ErrorCode.NO_ACTIVE_MEMBERSHIP.value,
                        "message": "Usuário sem vínculo ativo não pode operar",
                        "details": {"constraint": "R42"}
                    }
                )
            
            membership_id = UUID(active_membership.id)
            organization_id = UUID(active_membership.organization_id)
            
            # Buscar role code
            from app.models.role import Role
            role = db.query(Role).filter(Role.id == active_membership.role_id).first()
            role_code = role.code if role else "atleta"
            
        else:
            # Superadmin pode não ter vínculo (R3)
            membership_id = None
            role_code = "dirigente"  # Default para superadmin
            
            # Buscar organização (único clube - R34)
            org = db.query(Organization).filter(Organization.deleted_at.is_(None)).first()
            organization_id = UUID(org.id) if org else UUID('00000000-0000-0000-0000-000000000000')
        
        # Criar contexto
        person_id = UUID(user.person_id) if user.person_id else UUID('00000000-0000-0000-0000-000000000000')
        
        return ExecutionContext(
            user_id=UUID(user.id),
            person_id=person_id,
            membership_id=membership_id,
            organization_id=organization_id,
            role_code=role_code,
            is_superadmin=user.is_superadmin,
            request_id=request_id,
            timestamp=datetime.now(timezone.utc)
        )
        
    finally:
        db.close()


def require_role(allowed_roles: list[str]):
    """
    Dependency para validar papel (FASE 6)

    Referências RAG:
    - R25: Permissões por papel
    - R26: Hierarquia (dirigente > coordenador > treinador > atleta)
    - R3: Superadmin bypassa todas as verificações

    Args:
        allowed_roles: Lista de papéis autorizados

    Returns:
        Dependency function que valida papel e retorna ExecutionContext

    Raises:
        HTTPException 403: Se papel não autorizado

    Exemplo:
        @router.post("/athletes")
        async def create_athlete(
            ctx: ExecutionContext = Depends(require_role(["coordenador", "dirigente"]))
        ):
            ...
    """
    from app.schemas.error import ErrorCode
    
    async def dependency(ctx: ExecutionContext = Depends(get_current_context)) -> ExecutionContext:
        if ctx.is_superadmin:
            return ctx  # Bypass (R3)
        
        if ctx.role_code not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "error_code": ErrorCode.FORBIDDEN.value,
                    "message": f"Papel '{ctx.role_code}' não autorizado para esta operação",
                    "details": {
                        "constraint": "R25",
                        "allowed_roles": allowed_roles,
                        "user_role": ctx.role_code
                    }
                }
            )
        
        return ctx
    
    return dependency


# Contexto mock para desenvolvimento/testes (FASE 2 - mantido para compatibilidade)
def get_mock_context() -> ExecutionContext:
    """
    Contexto mock para testes e desenvolvimento inicial

    ATENÇÃO: Use get_current_context() em produção
    """
    return ExecutionContext(
        user_id=uuid4(),
        person_id=uuid4(),
        membership_id=uuid4(),
        organization_id=uuid4(),
        role_code="coordenador",  # Mock como coordenador (acesso total - R26)
        is_superadmin=False,
        request_id=str(uuid4()),
        timestamp=datetime.now(timezone.utc)
    )
