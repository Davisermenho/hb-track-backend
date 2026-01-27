"""
Model: Match (ajustado para o schema real do banco)

O schema real (matches) possui colunas:
- id, season_id, competition_id, match_date, start_time, venue, phase, status,
  home_team_id, away_team_id, our_team_id, final_score_home, final_score_away,
  notes, created_at, created_by_user_id, updated_at, deleted_at, deleted_reason
"""
from datetime import datetime, date, time as time_type
from typing import Optional
from uuid import uuid4
from enum import Enum

from sqlalchemy import (
    DateTime,
    Date,
    Time,
    ForeignKey,
    Integer,
    Text,
    CheckConstraint,
    text,
    select,
    literal,
    Boolean,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, column_property

from app.models.base import Base
from app.models.team import Team


class MatchStatus(str, Enum):
    """Estados do jogo conforme constraints do banco."""
    scheduled = "scheduled"
    in_progress = "in_progress"
    finished = "finished"
    cancelled = "cancelled"


class MatchType(str, Enum):
    """Fase/Tipo do jogo conforme constraints do banco."""
    group = "group"
    semifinal = "semifinal"
    final = "final"
    friendly = "friendly"


class Match(Base):
    __tablename__ = "matches"

    __table_args__ = (
        CheckConstraint(
            "status IN ('scheduled', 'in_progress', 'finished', 'cancelled')",
            name="ck_matches_status"
        ),
        CheckConstraint(
            "phase IN ('group', 'semifinal', 'final', 'friendly')",
            name="ck_matches_phase"
        ),
    )

    # PK
    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
        server_default=text("gen_random_uuid()")
    )

    # Season / competição
    season_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("seasons.id"),
        nullable=False,
        index=True
    )

    competition_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("competitions.id"),
        nullable=True,
        index=True
    )

    match_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True
    )

    match_time: Mapped[Optional[time_type]] = mapped_column(
        "start_time",
        Time(timezone=False),
        nullable=True
    )

    location: Mapped[Optional[str]] = mapped_column(
        "venue",
        Text,
        nullable=True,
        comment="Local do jogo"
    )

    match_type: Mapped[str] = mapped_column(
        "phase",
        Text,
        default=MatchType.friendly.value,
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        Text,
        default=MatchStatus.scheduled.value,
        nullable=False,
        index=True
    )

    home_team_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("teams.id"),
        nullable=False,
        index=True
    )

    away_team_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("teams.id"),
        nullable=False,
        index=True
    )

    team_id: Mapped[UUID] = mapped_column(
        "our_team_id",
        UUID(as_uuid=True),
        ForeignKey("teams.id"),
        nullable=False,
        index=True
    )

    score_home: Mapped[Optional[int]] = mapped_column(
        "final_score_home",
        Integer,
        nullable=True
    )

    score_away: Mapped[Optional[int]] = mapped_column(
        "final_score_away",
        Integer,
        nullable=True
    )

    # Notas do jogo (usada como adversário no modelo legado)
    opponent_name: Mapped[Optional[str]] = mapped_column(
        "notes",
        Text,
        nullable=True
    )

    # Organização derivada da equipe
    organization_id: Mapped[UUID] = column_property(
        select(Team.organization_id)
        .where(Team.id == team_id)
        .correlate_except(Team)
        .scalar_subquery()
    )

    is_home: Mapped[Optional[bool]] = column_property(team_id == home_team_id)

    created_by_membership_id: Mapped[UUID] = mapped_column(
        "created_by_user_id",
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False
    )

    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    deleted_reason: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        server_default=text("now()"),
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        server_default=text("now()"),
        nullable=False
    )

    # Campos que não existem no schema real - expostos como None para compatibilidade
    finalized_at: Mapped[Optional[datetime]] = column_property(literal(None))
    finalized_by_membership_id: Mapped[Optional[UUID]] = column_property(literal(None))
    validated_at: Mapped[Optional[datetime]] = column_property(literal(None))
    validated_by_membership_id: Mapped[Optional[UUID]] = column_property(literal(None))
    reopened_at: Mapped[Optional[datetime]] = column_property(literal(None))
    reopened_by_membership_id: Mapped[Optional[UUID]] = column_property(literal(None))
    admin_note: Mapped[Optional[str]] = column_property(literal(None))

    @property
    def is_finalized(self) -> bool:
        return self.status == MatchStatus.finished.value

    @property
    def is_editable(self) -> bool:
        return not self.is_finalized

    @property
    def is_official(self) -> bool:
        return self.match_type != MatchType.friendly.value

    def __repr__(self) -> str:
        return f"<Match {self.id} status={self.status}>"
