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

from sqlalchemy import DateTime, ForeignKey, Integer, Text, text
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
    
    # Criador (auditoria)
    created_by_membership_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("membership.id"),
        nullable=False,
        index=True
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
    
    # Conteúdo do treino
    main_objective: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Objetivo principal do treino"
    )
    
    planned_load: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Carga planejada (escala 0-10)"
    )
    
    actual_load_avg: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Média de carga realizada pelo grupo"
    )
    
    group_climate: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Clima do grupo (escala 1-5)"
    )
    
    highlight: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Destaques/observações do treino"
    )
    
    next_corrections: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Correções para próximas sessões"
    )
    
    # Admin note (R40 - necessário para edição após 24h)
    admin_note: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Nota administrativa para edição após 24h (R40)"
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
