"""
Model: Match (R19, RDB13)

Referências RAG:
- R19: Jogos são eventos oficiais; após finalizados, imutáveis
- RF14: Finalização de jogos por dirigentes, coordenadores, treinadores
- RF15: Reabertura apenas por Coordenador via ação administrativa auditada
- RDB13: Trigger bloqueia UPDATE em jogo finalizado
- 6.1.2: Estados de jogo (rascunho, em_revisao, finalizado)
"""
from datetime import datetime, date, timezone
from typing import Optional
from uuid import uuid4
from enum import Enum

from sqlalchemy import DateTime, Date, ForeignKey, Integer, Text, CheckConstraint, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class MatchStatus(str, Enum):
    """Estados do jogo (6.1.2)"""
    rascunho = "rascunho"
    em_revisao = "em_revisao"
    finalizado = "finalizado"


class MatchType(str, Enum):
    """Tipos de jogo (RD51)"""
    oficial = "oficial"
    amistoso = "amistoso"
    treino_jogo = "treino_jogo"


class Match(Base):
    """
    Partida/Jogo.
    
    Regras:
    - R19: Evento oficial, imutável após finalizado
    - RF15: Reabertura apenas por Coordenador (auditada)
    - RDB13: Trigger bloqueia UPDATE quando status=finalizado
    - RD8: Estatísticas só válidas se jogo validado
    """
    __tablename__ = "matches"
    
    __table_args__ = (
        CheckConstraint(
            "status IN ('rascunho', 'em_revisao', 'finalizado')",
            name="ck_matches_status"
        ),
        CheckConstraint(
            "match_type IN ('oficial', 'amistoso', 'treino_jogo')",
            name="ck_matches_type"
        ),
    )
    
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
    
    # Season context
    season_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("seasons.id"),
        nullable=False,
        index=True
    )
    
    # Team (nossa equipe)
    team_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("teams.id"),
        nullable=False,
        index=True
    )
    
    # Criador (auditoria)
    created_by_membership_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("membership.id"),
        nullable=False
    )
    
    # Dados do jogo
    match_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True
    )
    
    match_time: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    
    opponent_name: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Nome do adversário"
    )
    
    location: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Local do jogo (RD54)"
    )
    
    is_home: Mapped[Optional[bool]] = mapped_column(
        nullable=True,
        comment="Jogo em casa (mando)"
    )
    
    # Tipo de jogo (RD51)
    match_type: Mapped[str] = mapped_column(
        Text,
        default=MatchType.oficial.value,
        nullable=False
    )
    
    # Placar
    score_home: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Placar da equipe da casa"
    )
    
    score_away: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Placar do visitante"
    )
    
    # Status do jogo (6.1.2)
    status: Mapped[str] = mapped_column(
        Text,
        default=MatchStatus.rascunho.value,
        nullable=False,
        index=True
    )
    
    # Controle de finalização (RF14, RF15)
    finalized_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Data/hora da finalização (RF14)"
    )
    
    finalized_by_membership_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("membership.id"),
        nullable=True
    )
    
    validated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Data/hora da validação (RF15)"
    )
    
    validated_by_membership_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("membership.id"),
        nullable=True
    )
    
    # Reabertura (RF15)
    reopened_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Data/hora da reabertura (RF15)"
    )
    
    reopened_by_membership_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("membership.id"),
        nullable=True
    )
    
    # Notas administrativas
    admin_note: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Nota para correções auditadas (R23)"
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
    def is_finalized(self) -> bool:
        """Verifica se jogo está finalizado (R19)"""
        return self.status == MatchStatus.finalizado.value
    
    @property
    def is_editable(self) -> bool:
        """Verifica se jogo pode ser editado (RDB13)"""
        return not self.is_finalized
    
    @property
    def is_official(self) -> bool:
        """Verifica se é jogo oficial (RD51)"""
        return self.match_type == MatchType.oficial.value
    
    def __repr__(self) -> str:
        return f"<Match {self.id} vs {self.opponent_name} ({self.status})>"
