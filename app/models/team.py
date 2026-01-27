"""
Model Team - Equipes esportivas.

Regras:
- RF6: Criação de equipe
- RDB4: Soft delete obrigatório

Estrutura REAL do banco (verificada via information_schema):
- id (uuid, PK)
- organization_id (uuid, FK, NOT NULL)
- name (varchar, NOT NULL)
- category_id (integer, FK, NOT NULL)
- gender (varchar, NOT NULL) - 'masculino', 'feminino', 'misto'
- is_our_team (boolean, NOT NULL)
- active_from (date, NULL)
- active_until (date, NULL)
- created_at (timestamptz, NOT NULL)
- updated_at (timestamptz, NOT NULL)
- created_by_user_id (uuid, NULL)
- deleted_at (timestamptz, NULL)
- deleted_reason (text, NULL)

NOTA: NÃO tem season_id, NÃO tem created_by_membership_id
"""
from datetime import datetime, date, timezone
from typing import Optional, TYPE_CHECKING
from uuid import uuid4
from decimal import Decimal

from sqlalchemy import String, Integer, DateTime, ForeignKey, Text, Boolean, Date, Numeric
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.organization import Organization
    from app.models.team_registration import TeamRegistration
    from app.models.season import Season
    from app.models.org_membership import OrgMembership
    from app.models.competition import Competition


class Team(Base):
    """
    Model Team - Equipes por categoria.
    
    Regras aplicáveis:
    - RF6: Criação de equipe (dirigente/coordenador)
    - RF8: Encerramento de equipes (soft delete)
    - RDB4: Exclusão lógica obrigatória
    - R34: Contexto organizacional obrigatório
    """
    __tablename__ = "teams"
    
    # ═══════════════════════════════════════════════════════════════════
    # Campos que EXISTEM no banco (verificado via information_schema)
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
    
    season_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("seasons.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
        comment="Temporada vinculada à equipe"
    )
    
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Nome da equipe (ex: 'IDEC', 'CEPRAEA')"
    )
    
    category_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
        comment="Categoria (ex: U14, U16, adulto)"
    )
    
    gender: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        comment="Gênero: 'masculino', 'feminino', 'misto'"
    )
    
    is_our_team: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        comment="True se é nossa equipe, False se é adversário"
    )
    
    active_from: Mapped[Optional[date]] = mapped_column(
        Date,
        nullable=True,
        comment="Data de início de atividade da equipe"
    )
    
    active_until: Mapped[Optional[date]] = mapped_column(
        Date,
        nullable=True,
        comment="Data de fim de atividade da equipe"
    )
    
    created_by_user_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=True,
        index=True,
        comment="Auditoria: usuário que criou a equipe"
    )
    
    coach_membership_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("org_memberships.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="RF7: Treinador principal atribuído à equipe"
    )
    
    created_by_membership_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("org_memberships.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Auditoria: membership que criou a equipe"
    )
    
    # Timestamps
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
    
    # Soft Delete (RDB4)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Soft delete timestamp (RDB4)"
    )
    
    deleted_reason: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Motivo do soft delete (RDB4)"
    )
    
    # Step 15: Configurações de alertas
    alert_threshold_multiplier: Mapped[Decimal] = mapped_column(
        Numeric(3, 1),
        nullable=False,
        default=2.0,
        comment="Step 15: Multiplicador para threshold de alertas wellness (1.0-3.0). 1.5=juvenis, 2.0=padrão, 2.5=tolerante"
    )
    
    # ═══════════════════════════════════════════════════════════════════
    # Relationships
    # ═══════════════════════════════════════════════════════════════════
    
    organization: Mapped["Organization"] = relationship(
        "Organization",
        back_populates="teams",
        lazy="selectin"
    )

    # Note: season relationship removed to avoid conflict with seasons
    # Use the @property season below instead

    seasons: Mapped[list["Season"]] = relationship(
        "Season",
        foreign_keys="Season.team_id",
        back_populates="team",
        lazy="selectin"
    )
    
    coach: Mapped[Optional["OrgMembership"]] = relationship(
        "OrgMembership",
        foreign_keys=[coach_membership_id],
        back_populates="coached_teams",
        lazy="selectin"
    )

    creator_membership: Mapped[Optional["OrgMembership"]] = relationship(
        "OrgMembership",
        foreign_keys=[created_by_membership_id],
        back_populates="created_teams",
        lazy="selectin"
    )
    
    # Inscrições de atletas nesta equipe (R38, RDB10)
    registrations: Mapped[list["TeamRegistration"]] = relationship(
        "TeamRegistration",
        back_populates="team",
        lazy="selectin"
    )

    # Competições relacionadas (V2)
    competitions: Mapped[list["Competition"]] = relationship(
        "Competition",
        foreign_keys="Competition.team_id",
        back_populates="team",
        lazy="selectin"
    )

    # Analytics cache (Step 16)
    analytics_cache: Mapped[list["TrainingAnalyticsCache"]] = relationship(
        "TrainingAnalyticsCache",
        back_populates="team",
        lazy="selectin"
    )

    # Alertas automáticos (Step 18)
    training_alerts: Mapped[list["TrainingAlert"]] = relationship(
        "TrainingAlert",
        back_populates="team",
        lazy="selectin",
        cascade="all, delete-orphan"
    )

    # Sugestões automáticas (Step 18)
    training_suggestions: Mapped[list["TrainingSuggestion"]] = relationship(
        "TrainingSuggestion",
        back_populates="team",
        lazy="selectin",
        cascade="all, delete-orphan"
    )

    # ═══════════════════════════════════════════════════════════════════
    # Métodos auxiliares
    # ═══════════════════════════════════════════════════════════════════

    @property
    def season(self) -> Optional["Season"]:
        """
        Retorna a temporada atual (primeira da lista).

        Note: This is a computed property to avoid conflicts with the seasons relationship.
        Código que usava team.season continuará funcionando.
        """
        return self.seasons[0] if self.seasons else None

    @property
    def is_deleted(self) -> bool:
        """Verifica se equipe foi soft-deleted (RDB4)."""
        return self.deleted_at is not None
    
    @property
    def is_active(self) -> bool:
        """Verifica se equipe está ativa baseado nas datas."""
        today = date.today()
        if self.is_deleted:
            return False
        if self.active_from and today < self.active_from:
            return False
        if self.active_until and today > self.active_until:
            return False
        return True
    
    def soft_delete(self, reason: str) -> None:
        """
        Executa soft delete da equipe (RDB4/RF8).
        
        Args:
            reason: Motivo obrigatório do soft delete
        """
        self.deleted_at = datetime.now(timezone.utc)
        self.deleted_reason = reason

    def __repr__(self) -> str:
        return f"<Team(id={self.id}, name='{self.name}', org={self.organization_id})>"
