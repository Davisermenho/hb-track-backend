"""
Model: Attendance

Tabela attendance (schema real):
- id: UUID PK
- training_session_id: UUID NOT NULL FK(training_sessions)
- team_registration_id: UUID NOT NULL FK(team_registrations)
- athlete_id: UUID NOT NULL FK(athletes)
- presence_status: VARCHAR(32) NOT NULL CHECK ('present'|'absent')
- minutes_effective: smallint
- comment: text
- source: VARCHAR(32) NOT NULL DEFAULT 'manual' CHECK ('manual'|'import'|'correction')
- participation_type: VARCHAR(32) CHECK ('full'|'partial'|'adapted'|'did_not_train')
- reason_absence: VARCHAR(32) CHECK ('medico'|'escola'|'familiar'|'opcional'|'outro')
- is_medical_restriction: boolean DEFAULT false
- created_at, created_by_user_id, updated_at, deleted_at, deleted_reason

Regras:
- R22: Dados de treino são métricas operacionais
- R40: Limite temporal de edição (10min autor; até 24h superior; >24h readonly)
- RF10: Podem registrar presença: Dirigentes, Coordenadores e Treinadores
- 2.X.2: Ao criar treino, sistema gera lista de atletas como "presença a marcar"
"""
from datetime import datetime
from typing import Optional
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, Text, text, Boolean, SmallInteger, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.training_session import TrainingSession
    from app.models.team_registration import TeamRegistration
    from app.models.athlete import Athlete
    from app.models.user import User


class Attendance(Base):
    """
    Registro de presença em sessão de treino.
    
    Regras:
    - RF10: Dirigentes, Coordenadores, Treinadores podem registrar
    - R40: Janela de edição limitada
    - 2.X.2: Atleta vinculada à equipe aparece na lista de presença
    """
    __tablename__ = "attendance"
    
    # PK
    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
        server_default=text("gen_random_uuid()")
    )
    
    # FK para sessão de treino
    training_session_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("training_sessions.id"),
        nullable=False,
        index=True
    )
    
    # FK para team_registration (vínculo ativo no momento)
    team_registration_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("team_registrations.id"),
        nullable=False
    )
    
    # FK para atleta
    athlete_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("athletes.id"),
        nullable=False,
        index=True
    )
    
    # Status de presença: 'present' ou 'absent'
    presence_status: Mapped[str] = mapped_column(
        String(32),
        nullable=False
    )
    
    # Minutos efetivos de participação
    minutes_effective: Mapped[Optional[int]] = mapped_column(
        SmallInteger,
        nullable=True
    )
    
    # Comentário/observação
    comment: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True
    )
    
    # Fonte do registro: 'manual', 'import', 'correction'
    source: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default='manual'
    )
    
    # Tipo de participação: 'full', 'partial', 'adapted', 'did_not_train'
    participation_type: Mapped[Optional[str]] = mapped_column(
        String(32),
        nullable=True
    )
    
    # Motivo de ausência: 'medico', 'escola', 'familiar', 'opcional', 'outro'
    reason_absence: Mapped[Optional[str]] = mapped_column(
        String(32),
        nullable=True
    )
    
    # Flag de restrição médica
    is_medical_restriction: Mapped[Optional[bool]] = mapped_column(
        Boolean,
        nullable=True,
        default=False
    )
    
    # Auditoria
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()")
    )
    
    created_by_user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False
    )
    
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now()")
    )
    
    # Campos de auditoria para correções (Step 5 - Plano Refatoração)
    # Quando source='correction', estes campos são preenchidos
    correction_by_user_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=True,
        comment="ID do usuário que realizou a correção (quando source=correction)"
    )

    correction_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Timestamp da correção (quando source=correction)"
    )

    # Soft delete
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    deleted_reason: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True
    )

    # Relationships
    training_session: Mapped[Optional["TrainingSession"]] = relationship(
        "TrainingSession",
        foreign_keys=[training_session_id],
        lazy="selectin"
    )

    team_registration: Mapped[Optional["TeamRegistration"]] = relationship(
        "TeamRegistration",
        foreign_keys=[team_registration_id],
        lazy="selectin"
    )

    athlete: Mapped[Optional["Athlete"]] = relationship(
        "Athlete",
        foreign_keys=[athlete_id],
        lazy="selectin"
    )

    created_by_user: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[created_by_user_id],
        back_populates="attendances_created",
        lazy="selectin"
    )

    correction_by_user: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[correction_by_user_id],
        lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<Attendance {self.id} session={self.training_session_id} athlete={self.athlete_id}>"
