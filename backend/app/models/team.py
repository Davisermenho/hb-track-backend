"""
Model Team - Equipes por temporada.

Regras:
- RF6: Criação de equipe
- RF7: Associação treinador-equipe (⚠️ coach_membership_id pendente migration)
- RF8: Soft delete (⚠️ deleted_at pendente migration)
- RDB4: Soft delete obrigatório (⚠️ pendente migration)

Estrutura atual do banco (ec0615343f42_add_seasons_categories_teams_.py):
- id, organization_id, created_by_membership_id, season_id, category_id, name
- created_at, updated_at
- UNIQUE(season_id, category_id, name)

Campos PENDENTES (precisam migration):
- coach_membership_id (FK memberships) — RF7
- is_active (boolean) — status explícito
- deleted_at, deleted_reason — RDB4 soft delete
"""
from datetime import datetime, timezone
from typing import Optional, TYPE_CHECKING
from uuid import uuid4

from sqlalchemy import String, Integer, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.organization import Organization
    from app.models.season import Season
    from app.models.team_registration import TeamRegistration
    # from app.models.membership import Membership  # Quando existir


class Team(Base):
    """
    Model Team - Equipes por temporada/categoria.
    
    Regras aplicáveis:
    - RF6: Criação de equipe (dirigente/coordenador)
    - RF7: Troca de treinador responsável
    - RF8: Encerramento de equipes (soft delete)
    - RDB4: Exclusão lógica obrigatória
    - R34: Contexto organizacional obrigatório
    
    Constraints (DB):
    - UNIQUE(season_id, category_id, name)
    - FK season_id → seasons(id) ON DELETE RESTRICT
    - FK category_id → categories(id) ON DELETE RESTRICT
    """
    __tablename__ = "teams"
    
    # ═══════════════════════════════════════════════════════════════════
    # Campos que EXISTEM no banco (migration ec0615343f42)
    # ═══════════════════════════════════════════════════════════════════
    
    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4
    )
    
    organization_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id"),
        nullable=False,
        index=True,
        comment="Contexto organizacional (R34)"
    )
    
    created_by_membership_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("membership.id"),  # Tabela membership (singular)
        nullable=False,
        index=True,
        comment="Auditoria: quem criou a equipe"
    )
    
    season_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("seasons.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
        comment="Temporada da equipe"
    )
    
    category_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
        comment="Categoria (ex: U14, U16, adulto)"
    )
    
    name: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Nome da equipe (ex: 'IDEC', 'CEPRAEA')"
    )
    
    # Timestamps (existem no banco com triggers)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )
    
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )
    
    # ═══════════════════════════════════════════════════════════════════
    # Campos PENDENTES (precisam migration para serem adicionados)
    # ═══════════════════════════════════════════════════════════════════
    
    # TODO: Adicionar via migration para RF7
    # coach_membership_id: Mapped[Optional[UUID]] = mapped_column(
    #     UUID(as_uuid=True),
    #     ForeignKey("memberships.id", ondelete="SET NULL"),
    #     nullable=True,
    #     index=True,
    #     comment="Treinador responsável (RF7)"
    # )
    
    # TODO: Adicionar via migration para RDB4
    # deleted_at: Mapped[Optional[datetime]] = mapped_column(
    #     DateTime(timezone=True),
    #     nullable=True,
    #     comment="Soft delete timestamp (RDB4)"
    # )
    
    # TODO: Adicionar via migration para RDB4
    # deleted_reason: Mapped[Optional[str]] = mapped_column(
    #     Text,
    #     nullable=True,
    #     comment="Motivo do soft delete (RDB4)"
    # )
    
    # TODO: Adicionar via migration se necessário
    # is_active: Mapped[bool] = mapped_column(
    #     Boolean,
    #     nullable=False,
    #     default=True,
    #     comment="Status ativo da equipe"
    # )
    
    # ═══════════════════════════════════════════════════════════════════
    # Relationships
    # ═══════════════════════════════════════════════════════════════════
    
    organization: Mapped["Organization"] = relationship(
        "Organization",
        back_populates="teams",
        lazy="selectin"
    )
    
    season: Mapped["Season"] = relationship(
        "Season",
        back_populates="teams",
        lazy="selectin"
    )
    
    # Categoria da equipe (usado para validação de idade - RD2/R16)
    # Relacionamento ainda não configurado (depende do model Category)
    # category: Mapped["Category"] = relationship(...)
    
    # Inscrições de atletas nesta equipe (R38, RDB10)
    registrations: Mapped[list["TeamRegistration"]] = relationship(
        "TeamRegistration",
        back_populates="team",
        lazy="selectin"
    )
    
    # TODO: Habilitar quando Membership model existir
    # created_by: Mapped["Membership"] = relationship(
    #     "Membership",
    #     foreign_keys=[created_by_membership_id],
    #     lazy="selectin"
    # )
    
    # TODO: Habilitar após migration RF7
    # coach: Mapped[Optional["Membership"]] = relationship(
    #     "Membership",
    #     foreign_keys=[coach_membership_id],
    #     lazy="selectin"
    # )
    
    # ═══════════════════════════════════════════════════════════════════
    # Métodos auxiliares
    # ═══════════════════════════════════════════════════════════════════
    
    def __repr__(self) -> str:
        return f"<Team(id={self.id}, name='{self.name}', season_id={self.season_id})>"
    
    # TODO: Habilitar após migration RDB4
    # @property
    # def is_deleted(self) -> bool:
    #     """Verifica se equipe foi soft-deleted (RDB4)."""
    #     return self.deleted_at is not None
    
    # def soft_delete(self, reason: str) -> None:
    #     """
    #     Executa soft delete da equipe (RDB4/RF8).
    #     
    #     Args:
    #         reason: Motivo obrigatório do soft delete
    #     """
    #     self.deleted_at = datetime.now(timezone.utc)
    #     self.deleted_reason = reason
