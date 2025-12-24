"""
Category model – Categorias de idade/competição.

Referência:
- R16/RD1-RD2: Categoria fixa na temporada; atuação só na própria ou acima
- Migration: ec0615343f42_add_seasons_categories_teams_.py

Tabela categories define faixas etárias e regras de atuação.
ID é SERIAL (int GENERATED ALWAYS AS IDENTITY).
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import CheckConstraint, Integer, String, text
from sqlalchemy.dialects.postgresql import TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Category(Base):
    """
    Categorias de idade/competição (ex: U14, U16, U18).

    Regras:
    - code: código único (ex: 'U14', 'U16')
    - label: nome descritivo (ex: 'Infantil', 'Cadete')
    - min_age/max_age: faixa etária permitida
    - Validação: min_age <= max_age

    Campos:
    - id: Serial (int GENERATED ALWAYS AS IDENTITY) PK
    - code: text NOT NULL UNIQUE
    - label: text NOT NULL
    - min_age: int
    - max_age: int
    - created_at, updated_at: timestamps
    """

    __tablename__ = "categories"

    # PK (SERIAL)
    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
        nullable=False,
    )

    # Campos
    code: Mapped[str] = mapped_column(
        String,
        unique=True,
        nullable=False,
        comment="Código da categoria (ex: 'U14', 'U16')",
    )
    label: Mapped[str] = mapped_column(
        String,
        nullable=False,
        comment="Nome descritivo (ex: 'Infantil', 'Cadete')",
    )
    min_age: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Idade mínima",
    )
    max_age: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Idade máxima",
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=text("now()"),
    )

    # Check constraint: min_age <= max_age
    __table_args__ = (
        CheckConstraint(
            "min_age <= max_age",
            name="ck_category_age_range",
        ),
    )

    def __repr__(self) -> str:
        return f"<Category(id={self.id}, code='{self.code}', label='{self.label}')>"
