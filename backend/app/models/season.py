"""
Season model.

Regras implementadas:
- RF4: Criação de temporada
- RF5: Edição de temporada
- RF5.1: Cancelamento (canceled_at)
- RF5.2: Interrupção (interrupted_at)
- RDB3: created_at/updated_at automáticos
- RDB4: Soft delete (deleted_at/deleted_reason)
- RDB8: Constraint starts_at < ends_at
- 6.1.1: Status derivado (planejada|ativa|interrompida|cancelada|encerrada)
- R34: organization_id para escopo organizacional

Schema DB:
  - starts_at/ends_at (não start_date/end_date)
  - year (int, unique)
  - is_active (boolean)
  - created_by_membership_id (uuid)
"""

from datetime import date, datetime, timezone
from typing import Optional, TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, ForeignKey, Integer, String, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.organization import Organization
    from app.models.team import Team


class Season(Base):
    """
    Temporada esportiva.

    Status derivado (6.1.1):
    - planejada: starts_at > hoje
    - ativa: starts_at <= hoje <= ends_at, sem canceled_at/interrupted_at
    - interrompida: interrupted_at preenchido
    - cancelada: canceled_at preenchido
    - encerrada: ends_at < hoje, sem canceled_at/interrupted_at
    """

    __tablename__ = "seasons"

    # Primary key — RDB2
    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )

    # Organization scope — R34
    organization_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("organizations.id"),
        nullable=False,
        index=True,
    )

    # Relationships
    organization: Mapped["Organization"] = relationship(
        "Organization",
        back_populates="seasons",
        lazy="selectin",
    )

    teams: Mapped[list["Team"]] = relationship(
        "Team",
        back_populates="season",
        lazy="selectin",
    )

    # Creator membership — RF4
    created_by_membership_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("membership.id", deferrable=True, initially="DEFERRED"),
        nullable=False,
    )

    # Core fields
    year: Mapped[int] = mapped_column(Integer, nullable=False, unique=True)
    name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    starts_at: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    ends_at: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=text("false"), nullable=False)

    # Status control — RF5.1, RF5.2, 6.1.1
    canceled_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    interrupted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Soft delete — RDB4
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    deleted_reason: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
    )

    # Timestamps — RDB3
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=text("now()"),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=text("now()"),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Constraints — RDB8
    __table_args__ = (
        CheckConstraint("starts_at < ends_at", name="ck_season_dates"),
    )

    @property
    def status(self) -> str:
        """
        Status derivado conforme 6.1.1.

        Prioridade:
        1. cancelada (canceled_at preenchido)
        2. interrompida (interrupted_at preenchido)
        3. encerrada (ends_at < hoje)
        4. ativa (starts_at <= hoje <= ends_at)
        5. planejada (starts_at > hoje ou starts_at é None)
        """
        today = date.today()

        if self.canceled_at is not None:
            return "cancelada"
        if self.interrupted_at is not None:
            return "interrompida"
        
        # Se não tem datas, considera planejada
        if self.starts_at is None or self.ends_at is None:
            return "planejada"
        
        if self.ends_at < today:
            return "encerrada"
        if self.starts_at <= today <= self.ends_at:
            return "ativa"
        return "planejada"

    # Aliases para compatibilidade com schemas/testes
    @property
    def start_date(self) -> Optional[date]:
        """Alias para starts_at (compatibilidade)."""
        return self.starts_at

    @start_date.setter
    def start_date(self, value: Optional[date]) -> None:
        self.starts_at = value

    @property
    def end_date(self) -> Optional[date]:
        """Alias para ends_at (compatibilidade)."""
        return self.ends_at

    @end_date.setter
    def end_date(self, value: Optional[date]) -> None:
        self.ends_at = value

    def __repr__(self) -> str:
        return f"<Season(id={self.id}, year={self.year}, name={self.name!r}, status={self.status})>"
