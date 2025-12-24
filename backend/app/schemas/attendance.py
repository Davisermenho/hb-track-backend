"""
Schemas Pydantic para presenças em sessões de treino (Attendance).

Campos baseados na tabela attendance:
- id: UUID PK
- session_id: UUID NOT NULL (FK → training_sessions)
- athlete_id: UUID NOT NULL (FK → athletes)
- organization_id: UUID NOT NULL
- created_by_membership_id: UUID NOT NULL
- status: text NOT NULL CHECK ('presente'|'ausente'|'medico'|'lesionada')
- rpe: int CHECK 0-10 (opcional)
- internal_load: int (opcional)
- notes: text (opcional)
- created_at: timestamptz
- updated_at: timestamptz

Constraint:
- UNIQUE (session_id, athlete_id): 1 presença por atleta por sessão.
"""

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AttendanceStatus(str, Enum):
    """Status de presença em treino."""

    PRESENTE = "presente"
    AUSENTE = "ausente"
    MEDICO = "medico"
    LESIONADA = "lesionada"


class AttendanceBase(BaseModel):
    """Campos compartilhados de presença."""

    athlete_id: UUID = Field(..., description="ID do atleta")
    organization_id: UUID = Field(..., description="ID da organização")
    created_by_membership_id: UUID = Field(..., description="ID do membership que criou")
    status: AttendanceStatus = Field(..., description="Status de presença")
    rpe: Optional[int] = Field(None, ge=0, le=10, description="RPE (Rating of Perceived Exertion) - escala 0-10")
    internal_load: Optional[int] = Field(None, ge=0, description="Carga interna (calculada ou manual)")
    notes: Optional[str] = Field(None, description="Observações")


class AttendanceCreate(BaseModel):
    """Payload para criação de registro de presença."""

    athlete_id: UUID = Field(..., description="ID do atleta")
    organization_id: UUID = Field(..., description="ID da organização")
    created_by_membership_id: UUID = Field(..., description="ID do membership que criou")
    status: AttendanceStatus = Field(..., description="Status de presença")
    rpe: Optional[int] = Field(None, ge=0, le=10, description="RPE (Rating of Perceived Exertion) - escala 0-10")
    internal_load: Optional[int] = Field(None, ge=0, description="Carga interna (calculada ou manual)")
    notes: Optional[str] = Field(None, description="Observações")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "athlete_id": "123e4567-e89b-12d3-a456-426614174010",
                "organization_id": "123e4567-e89b-12d3-a456-426614174000",
                "created_by_membership_id": "123e4567-e89b-12d3-a456-426614174001",
                "status": "presente",
                "rpe": 7,
                "notes": "Atleta participou normalmente",
            }
        }
    )


class AttendanceUpdate(BaseModel):
    """Payload para atualização de registro de presença."""

    status: Optional[AttendanceStatus] = Field(None, description="Status de presença")
    rpe: Optional[int] = Field(None, ge=0, le=10, description="RPE (Rating of Perceived Exertion) - escala 0-10")
    internal_load: Optional[int] = Field(None, ge=0, description="Carga interna (calculada ou manual)")
    notes: Optional[str] = Field(None, description="Observações")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "presente",
                "rpe": 8,
                "notes": "Atualizado após revisão",
            }
        }
    )


class Attendance(AttendanceBase):
    """Resposta completa de registro de presença."""

    id: UUID = Field(..., description="ID do registro de presença")
    session_id: UUID = Field(..., description="ID da sessão de treino")
    created_at: datetime = Field(..., description="Data/hora de criação")
    updated_at: datetime = Field(..., description="Data/hora da última atualização")

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "123e4567-e89b-12d3-a456-426614174020",
                "session_id": "123e4567-e89b-12d3-a456-426614174002",
                "athlete_id": "123e4567-e89b-12d3-a456-426614174010",
                "organization_id": "123e4567-e89b-12d3-a456-426614174000",
                "created_by_membership_id": "123e4567-e89b-12d3-a456-426614174001",
                "status": "presente",
                "rpe": 7,
                "internal_load": 420,
                "notes": None,
                "created_at": "2025-01-20T10:00:00Z",
                "updated_at": "2025-01-20T12:00:00Z",
            }
        },
    )
