"""
TeamRegistration model – Inscrição atleta↔equipe na temporada.

Referência:
- RDB10: Períodos não sobrepostos por pessoa+equipe+temporada (ENFORCED via constraint)
- R16/RD1-RD2: Categoria fixa na temporada; atuação só na própria ou acima
- R38: Atleta deve estar vinculada a pelo menos uma equipe para atuação
- R13 Complemento V1.1: Ao dispensar atleta, encerra participações vigentes

Migration: d020c0ffee20_add_start_end_team_registrations.py
Colunas start_at/end_at adicionadas com EXCLUDE constraint para RDB10.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import TYPE_CHECKING, Optional
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PgUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.athlete import Athlete
    from app.models.team import Team


class TeamRegistration(Base):
    """
    Inscrição de atleta em equipe para uma temporada/categoria.

    Regras:
    - UNIQUE (athlete_id, season_id, category_id): 1 inscrição por atleta/temporada/categoria
    - RDB10: Períodos não sobrepostos (start_at/end_at) - ENFORCED via EXCLUDE constraint
    - R38: Atleta precisa de pelo menos uma inscrição para atuar na temporada
    - R16: Categoria compatível com idade (validação no serviço)

    Campos:
    - id: UUID PK
    - athlete_id: FK → athletes (CASCADE)
    - season_id: FK → seasons (RESTRICT)
    - category_id: FK → categories (RESTRICT)
    - team_id: FK → teams (RESTRICT)
    - organization_id: UUID da organização
    - created_by_membership_id: UUID do membership que criou
    - role: papel/posição na equipe (opcional)
    - start_at: data de início (NOT NULL)
    - end_at: data de término, NULL se ativa
    - created_at, updated_at: timestamps
    """

    __tablename__ = "team_registrations"

    # PK
    id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )

    # FKs
    athlete_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True),
        ForeignKey("athletes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    season_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True),
        ForeignKey("seasons.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    category_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=False,
    )
    team_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True),
        ForeignKey("teams.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    # Organization e criador
    organization_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True),
        nullable=False,
        index=True,
    )
    created_by_membership_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True),
        nullable=False,
        index=True,
    )

    # Campos opcionais
    role: Mapped[Optional[str]] = mapped_column(
        String,
        nullable=True,
        comment="Papel/posição na equipe (ex: goleira, pivo, armadora)",
    )

    # Períodos de inscrição (RDB10) - adicionados em migration d020c0ffee20
    start_at: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        comment="Data de início da inscrição (RDB10)",
    )
    end_at: Mapped[Optional[date]] = mapped_column(
        Date,
        nullable=True,
        comment="Data de término; NULL = ativa (RDB10)",
    )

    # Relationships
    athlete: Mapped["Athlete"] = relationship(
        "Athlete",
        back_populates="team_registrations",
        lazy="selectin",
    )
    team: Mapped["Team"] = relationship(
        "Team",
        back_populates="registrations",
        lazy="selectin",
    )
    # season: Mapped["Season"] = relationship(...)  # TODO: quando Season model existir

    # Constraints
    __table_args__ = (
        UniqueConstraint(
            "athlete_id", "season_id", "category_id",
            name="uq_team_reg_athlete_season_category",
        ),
        CheckConstraint(
            "end_at IS NULL OR end_at >= start_at",
            name="ck_team_reg_date_order",
        ),
        Index("idx_team_reg_org", "organization_id"),
        Index("idx_team_reg_created_by_membership", "created_by_membership_id"),
    )

    # Properties
    @property
    def is_active(self) -> bool:
        """
        Verifica se a inscrição está ativa (RDB10).
        
        Ativa se end_at é NULL ou se está no futuro.
        """
        from datetime import date as dt_date
        return self.end_at is None or self.end_at >= dt_date.today()

    def __repr__(self) -> str:
        return (
            f"<TeamRegistration(id={self.id}, athlete_id={self.athlete_id}, "
            f"team_id={self.team_id}, season_id={self.season_id})>"
        )
