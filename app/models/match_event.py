"""
Model: MatchEvent ajustado para o schema real do banco.
"""
from datetime import datetime
from typing import Optional
from uuid import uuid4
from enum import Enum

from sqlalchemy import DateTime, Integer, Text, text, Numeric, literal
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, column_property

from app.models.base import Base


class EventType(str, Enum):
    """Tipos de eventos conforme tabela match_events (real)."""
    goal = "goal"
    shot = "shot"
    save = "save"
    turnover = "turnover"
    foul = "foul"
    card = "card"
    substitution = "substitution"
    timeout = "timeout"
    # Fallback genérico
    other = "other"


class MatchEvent(Base):
    """
    Evento de partida conforme schema real (match_events).
    """
    __tablename__ = "match_events"

    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
        server_default=text("gen_random_uuid()"),
    )

    match_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        index=True,
        nullable=False,
    )

    team_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        index=True,
        nullable=False,
    )

    opponent_team_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )

    athlete_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        index=True,
        nullable=True,
    )

    related_athlete_id: Mapped[Optional[UUID]] = mapped_column(
        "assisting_athlete_id",
        UUID(as_uuid=True),
        nullable=True,
    )

    secondary_athlete_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )

    # Tempo/periodização
    minute: Mapped[int] = mapped_column(
        "game_time_seconds",
        Integer,
        nullable=False,
    )

    period: Mapped[int] = mapped_column(
        "period_number",
        Integer,
        nullable=False,
    )

    # Posições em quadra
    x_position: Mapped[Optional[float]] = mapped_column(
        "x_coord",
        Numeric(5, 2),
        nullable=True,
    )

    y_position: Mapped[Optional[float]] = mapped_column(
        "y_coord",
        Numeric(5, 2),
        nullable=True,
    )

    # Tipo/subtipo
    event_type: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Soft delete (não existe na tabela real) - exposto como None
    deleted_at: Mapped[Optional[datetime]] = column_property(literal(None))
    deleted_reason: Mapped[Optional[str]] = column_property(literal(None))

    # Correção (não existe na tabela real) - exposto como None
    corrected_at: Mapped[Optional[datetime]] = column_property(literal(None))
    correction_note: Mapped[Optional[str]] = column_property(literal(None))
    corrected_by_membership_id: Mapped[Optional[UUID]] = column_property(literal(None))
    previous_value: Mapped[Optional[dict]] = column_property(literal(None))

    created_by_membership_id: Mapped[UUID] = mapped_column(
        "created_by_user_id",
        UUID(as_uuid=True),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        server_default=text("now()"),
        nullable=False,
    )

    updated_at: Mapped[Optional[datetime]] = column_property(literal(None))

    @property
    def was_corrected(self) -> bool:
        return False

    def __repr__(self) -> str:
        return f"<MatchEvent {self.event_type} at {self.minute}s (period {self.period})>"
