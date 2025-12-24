"""
Model AthleteStateHistory - Histórico de estados da atleta.

Regras:
- R13: Estados da atleta
- RF16: Alteração auditável

DB Schema (d00ec0ffee0e):
- id uuid PRIMARY KEY
- athlete_id uuid NOT NULL REFERENCES athletes(id)
- state text NOT NULL CHECK (state IN ('ativa','lesionada','dispensada'))
- reason text
- notes text
- started_at timestamptz NOT NULL DEFAULT now()
- ended_at timestamptz
- created_at timestamptz NOT NULL DEFAULT now()
- updated_at timestamptz NOT NULL DEFAULT now()
"""
from datetime import datetime, timezone
from typing import Optional, TYPE_CHECKING
from uuid import uuid4

from sqlalchemy import Text, DateTime, ForeignKey, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.athlete import AthleteState

if TYPE_CHECKING:
    from app.models.athlete import Athlete


class AthleteStateHistory(Base):
    """Histórico de estados - 1 ativo por atleta (via unique index no DB)."""
    __tablename__ = "athlete_states"
    
    __table_args__ = (
        CheckConstraint(
            "state IN ('ativa', 'lesionada', 'dispensada')",
            name="ck_athlete_states_state"
        ),
        CheckConstraint(
            "ended_at IS NULL OR ended_at >= started_at",
            name="ck_athlete_states_dates"
        ),
    )
    
    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4
    )
    
    athlete_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("athletes.id", ondelete="CASCADE"),
        nullable=False
    )
    
    # Estado como text (alinhado com DB schema)
    state: Mapped[str] = mapped_column(Text, nullable=False)
    
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Período de vigência
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )
    ended_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    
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
    
    # Relationship
    athlete: Mapped["Athlete"] = relationship(
        "Athlete",
        back_populates="states"
    )
    
    @property
    def is_active(self) -> bool:
        """Estado ativo se ended_at é None."""
        return self.ended_at is None
    
    @property
    def state_enum(self) -> AthleteState:
        """Retorna o estado como enum."""
        return AthleteState(self.state)
    
    def __repr__(self) -> str:
        status = "active" if self.is_active else "ended"
        return f"<AthleteStateHistory {self.state} ({status})>"
