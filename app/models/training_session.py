"""
Model: TrainingSession (R18, R40)

Referências RAG:
- R18: Treinos são eventos operacionais, editáveis dentro dos limites do sistema
- R22: Dados de treino são métricas operacionais (carga, PSE, assiduidade)
- R40: Limite temporal de edição (10min autor; até 24h superior; >24h readonly)
- RDB3: Timestamps em UTC
- RDB4: Soft delete obrigatório
- RDB13: Após 24h exige admin_note para edição
"""
from datetime import datetime, timezone
from typing import Optional
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, Integer, Text, text, Boolean, Numeric, CheckConstraint, Enum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class TrainingSession(Base):
    """
    Sessão de treino.
    
    Regras:
    - R18: Evento operacional editável dentro dos limites
    - R40: Após 24h, somente leitura (exceto admin_note)
    - R22: Métricas operacionais (não estatísticas primárias)
    """
    __tablename__ = "training_sessions"
    
    # PK (RDB2)
    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
        server_default=text("gen_random_uuid()")
    )
    
    # Organization scope (R34)
    organization_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id"),
        nullable=False,
        index=True
    )
    
    # Criador (auditoria) - FK para users
    created_by_user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False
    )
    
    # Season context
    season_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("seasons.id"),
        nullable=True,
        index=True
    )
    
    # Team context (opcional - pode ser treino geral)
    team_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("teams.id"),
        nullable=True,
        index=True
    )
    
    # Data/hora do treino
    session_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True
    )
    
    # Tipo de sessão (obrigatório: quadra, fisico, video, reuniao, teste)
    session_type: Mapped[str] = mapped_column(
        nullable=False
    )
    
    # Campos opcionais
    main_objective: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    secondary_objective: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    planned_load: Mapped[Optional[int]] = mapped_column(nullable=True)
    group_climate: Mapped[Optional[int]] = mapped_column(nullable=True)
    intensity_target: Mapped[Optional[int]] = mapped_column(nullable=True)
    duration_planned_minutes: Mapped[Optional[int]] = mapped_column(nullable=True)
    location: Mapped[Optional[str]] = mapped_column(nullable=True)
    session_block: Mapped[Optional[str]] = mapped_column(nullable=True)
    
    # Fases de foco
    phase_focus_defense: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
    phase_focus_attack: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
    phase_focus_transition_offense: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
    phase_focus_transition_defense: Mapped[bool] = mapped_column(default=False, server_default=text("false"))

    # Relacionamento com microciclo (planejamento semanal)
    microcycle_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("training_microcycles.id"),
        nullable=True,
        index=True
    )

    # Estado da sessão (draft, scheduled, in_progress, pending_review, readonly)
    status: Mapped[str] = mapped_column(
        nullable=False,
        default='draft',
        server_default=text("'draft'")
    )

    # Execução automática (system actor)
    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    ended_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    duration_actual_minutes: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True
    )
    execution_outcome: Mapped[str] = mapped_column(
        Enum(
            "on_time",
            "delayed",
            "canceled",
            "shortened",
            "extended",
            name="training_execution_outcome_enum",
            create_type=False,
        ),
        nullable=False,
        server_default=text("'on_time'")
    )
    delay_minutes: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True
    )
    cancellation_reason: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True
    )
    post_review_completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    post_review_completed_by_user_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=True
    )
    post_review_deadline_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    # Revisão concluída (congelamento)
    closed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    closed_by_user_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=True
    )

    # Desvio de planejamento
    deviation_justification: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Justificativa de desvio em relação ao planejamento"
    )
    planning_deviation_flag: Mapped[bool] = mapped_column(
        default=False,
        server_default=text("false"),
        comment="Flag de desvio significativo (≥20pts ou ≥30% agregado)"
    )

    # Focos de treino (percentuais 0-100) - Análise estratégica /statistics/teams
    # Suporta 7 focos de handebol para correlação treino → jogo
    focus_attack_positional_pct: Mapped[Optional[float]] = mapped_column(
        Numeric(5, 2),
        nullable=True,
        comment="Percentual de foco em ataque posicionado (0-100)"
    )
    focus_defense_positional_pct: Mapped[Optional[float]] = mapped_column(
        Numeric(5, 2),
        nullable=True,
        comment="Percentual de foco em defesa posicionada (0-100)"
    )
    focus_transition_offense_pct: Mapped[Optional[float]] = mapped_column(
        Numeric(5, 2),
        nullable=True,
        comment="Percentual de foco em transição ofensiva (0-100)"
    )
    focus_transition_defense_pct: Mapped[Optional[float]] = mapped_column(
        Numeric(5, 2),
        nullable=True,
        comment="Percentual de foco em transição defensiva (0-100)"
    )
    focus_attack_technical_pct: Mapped[Optional[float]] = mapped_column(
        Numeric(5, 2),
        nullable=True,
        comment="Percentual de foco em ataque técnico (0-100)"
    )
    focus_defense_technical_pct: Mapped[Optional[float]] = mapped_column(
        Numeric(5, 2),
        nullable=True,
        comment="Percentual de foco em defesa técnica (0-100)"
    )
    focus_physical_pct: Mapped[Optional[float]] = mapped_column(
        Numeric(5, 2),
        nullable=True,
        comment="Percentual de foco em treino físico (0-100)"
    )
    
    # Soft delete (RDB4)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    deleted_reason: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True
    )
    
    # Timestamps (RDB3)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=text("now()"),
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        server_default=text("now()"),
        nullable=False
    )
    
    # Check constraints
    __table_args__ = (
        CheckConstraint(
            "status IN ('draft', 'scheduled', 'in_progress', 'pending_review', 'readonly')",
            name="check_training_session_status"
        ),
        CheckConstraint(
            "("
            "execution_outcome = 'on_time' "
            "AND delay_minutes IS NULL "
            "AND cancellation_reason IS NULL "
            "AND duration_actual_minutes IS NULL"
            ") OR ("
            "execution_outcome = 'delayed' "
            "AND delay_minutes IS NOT NULL "
            "AND delay_minutes > 0 "
            "AND cancellation_reason IS NULL"
            ") OR ("
            "execution_outcome = 'canceled' "
            "AND cancellation_reason IS NOT NULL "
            "AND delay_minutes IS NULL "
            "AND duration_actual_minutes IS NULL"
            ") OR ("
            "execution_outcome IN ('shortened', 'extended') "
            "AND duration_actual_minutes IS NOT NULL "
            "AND duration_actual_minutes > 0 "
            "AND delay_minutes IS NULL "
            "AND cancellation_reason IS NULL"
            ")",
            name="check_training_sessions_execution_outcome"
        ),
    )

    # Relationships
    wellness_posts = relationship(
        "WellnessPost",
        back_populates="training_session",
        lazy="selectin",
    )
    microcycle = relationship(
        "TrainingMicrocycle",
        back_populates="sessions",
        foreign_keys=[microcycle_id],
        lazy="selectin"
    )
    session_exercises = relationship(
        "SessionExercise",
        back_populates="session",
        lazy="selectin",
        cascade="all, delete-orphan"
        # Note: Ordenação por order_index feita explicitamente nas queries do service
    )

    @property
    def is_editable_by_author(self) -> bool:
        """
        Verifica se autor ainda pode editar (dentro de 10min).
        R40: 10 minutos para correções rápidas.
        """
        from datetime import timedelta
        cutoff = self.created_at + timedelta(minutes=10)
        return datetime.now(timezone.utc) <= cutoff
    
    @property
    def is_editable_by_superior(self) -> bool:
        """
        Verifica se superior pode editar (até 24h).
        R40: Até 24 horas, qualquer edição exige aprovação ou perfil superior.
        """
        from datetime import timedelta
        cutoff = self.created_at + timedelta(hours=24)
        return datetime.now(timezone.utc) <= cutoff
    
    @property
    def requires_admin_note(self) -> bool:
        """
        Verifica se edição requer admin_note (após 24h).
        R40: Após 24h, registro é somente leitura exceto por ação admin.
        """
        return not self.is_editable_by_superior

    def __repr__(self) -> str:
        return f"<TrainingSession {self.id} at {self.session_at}>"
