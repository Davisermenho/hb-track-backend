"""
Schemas Pydantic para presença em jogos (Match Attendance).

Campos:
- match_id: UUID - jogo
- match_roster_id: UUID - entrada no roster
- athlete_id: UUID - atleta
- played: boolean - efetivamente jogou
- minutes_played: int (0-80) - minutos jogados
- started: boolean - foi titular
- comment: text - observações

Regras:
- Atleta deve estar no roster (match_roster_id obrigatório)
- minutes_played máximo = 80 (jogo com prorrogação)
- minutes_played só faz sentido se played=true
"""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


# Duração máxima de jogo (60min + 2x5min prorrogação + tempo extra)
MAX_MATCH_MINUTES = 80


class MatchAttendanceCreate(BaseModel):
    """
    Payload para criação de presença em jogo.
    match_id vem do path.
    """
    athlete_id: UUID = Field(..., description="ID do atleta")
    played: bool = Field(
        default=False,
        description="Se o atleta efetivamente jogou"
    )
    minutes_played: Optional[int] = Field(
        default=None,
        ge=0,
        le=MAX_MATCH_MINUTES,
        description="Minutos jogados (0-80)"
    )
    started: Optional[bool] = Field(
        default=None,
        description="Se foi titular"
    )
    comment: Optional[str] = Field(
        default=None,
        max_length=500,
        description="Comentário/observação"
    )

    @field_validator('minutes_played')
    @classmethod
    def validate_minutes_if_played(cls, v, info):
        """Se não jogou (played=false), minutes_played deve ser None ou 0."""
        played = info.data.get('played', False)
        if not played and v and v > 0:
            raise ValueError('minutes_played deve ser 0 ou null se played=false')
        return v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "athlete_id": "123e4567-e89b-12d3-a456-426614174010",
                "played": True,
                "minutes_played": 18,
                "started": False,
                "comment": "Entrou no segundo tempo"
            }
        }
    )


class MatchAttendanceUpdate(BaseModel):
    """Payload para atualização de presença em jogo."""
    played: Optional[bool] = Field(
        default=None,
        description="Se efetivamente jogou"
    )
    minutes_played: Optional[int] = Field(
        default=None,
        ge=0,
        le=MAX_MATCH_MINUTES,
        description="Minutos jogados"
    )
    started: Optional[bool] = Field(
        default=None,
        description="Se foi titular"
    )
    comment: Optional[str] = Field(
        default=None,
        max_length=500,
        description="Comentário"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "minutes_played": 25,
                "comment": "Ajustado após revisão"
            }
        }
    )


class MatchAttendance(BaseModel):
    """Resposta completa de presença em jogo."""
    id: UUID = Field(..., description="ID do registro")
    match_id: UUID = Field(..., description="ID do jogo")
    match_roster_id: UUID = Field(..., description="ID da entrada no roster")
    athlete_id: UUID = Field(..., description="ID do atleta")
    played: bool = Field(..., description="Se efetivamente jogou")
    minutes_played: Optional[int] = Field(default=None, description="Minutos jogados")
    started: Optional[bool] = Field(default=None, description="Se foi titular")
    comment: Optional[str] = Field(default=None, description="Comentário")
    created_at: datetime = Field(..., description="Data de criação")
    created_by_user_id: UUID = Field(..., description="Usuário que criou")
    updated_at: datetime = Field(..., description="Data de atualização")

    model_config = ConfigDict(from_attributes=True)


class AthleteMatchLoadSummary(BaseModel):
    """
    Resumo de carga de jogos do atleta.
    Complementa o AthleteLoadSummary de treinos.
    """
    athlete_id: UUID = Field(..., description="ID do atleta")
    total_matches: int = Field(default=0, description="Total de jogos convocado")
    total_played: int = Field(default=0, description="Total de jogos que efetivamente jogou")
    total_minutes: int = Field(default=0, description="Minutos totais jogados")
    total_started: int = Field(default=0, description="Jogos como titular")
    participation_rate: float = Field(default=0.0, description="Taxa de participação efetiva (%)")
    avg_minutes_per_match: float = Field(default=0.0, description="Média de minutos por jogo jogado")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "athlete_id": "123e4567-e89b-12d3-a456-426614174010",
                "total_matches": 10,
                "total_played": 8,
                "total_minutes": 240,
                "total_started": 3,
                "participation_rate": 80.0,
                "avg_minutes_per_match": 30.0
            }
        }
    )
