"""
Model: MatchAttendance

Presença/participação de atleta em jogo.

Estrutura:
- id: UUID PK
- match_id: UUID NOT NULL FK(matches)
- match_roster_id: UUID NOT NULL FK(match_roster) - referência ao roster
- athlete_id: UUID NOT NULL FK(athletes)
- played: boolean NOT NULL DEFAULT false - efetivamente entrou em quadra
- minutes_played: smallint - minutos jogados (null se não jogou)
- started: boolean - se foi titular
- comment: text - observações
- created_at, created_by_user_id, updated_at, deleted_at

Regras:
- Atleta deve estar no roster do jogo para ter attendance
- minutes_played deve ser <= duração do jogo (60 min padrão handebol)
- R19: Estatísticas primárias vinculadas a jogo + equipe
"""
from datetime import datetime
from typing import Optional
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, Text, text, Boolean, SmallInteger
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class MatchAttendance(Base):
    """
    Registro de presença/participação em jogo.
    
    Complementa o match_roster com dados de participação efetiva:
    - Se o atleta realmente jogou (played)
    - Quantos minutos participou (minutes_played)
    - Se foi titular (started)
    """
    __tablename__ = "match_attendance"
    
    # PK
    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
        server_default=text("gen_random_uuid()")
    )
    
    # FK para jogo
    match_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("matches.id"),
        nullable=False,
        index=True
    )
    
    # FK para roster (garante que atleta está convocado)
    match_roster_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("match_roster.id"),
        nullable=False
    )
    
    # FK para atleta (desnormalizado para queries rápidas)
    athlete_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("athletes.id"),
        nullable=False,
        index=True
    )
    
    # Efetivamente jogou?
    played: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False
    )
    
    # Minutos jogados (0-60 para handebol padrão, pode ser até 80 com prorrogação)
    minutes_played: Mapped[Optional[int]] = mapped_column(
        SmallInteger,
        nullable=True
    )
    
    # Foi titular?
    started: Mapped[Optional[bool]] = mapped_column(
        Boolean,
        nullable=True
    )
    
    # Comentário/observação
    comment: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True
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
    
    # Soft delete
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    
    deleted_reason: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True
    )
    
    def __repr__(self) -> str:
        return f"<MatchAttendance {self.id} match={self.match_id} athlete={self.athlete_id} played={self.played}>"
