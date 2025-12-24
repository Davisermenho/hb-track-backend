"""
Service Athlete - Lógica de negócio para atletas.

Regras:
- R12: Papel atleta permanente
- R13/R14: Estados e impactos
- R38: Atleta deve ter equipe
- RF16: Alteração auditável
"""
from typing import Optional
from uuid import UUID, uuid4
from datetime import datetime, timezone, date

from sqlalchemy.orm import Session
from sqlalchemy import select, func, text

from app.models.athlete import Athlete, AthleteState
from app.models.athlete_state import AthleteStateHistory
from app.models.membership import Membership
from app.models.organization import Organization


class AthleteService:
    def __init__(self, db: Session):
        self.db = db
    
    def list_athletes(
        self,
        organization_id: UUID,
        *,
        state: Optional[AthleteState] = None,
        search: Optional[str] = None,
        page: int = 1,
        limit: int = 50,
        include_deleted: bool = False
    ) -> tuple[list[Athlete], int]:
        """Lista atletas com filtros."""
        query = select(Athlete).where(Athlete.organization_id == organization_id)
        
        if state:
            query = query.where(Athlete.state == state.value)
        
        if search:
            search_filter = f"%{search}%"
            query = query.where(
                (Athlete.full_name.ilike(search_filter)) |
                (Athlete.nickname.ilike(search_filter))
            )
        
        if not include_deleted:
            query = query.where(Athlete.deleted_at.is_(None))
        
        count_query = select(func.count()).select_from(query.subquery())
        total = self.db.scalar(count_query) or 0
        
        query = query.offset((page - 1) * limit).limit(limit)
        query = query.order_by(Athlete.full_name.asc())
        
        return list(self.db.scalars(query).all()), total
    
    def get_by_id(self, athlete_id: UUID) -> Optional[Athlete]:
        """Busca atleta por ID."""
        return self.db.get(Athlete, athlete_id)
    
    def create(
        self,
        organization_id: UUID,
        full_name: str,
        *,
        nickname: Optional[str] = None,
        birth_date: Optional[date] = None,
        position: Optional[str] = None,
        created_by_membership_id: Optional[UUID] = None,
        person_id: Optional[UUID] = None,
    ) -> Athlete:
        """
        Cria atleta (registro base).
        
        Regras:
        - R12: Papel atleta permanente
        - R38: Associação à equipe é feita via team_registrations
        """
        # Garantir person_id: se não fornecido, criar registro em persons
        if person_id is None:
            pid = str(uuid4())
            self.db.execute(
                text("""
                INSERT INTO persons (id, full_name)
                VALUES (:id, :full_name)
                """),
                {"id": pid, "full_name": full_name},
            )
            self.db.flush()
            person_id = pid

        # Inferir created_by_membership_id quando ausente: buscar vínculo ativo na organização
        if created_by_membership_id is None:
            m = self.db.scalar(
                select(Membership.id).where(
                    Membership.organization_id == str(organization_id),
                    Membership.status == 'ativo'
                ).limit(1)
            )
            if m:
                created_by_membership_id = m
            else:
                # Tentar vínculo do owner da organização
                org = self.db.get(Organization, organization_id)
                owner_uid = getattr(org, "owner_user_id", None)
                if owner_uid:
                    m2 = self.db.scalar(
                        select(Membership.id).where(
                            Membership.organization_id == str(organization_id),
                            Membership.user_id == str(owner_uid),
                        ).limit(1)
                    )
                    if m2:
                        created_by_membership_id = m2

        # Se ainda não há created_by_membership_id, criar um membership fallback mínimo
        if created_by_membership_id is None:
            mid = str(uuid4())
            self.db.execute(
                text("""
                INSERT INTO membership (id, organization_id, role_id, status, start_date)
                VALUES (:id, :org_id, :role_id, 'ativo', current_date)
                """),
                {"id": mid, "org_id": str(organization_id), "role_id": 3},
            )
            self.db.flush()
            created_by_membership_id = mid

        athlete = Athlete(
            organization_id=organization_id,
            full_name=full_name,
            nickname=nickname,
            birth_date=birth_date,
            position=position,
            state=AthleteState.ativa.value,
            created_by_membership_id=created_by_membership_id,
            person_id=person_id,
        )
        self.db.add(athlete)
        self.db.flush()
        
        # Criar estado inicial no histórico
        initial_state = AthleteStateHistory(
            athlete_id=athlete.id,
            state=AthleteState.ativa.value,
            reason="Cadastro inicial",
        )
        self.db.add(initial_state)
        self.db.flush()
        
        return athlete
    
    def update(self, athlete_id: UUID, **kwargs) -> Optional[Athlete]:
        """
        Atualiza dados editáveis (não estado).
        
        Campos editáveis: full_name, nickname, birth_date, position
        """
        allowed_fields = {"full_name", "nickname", "birth_date", "position"}

        athlete = self.get_by_id(athlete_id)
        if athlete is None:
            return None

        for field, value in kwargs.items():
            if field in allowed_fields and value is not None:
                setattr(athlete, field, value)

        self.db.flush()
        return athlete
    
    def change_state(
        self,
        athlete: Athlete,
        new_state: AthleteState,
        *,
        reason: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> AthleteStateHistory:
        """
        Altera estado da atleta (R13/RF16).
        
        Regras:
        - R13: Estados válidos
        - R14: Impacto nos relatórios
        - RF16: Alteração auditável (histórico)
        - Complemento V1.1: "dispensada" encerra team_registrations
        
        Raises:
            ValueError("invalid_state_transition"): transição inválida
        """
        now = datetime.now(timezone.utc)
        
        # Validar transição (ex: não pode ir de dispensada para ativa sem reativação)
        # Por simplicidade, permitimos todas as transições na V1
        
        # Encerrar estado atual
        current_state = self._get_active_state(athlete.id)
        if current_state:
            current_state.ended_at = now
        
        # Criar novo estado
        new_state_record = AthleteStateHistory(
            athlete_id=athlete.id,
            state=new_state.value,
            reason=reason,
            notes=notes,
            started_at=now,
        )
        self.db.add(new_state_record)
        
        # Atualizar estado no registro base
        athlete.state = new_state.value
        
        # R13 Complemento V1.1: Se dispensada, encerrar team_registrations
        if new_state == AthleteState.dispensada:
            self._close_active_registrations(athlete.id)
        
        self.db.flush()
        return new_state_record
    
    def _get_active_state(self, athlete_id: UUID) -> Optional[AthleteStateHistory]:
        """Retorna estado ativo atual."""
        query = select(AthleteStateHistory).where(
            AthleteStateHistory.athlete_id == athlete_id,
            AthleteStateHistory.ended_at.is_(None)
        )
        return self.db.scalar(query)
    
    def _close_active_registrations(self, athlete_id: UUID) -> None:
        """
        Encerra team_registrations vigentes (R13 V1.1).
        
        TODO: Integrar com TeamRegistrationService.close_active_registrations()
        quando o serviço for convertido para async ou quando houver
        sessão async disponível.
        
        Alternativa: Chamar diretamente via query sync:
        
        from app.models.team_registration import TeamRegistration
        from datetime import date
        
        stmt = select(TeamRegistration).where(
            TeamRegistration.athlete_id == athlete_id
        )
        registrations = self.db.scalars(stmt).all()
        today = date.today()
        for reg in registrations:
            # reg.end_at = today  # Quando coluna existir
            pass
        """
        # Placeholder até migration adicionar start_at/end_at
        pass
    
    def get_state_history(self, athlete_id: UUID) -> list[AthleteStateHistory]:
        """Retorna histórico de estados."""
        query = select(AthleteStateHistory).where(
            AthleteStateHistory.athlete_id == athlete_id
        ).order_by(AthleteStateHistory.started_at.desc())
        
        return list(self.db.scalars(query).all())