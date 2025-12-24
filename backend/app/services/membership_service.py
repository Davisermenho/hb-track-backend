"""
Service Membership - Lógica de negócio para vínculos organizacionais.

Regras:
- R5: Papéis não acumuláveis
- R6-R8: Vínculos organizacionais
- RDB9: Exclusividade de vínculo ativo
"""
from typing import Optional
from uuid import UUID
from datetime import date, datetime, timezone

from sqlalchemy.orm import Session
from sqlalchemy import select, func

from app.models.membership import Membership, MembershipStatus
from app.models.user import User


# Role IDs conforme seeds (d001c0ffee01)
ROLE_ATHLETE = 4
ROLE_COACH = 3
ROLE_COORDINATOR = 2
ROLE_DIRECTOR = 1
STAFF_ROLES = [ROLE_COACH, ROLE_COORDINATOR, ROLE_DIRECTOR]


class MembershipService:
    """
    Serviço para gerenciamento de vínculos organizacionais.
    
    Regras críticas:
    - RDB9: Exclusividade de vínculo ativo
      - Staff (1-3): 1 vínculo ativo por pessoa
      - Atleta (4): 1 vínculo ativo por pessoa + temporada
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def list_memberships(
        self,
        organization_id: UUID,
        *,
        user_id: Optional[UUID] = None,
        role_id: Optional[int] = None,
        status: Optional[MembershipStatus] = None,
        page: int = 1,
        limit: int = 50,
    ) -> tuple[list[Membership], int]:
        """Lista vínculos com filtros."""
        query = select(Membership).where(
            Membership.organization_id == str(organization_id)
        )
        
        if user_id:
            query = query.where(Membership.user_id == str(user_id))
        
        if role_id:
            query = query.where(Membership.role_id == role_id)
        
        if status:
            query = query.where(Membership.status == status.value)
        
        count_query = select(func.count()).select_from(query.subquery())
        total = self.db.scalar(count_query) or 0
        
        query = query.offset((page - 1) * limit).limit(limit)
        query = query.order_by(Membership.created_at.desc())
        
        return list(self.db.scalars(query).all()), total
    
    def get_by_id(self, membership_id: UUID) -> Optional[Membership]:
        """Busca vínculo por ID."""
        return self.db.scalar(
            select(Membership).where(Membership.id == str(membership_id))
        )
    
    def create(
        self,
        organization_id: UUID,
        user_id: UUID,
        role_id: int,
        *,
        season_id: Optional[UUID] = None,
        start_date: Optional[date] = None,
    ) -> Membership:
        """
        Cria vínculo organizacional.
        
        Regras:
        - RDB9: Verifica exclusividade antes de criar
        
        Raises:
            ValueError("conflict_membership_active"): RDB9 violada
        """
        # Exigir season_id (regra de negócio solicitada)
        if season_id is None:
            raise ValueError("season_required")

        # RDB9: Verificar exclusividade
        if self._has_active_membership(user_id, role_id, season_id):
            raise ValueError("conflict_membership_active")
        
        # Preencher person_id a partir do user (quando disponível)
        user = self.db.get(User, str(user_id))
        person_id = getattr(user, "person_id", None) if user is not None else None

        membership = Membership(
            organization_id=str(organization_id),
            user_id=str(user_id),
            person_id=person_id,
            role_id=role_id,
            status=MembershipStatus.ativo.value,
            start_date=start_date or date.today(),
        )
        self.db.add(membership)
        self.db.flush()

        return membership
    
    def end_membership(
        self,
        membership: Membership,
        end_date: Optional[date] = None,
    ) -> Membership:
        """
        Encerra vínculo (R9).
        
        Não altera histórico, apenas define end_date.
        """
        membership.end_date = end_date or date.today()
        membership.status = MembershipStatus.inativo.value
        self.db.flush()
        return membership
    
    def _has_active_membership(
        self,
        user_id: UUID,
        role_id: int,
        season_id: Optional[UUID] = None,
    ) -> bool:
        """
        RDB9: Verifica exclusividade de vínculo ativo.
        
        - Staff (COACH, COORDINATOR, DIRECTOR): 1 ativo por pessoa
        - Atleta: 1 ativo por pessoa + temporada
        
        O DB tem trigger que também valida isso, mas
        verificamos no backend para dar erro mais amigável.
        """
        query = select(Membership).where(
            Membership.user_id == str(user_id),
            Membership.status == MembershipStatus.ativo.value,
            Membership.end_date.is_(None),
        )
        
        if role_id == ROLE_ATHLETE:
            # Atleta: exclusividade por temporada
            # TODO: Adicionar filtro por season_id quando campo existir
            query = query.where(Membership.role_id == ROLE_ATHLETE)
        else:
            # Staff: exclusividade geral (não pode ter outro vínculo staff ativo)
            query = query.where(Membership.role_id.in_(STAFF_ROLES))
        
        return self.db.scalar(query) is not None
    
    def get_active_by_user(self, user_id: UUID) -> Optional[Membership]:
        """Retorna vínculo ativo do usuário."""
        return self.db.scalar(
            select(Membership).where(
                Membership.user_id == str(user_id),
                Membership.status == MembershipStatus.ativo.value,
                Membership.end_date.is_(None),
            )
        )
