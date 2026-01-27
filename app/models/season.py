"""
Season model.

Regras implementadas:
- RF4: Criação de temporada
- RF5: Edição de temporada
- RF5.1: Cancelamento (canceled_at)
- RF5.2: Interrupção (interrupted_at)
- RDB3: created_at/updated_at automáticos
- RDB4: Soft delete (deleted_at/deleted_reason)

Estrutura REAL do banco (verificada via information_schema):
- id (uuid, PK)
- team_id (uuid, FK, NOT NULL) - FK para teams
- name (varchar, NOT NULL)
- year (integer, NOT NULL)
- competition_type (varchar, NULL)
- start_date (date, NOT NULL)
- end_date (date, NOT NULL)
- canceled_at (timestamptz, NULL)
- interrupted_at (timestamptz, NULL)
- created_at (timestamptz, NOT NULL)
- updated_at (timestamptz, NOT NULL)
- created_by_user_id (uuid, NULL)
- deleted_at (timestamptz, NULL)
- deleted_reason (text, NULL)

NOTA: NÃO tem organization_id, NÃO tem is_active, NÃO tem created_by_membership_id
"""

from datetime import date, datetime, timezone
from typing import Optional, TYPE_CHECKING
from uuid import UUID as PyUUID

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Integer, String, Text, select
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship, column_property

from app.models.base import Base
from app.models.team import Team

if TYPE_CHECKING:
    from app.models.team import Team


class Season(Base):
    """
    Temporada esportiva por equipe.

    V1.2: Temporada pertence a uma equipe (team_id), não organização.
    Uma equipe pode ter múltiplas temporadas para diferentes competições.

    Status derivado (6.1.1):
    - planejada: start_date > hoje
    - ativa: start_date <= hoje <= end_date, sem canceled_at/interrupted_at
    - interrompida: interrupted_at preenchido
    - cancelada: canceled_at preenchido
    - encerrada: end_date < hoje, sem canceled_at/interrupted_at
    """

    __tablename__ = "seasons"

    # Primary key
    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        server_default="gen_random_uuid()",
    )

    # Team scope - V1.2: temporada é por equipe
    team_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("teams.id"),
        nullable=False,
        index=True,
    )

    # Core fields
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    competition_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)

    # Status control — RF5.1, RF5.2
    canceled_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    interrupted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Audit
    created_by_user_id: Mapped[Optional[str]] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("users.id"),
        nullable=True,
        index=True,
    )

    # Timestamps — RDB3
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default="now()",
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default="now()",
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Soft delete — RDB4
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    deleted_reason: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Column property to expose organization_id via team (no column on seasons table)
    # Derivado via FK team_id; evita autoconcorrência explicitando correlate_except
    organization_id: Mapped[Optional[PyUUID]] = column_property(
        select(Team.organization_id)
        .where(Team.id == team_id)
        .correlate_except(Team)
        .scalar_subquery()
    )

    # Relationships
    team: Mapped["Team"] = relationship(
        "Team",
        foreign_keys=[team_id],
        back_populates="seasons",
        lazy="selectin",
    )

    # Constraints
    __table_args__ = (
        CheckConstraint("start_date < end_date", name="ck_season_dates"),
    )

    @property
    def status(self) -> str:
        """
        Status derivado conforme 6.1.1.

        Prioridade:
        1. cancelada (canceled_at preenchido)
        2. interrompida (interrupted_at preenchido)
        3. encerrada (end_date < hoje)
        4. ativa (start_date <= hoje <= end_date)
        5. planejada (start_date > hoje)
        """
        today = date.today()

        if self.canceled_at is not None:
            return "cancelada"
        if self.interrupted_at is not None:
            return "interrompida"
        if self.end_date < today:
            return "encerrada"
        if self.start_date <= today <= self.end_date:
            return "ativa"
        return "planejada"

    @property
    def is_deleted(self) -> bool:
        """Verifica se temporada foi soft-deleted (RDB4)."""
        return self.deleted_at is not None

    @property
    def is_active(self) -> bool:
        """True se status derivado estÇ¡ 'ativa'."""
        return self.status == "ativa"

    # Aliases legados para compatibilidade (código antigo usa starts_at/ends_at)
    @property
    def starts_at(self) -> date:
        return self.start_date

    @starts_at.setter
    def starts_at(self, value: date) -> None:
        self.start_date = value

    @property
    def ends_at(self) -> date:
        return self.end_date

    @ends_at.setter
    def ends_at(self, value: date) -> None:
        self.end_date = value

    def __repr__(self) -> str:
        return f"<Season(id={self.id}, year={self.year}, name={self.name!r}, status={self.status})>"
