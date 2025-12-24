"""
Model Athlete - Atletas do sistema.

Regras:
- R12: Papel atleta permanente no histórico
- R13/R14: Estados (ativa, lesionada, dispensada)
- R38: Atleta deve ter equipe na temporada
- RDB4: Soft delete
"""
from datetime import datetime, timezone, date
from typing import Optional, TYPE_CHECKING
from uuid import uuid4
from enum import Enum

from sqlalchemy import String, Date, DateTime, ForeignKey, Text, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.organization import Organization
    from app.models.athlete_state import AthleteStateHistory
    from app.models.team_registration import TeamRegistration


class AthleteState(str, Enum):
    """Estados possíveis do atleta (R13/R14)."""
    ativa = "ativa"
    lesionada = "lesionada"
    dispensada = "dispensada"


class Athlete(Base):
    """
    Representa um atleta no sistema.
    
    DB Schema (consolidado das migrations):
    - f04026216180: criação base (id, organization_id, created_by_membership_id, 
                     full_name, nickname, birth_date, position, timestamps)
    - d00cc0ffee0c: person_id (NOT NULL, FK persons)
    - d00ec0ffee0e: state (text com CHECK constraint)
    - d012c0ffee12: deleted_at, deleted_reason (soft delete)
    """
    __tablename__ = "athletes"
    
    __table_args__ = (
        CheckConstraint(
            "state IN ('ativa', 'lesionada', 'dispensada')",
            name="ck_athletes_state"
        ),
    )
    
    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4
    )
    
    organization_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id"),
        nullable=False
    )
    
    # Quem criou (auditoria)
    created_by_membership_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("membership.id"),  # Tabela membership (singular)
        nullable=False
    )
    
    # Vínculo com pessoa (obrigatório após migration d00cc0ffee0c)
    person_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("persons.id"),
        nullable=False
    )
    
    # Dados pessoais
    full_name: Mapped[str] = mapped_column(Text, nullable=False)
    nickname: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    birth_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    position: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Estado atual (R13/R14) - adicionado em d00ec0ffee0e
    state: Mapped[str] = mapped_column(
        Text,
        default=AthleteState.ativa.value,
        nullable=False
    )
    
    # Soft delete (RDB4) - adicionado em d012c0ffee12
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    deleted_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False
    )
    
    # Relationships
    organization: Mapped["Organization"] = relationship(
        "Organization",
        back_populates="athletes"
    )
    states: Mapped[list["AthleteStateHistory"]] = relationship(
        "AthleteStateHistory",
        back_populates="athlete",
        lazy="selectin"
    )
    
    # Inscrições em equipes (R38, RDB10)
    team_registrations: Mapped[list["TeamRegistration"]] = relationship(
        "TeamRegistration",
        back_populates="athlete",
        lazy="selectin"
    )
    
    # Helpers
    @property
    def is_active(self) -> bool:
        """Retorna True se atleta não foi soft-deleted."""
        return self.deleted_at is None
    
    @property
    def current_state(self) -> AthleteState:
        """Retorna o estado atual como enum."""
        return AthleteState(self.state)
    
    def __repr__(self) -> str:
        return f"<Athlete {self.full_name} ({self.state})>"
