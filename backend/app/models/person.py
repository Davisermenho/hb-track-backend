"""
Model: Person (R1)

Referências RAG:
- R1: Pessoa é entidade raiz (pode ser atleta ou não)
- RDB2: PKs são UUID v4 server-generated
- RDB3: Timestamps em UTC
- RDB4: Soft delete obrigatório
"""
from datetime import date, datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Column, String, Date, Text, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.user import User


class Person(Base):
    """
    Model Person - Pessoas/Entidades físicas do sistema

    Representa uma pessoa física no sistema (R1). Pode ser vinculada a um usuário
    e assumir diferentes papéis através de memberships.
    """
    __tablename__ = "persons"

    # PK (RDB2)
    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        server_default=text("gen_random_uuid()")
    )

    # Dados básicos (R1)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    birth_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    cpf: Mapped[Optional[str]] = mapped_column(String(11), nullable=True, unique=True)

    # Contato
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    email: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # Endereço
    address_street: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    address_number: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    address_complement: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    address_neighborhood: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    address_city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    address_state: Mapped[Optional[str]] = mapped_column(String(2), nullable=True)
    address_zip_code: Mapped[Optional[str]] = mapped_column(String(8), nullable=True)

    # Observações
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Soft delete (RDB4)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Timestamps (RDB3)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    # Relationships
    user: Mapped[Optional["User"]] = relationship(
        "User",
        back_populates="person",
        uselist=False
    )

    def __repr__(self) -> str:
        return f"<Person(id={self.id}, full_name={self.full_name!r})>"
