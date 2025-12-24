"""
Model: MatchEvent (RD1-RD91)

Referências RAG:
- R20: Estatísticas primárias vinculadas a um jogo
- R21: Estatísticas agregadas são derivadas
- R23: Correção permitida com justificativa obrigatória
- R24: Dado corrigido substitui anterior (preservado para auditoria)
- RD4: Participação em jogos requer convocação/lista oficial
- RD6: Substituições e tempo de jogo
- RD7: Participação disciplinar vs estatística
"""
from datetime import datetime, timezone
from typing import Optional
from uuid import uuid4
from enum import Enum

from sqlalchemy import DateTime, ForeignKey, Integer, Text, CheckConstraint, text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class EventType(str, Enum):
    """Tipos de eventos de partida (RD)"""
    # Gols
    goal = "goal"
    goal_7m = "goal_7m"
    own_goal = "own_goal"  # RD78
    
    # Arremessos
    shot = "shot"
    shot_blocked = "shot_blocked"  # RD45
    shot_saved = "shot_saved"
    shot_missed = "shot_missed"
    shot_7m = "shot_7m"  # RD23
    
    # Goleira
    save = "save"
    save_7m = "save_7m"  # RD75
    
    # Assistências
    assist = "assist"  # RD44
    
    # Disciplinar
    yellow_card = "yellow_card"  # RD68
    red_card = "red_card"  # RD25
    two_min_exclusion = "two_min_exclusion"  # RD24
    
    # Bolas
    turnover = "turnover"  # RD46
    steal = "steal"  # RD47
    interception = "interception"  # RD73
    block = "block"  # RD74
    
    # Faltas
    foul_offensive = "foul_offensive"  # RD39
    foul_defensive = "foul_defensive"  # RD48
    
    # Táticos
    counterattack = "counterattack"  # RD43
    timeout = "timeout"  # RD26
    
    # Substituições
    substitution_in = "substitution_in"  # RD6
    substitution_out = "substitution_out"  # RD6
    goalkeeper_line = "goalkeeper_line"  # RD22


class MatchEvent(Base):
    """
    Evento de partida (estatística primária).
    
    Regras:
    - R20: Estatísticas primárias vinculadas ao jogo
    - RD4: Atleta deve estar na convocação
    - R23/R24: Correções com justificativa e preservação
    """
    __tablename__ = "match_events"
    
    __table_args__ = (
        CheckConstraint(
            "minute >= 0 AND minute <= 90",
            name="ck_match_events_minute"
        ),
        CheckConstraint(
            "period IN ('1st', '2nd', 'OT1', 'OT2', '7m')",
            name="ck_match_events_period"
        ),
    )
    
    # PK (RDB2)
    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
        server_default=text("gen_random_uuid()")
    )
    
    # Match reference
    match_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("matches.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    # Athlete reference (RD4: deve estar na convocação)
    athlete_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("athletes.id"),
        nullable=False,
        index=True
    )
    
    # Tipo de evento
    event_type: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        index=True
    )
    
    # Tempo do evento
    minute: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="Minuto do jogo (0-90)"
    )
    
    second: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Segundo dentro do minuto (0-59)"
    )
    
    period: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default="1st",
        comment="Período: 1st, 2nd, OT1, OT2, 7m"
    )
    
    # Zona do arremesso (RD80)
    shot_zone: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Zona do arremesso (RD80)"
    )
    
    # Resultado do evento
    success: Mapped[Optional[bool]] = mapped_column(
        nullable=True,
        comment="Sucesso do evento (ex: gol convertido)"
    )
    
    # Atleta secundário (ex: assistência, substituição)
    related_athlete_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("athletes.id"),
        nullable=True,
        comment="Atleta relacionado (ex: quem deu assistência)"
    )
    
    # Notas e observações
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True
    )
    
    # Correções (R23/R24)
    corrected_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Data/hora da correção (R23)"
    )
    
    correction_note: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Justificativa da correção (R23)"
    )
    
    corrected_by_membership_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("membership.id"),
        nullable=True
    )
    
    # Valor anterior (R24: preservado para auditoria)
    previous_value: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True,
        comment="Valor antes da correção (R24)"
    )
    
    # Criador
    created_by_membership_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("membership.id"),
        nullable=False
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
    def is_goal(self) -> bool:
        """Verifica se é evento de gol"""
        return self.event_type in [EventType.goal.value, EventType.goal_7m.value]
    
    @property
    def is_disciplinary(self) -> bool:
        """Verifica se é evento disciplinar"""
        return self.event_type in [
            EventType.yellow_card.value,
            EventType.red_card.value,
            EventType.two_min_exclusion.value
        ]
    
    @property
    def was_corrected(self) -> bool:
        """Verifica se evento foi corrigido (R23)"""
        return self.corrected_at is not None
    
    def __repr__(self) -> str:
        return f"<MatchEvent {self.event_type} at {self.minute}' ({self.period})>"
