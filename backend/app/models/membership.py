"""
Model Membership - Vínculos organizacionais.

Regras:
- R5: Papéis não acumuláveis
- R6-R8: Vínculos organizacionais
- RDB9: Exclusividade de vínculo ativo

DB Schema (d004c0ffee04):
- id uuid PRIMARY KEY
- organization_id uuid NOT NULL REFERENCES organizations(id)
- user_id uuid REFERENCES users(id)
- role_id smallint NOT NULL REFERENCES roles(id)
- status text NOT NULL DEFAULT 'ativo' CHECK (status IN ('ativo','inativo','arquivado'))
- start_date date DEFAULT current_date
- end_date date CHECK (end_date IS NULL OR end_date >= start_date)
- created_at, updated_at timestamptz
"""

from datetime import date, datetime
from typing import Optional, TYPE_CHECKING
from enum import Enum

from sqlalchemy import Date, DateTime, ForeignKey, SmallInteger, String, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.organization import Organization
    from app.models.user import User
    from app.models.role import Role


class MembershipStatus(str, Enum):
    """Status possíveis do vínculo."""
    ativo = "ativo"
    inativo = "inativo"
    arquivado = "arquivado"


class Membership(Base):
    """
    Vínculo entre usuário/pessoa e organização.
    
    Regras aplicáveis:
    - R5: Papéis não acumuláveis (uma pessoa não pode ter múltiplos papéis ativos)
    - R6: Toda atuação ocorre por meio de vínculo
    - R7: Vínculo ativo e exclusividade
    - R8: Temporada obrigatória
    - RDB9: Exclusividade de vínculo ativo (trigger no DB)
    """

    __tablename__ = "membership"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )

    organization_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("organizations.id"),
        nullable=False,
        index=True,
    )

    user_id: Mapped[Optional[str]] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("users.id"),
        nullable=True,
        index=True,
    )

    person_id: Mapped[Optional[str]] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("persons.id"),
        nullable=True,
        index=True,
    )

    role_id: Mapped[int] = mapped_column(
        SmallInteger,
        ForeignKey("roles.id"),
        nullable=False,
        index=True,
    )

    status: Mapped[str] = mapped_column(
        String,
        server_default=text("'ativo'"),
        nullable=False,
    )

    start_date: Mapped[Optional[date]] = mapped_column(
        Date,
        server_default=text("current_date"),
        nullable=True,
    )

    end_date: Mapped[Optional[date]] = mapped_column(
        Date,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=text("now()"),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=text("now()"),
        nullable=False,
    )

    # Relationships
    organization: Mapped["Organization"] = relationship(
        "Organization",
        lazy="selectin",
    )

    user: Mapped[Optional["User"]] = relationship(
        "User",
        lazy="selectin",
    )

    # role: Mapped["Role"] = relationship(
    #     "Role",
    #     lazy="selectin",
    # )

    @property
    def is_active(self) -> bool:
        """Vínculo ativo se status='ativo' e end_date é None ou futuro."""
        if self.status != MembershipStatus.ativo.value:
            return False
        if self.end_date is None:
            return True
        return self.end_date >= date.today()

    def __repr__(self) -> str:
        return f"<Membership(id={self.id}, org={self.organization_id}, user={self.user_id}, status={self.status})>"
