"""
Schemas Pydantic para wellness pré e pós-treino.

## Wellness Pré-Treino (wellness_pre)
Campos baseados na tabela wellness_pre:
- id: UUID PK
- session_id: UUID NOT NULL (FK → training_sessions)
- athlete_id: UUID NOT NULL (FK → athletes)
- organization_id: UUID NOT NULL
- created_by_membership_id: UUID NOT NULL
- sleep_hours: numeric(4,1) CHECK 0-24
- sleep_quality: int CHECK 1-5
- fatigue: int CHECK 0-10
- stress: int CHECK 0-10
- muscle_soreness: int CHECK 0-10
- pain: boolean DEFAULT false
- pain_level: int CHECK 0-10
- pain_location: text
- notes: text
- created_at/updated_at: timestamptz

Constraint: UNIQUE (session_id, athlete_id)

## Wellness Pós-Treino (wellness_post)
Campos baseados na tabela wellness_post:
- id: UUID PK
- session_id: UUID NOT NULL (FK → training_sessions)
- athlete_id: UUID NOT NULL (FK → athletes)
- organization_id: UUID NOT NULL
- created_by_membership_id: UUID NOT NULL
- minutes: int CHECK 0-300
- rpe: int CHECK 0-10
- internal_load: int CHECK >= 0 (calculado por trigger: minutes × rpe)
- fatigue_after: int CHECK 0-10
- mood_after: int CHECK 0-10
- notes: text
- created_at/updated_at: timestamptz

Constraint: UNIQUE (session_id, athlete_id)
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


# ==============================================================================
# WELLNESS PRE
# ==============================================================================


class WellnessPreBase(BaseModel):
    """Campos compartilhados de wellness pré-treino."""

    athlete_id: UUID = Field(..., description="ID do atleta")
    organization_id: UUID = Field(..., description="ID da organização")
    created_by_membership_id: UUID = Field(..., description="ID do membership que criou")
    sleep_hours: Optional[float] = Field(None, ge=0, le=24, description="Horas de sono")
    sleep_quality: Optional[int] = Field(None, ge=1, le=5, description="Qualidade do sono (1-5)")
    fatigue: Optional[int] = Field(None, ge=0, le=10, description="Nível de fadiga (0-10)")
    stress: Optional[int] = Field(None, ge=0, le=10, description="Nível de estresse (0-10)")
    muscle_soreness: Optional[int] = Field(None, ge=0, le=10, description="Dor muscular (0-10)")
    pain: bool = Field(False, description="Indica presença de dor")
    pain_level: Optional[int] = Field(None, ge=0, le=10, description="Nível de dor (0-10)")
    pain_location: Optional[str] = Field(None, description="Localização da dor")
    notes: Optional[str] = Field(None, description="Observações")


class WellnessPreCreate(BaseModel):
    """Payload para criação de wellness pré-treino."""

    athlete_id: UUID = Field(..., description="ID do atleta")
    organization_id: UUID = Field(..., description="ID da organização")
    created_by_membership_id: UUID = Field(..., description="ID do membership que criou")
    sleep_hours: Optional[float] = Field(None, ge=0, le=24, description="Horas de sono")
    sleep_quality: Optional[int] = Field(None, ge=1, le=5, description="Qualidade do sono (1-5)")
    fatigue: Optional[int] = Field(None, ge=0, le=10, description="Nível de fadiga (0-10)")
    stress: Optional[int] = Field(None, ge=0, le=10, description="Nível de estresse (0-10)")
    muscle_soreness: Optional[int] = Field(None, ge=0, le=10, description="Dor muscular (0-10)")
    pain: bool = Field(False, description="Indica presença de dor")
    pain_level: Optional[int] = Field(None, ge=0, le=10, description="Nível de dor (0-10)")
    pain_location: Optional[str] = Field(None, description="Localização da dor")
    notes: Optional[str] = Field(None, description="Observações")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "athlete_id": "123e4567-e89b-12d3-a456-426614174010",
                "organization_id": "123e4567-e89b-12d3-a456-426614174000",
                "created_by_membership_id": "123e4567-e89b-12d3-a456-426614174001",
                "sleep_hours": 7.5,
                "sleep_quality": 4,
                "fatigue": 3,
                "stress": 2,
                "muscle_soreness": 4,
                "pain": False,
            }
        }
    )


class WellnessPreUpdate(BaseModel):
    """Payload para atualização de wellness pré-treino."""

    sleep_hours: Optional[float] = Field(None, ge=0, le=24, description="Horas de sono")
    sleep_quality: Optional[int] = Field(None, ge=1, le=5, description="Qualidade do sono (1-5)")
    fatigue: Optional[int] = Field(None, ge=0, le=10, description="Nível de fadiga (0-10)")
    stress: Optional[int] = Field(None, ge=0, le=10, description="Nível de estresse (0-10)")
    muscle_soreness: Optional[int] = Field(None, ge=0, le=10, description="Dor muscular (0-10)")
    pain: Optional[bool] = Field(None, description="Indica presença de dor")
    pain_level: Optional[int] = Field(None, ge=0, le=10, description="Nível de dor (0-10)")
    pain_location: Optional[str] = Field(None, description="Localização da dor")
    notes: Optional[str] = Field(None, description="Observações")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "fatigue": 4,
                "stress": 3,
                "notes": "Ajustado após revisão",
            }
        }
    )


class WellnessPre(WellnessPreBase):
    """Resposta completa de wellness pré-treino."""

    id: UUID = Field(..., description="ID do registro de wellness pré-treino")
    session_id: UUID = Field(..., description="ID da sessão de treino")
    created_at: datetime = Field(..., description="Data/hora de criação")
    updated_at: datetime = Field(..., description="Data/hora da última atualização")

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "123e4567-e89b-12d3-a456-426614174030",
                "session_id": "123e4567-e89b-12d3-a456-426614174002",
                "athlete_id": "123e4567-e89b-12d3-a456-426614174010",
                "organization_id": "123e4567-e89b-12d3-a456-426614174000",
                "created_by_membership_id": "123e4567-e89b-12d3-a456-426614174001",
                "sleep_hours": 7.5,
                "sleep_quality": 4,
                "fatigue": 3,
                "stress": 2,
                "muscle_soreness": 4,
                "pain": False,
                "pain_level": None,
                "pain_location": None,
                "notes": None,
                "created_at": "2025-01-20T09:30:00Z",
                "updated_at": "2025-01-20T09:30:00Z",
            }
        },
    )


# ==============================================================================
# WELLNESS POST
# ==============================================================================


class WellnessPostBase(BaseModel):
    """Campos compartilhados de wellness pós-treino."""

    athlete_id: UUID = Field(..., description="ID do atleta")
    organization_id: UUID = Field(..., description="ID da organização")
    created_by_membership_id: UUID = Field(..., description="ID do membership que criou")
    minutes: Optional[int] = Field(None, ge=0, le=300, description="Duração do treino em minutos")
    rpe: Optional[int] = Field(None, ge=0, le=10, description="RPE (Rating of Perceived Exertion) - escala 0-10")
    internal_load: Optional[int] = Field(
        None, ge=0, description="Carga interna (minutes × rpe) - calculada por trigger"
    )
    fatigue_after: Optional[int] = Field(None, ge=0, le=10, description="Fadiga após treino (0-10)")
    mood_after: Optional[int] = Field(None, ge=0, le=10, description="Humor após treino (0-10)")
    notes: Optional[str] = Field(None, description="Observações")


class WellnessPostCreate(BaseModel):
    """Payload para criação de wellness pós-treino."""

    athlete_id: UUID = Field(..., description="ID do atleta")
    organization_id: UUID = Field(..., description="ID da organização")
    created_by_membership_id: UUID = Field(..., description="ID do membership que criou")
    minutes: Optional[int] = Field(None, ge=0, le=300, description="Duração do treino em minutos")
    rpe: Optional[int] = Field(None, ge=0, le=10, description="RPE (Rating of Perceived Exertion) - escala 0-10")
    internal_load: Optional[int] = Field(
        None, ge=0, description="Opcional - será recalculado se minutes e rpe presentes"
    )
    fatigue_after: Optional[int] = Field(None, ge=0, le=10, description="Fadiga após treino (0-10)")
    mood_after: Optional[int] = Field(None, ge=0, le=10, description="Humor após treino (0-10)")
    notes: Optional[str] = Field(None, description="Observações")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "athlete_id": "123e4567-e89b-12d3-a456-426614174010",
                "organization_id": "123e4567-e89b-12d3-a456-426614174000",
                "created_by_membership_id": "123e4567-e89b-12d3-a456-426614174001",
                "minutes": 60,
                "rpe": 7,
                "fatigue_after": 6,
                "mood_after": 7,
            }
        }
    )


class WellnessPostUpdate(BaseModel):
    """Payload para atualização de wellness pós-treino."""

    minutes: Optional[int] = Field(None, ge=0, le=300, description="Duração do treino em minutos")
    rpe: Optional[int] = Field(None, ge=0, le=10, description="RPE (Rating of Perceived Exertion) - escala 0-10")
    internal_load: Optional[int] = Field(
        None, ge=0, description="Recalculado automaticamente quando minutes/rpe são alterados"
    )
    fatigue_after: Optional[int] = Field(None, ge=0, le=10, description="Fadiga após treino (0-10)")
    mood_after: Optional[int] = Field(None, ge=0, le=10, description="Humor após treino (0-10)")
    notes: Optional[str] = Field(None, description="Observações")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "minutes": 75,
                "rpe": 8,
                "notes": "Treino estendido",
            }
        }
    )


class WellnessPost(WellnessPostBase):
    """Resposta completa de wellness pós-treino."""

    id: UUID = Field(..., description="ID do registro de wellness pós-treino")
    session_id: UUID = Field(..., description="ID da sessão de treino")
    created_at: datetime = Field(..., description="Data/hora de criação")
    updated_at: datetime = Field(..., description="Data/hora da última atualização")

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "123e4567-e89b-12d3-a456-426614174040",
                "session_id": "123e4567-e89b-12d3-a456-426614174002",
                "athlete_id": "123e4567-e89b-12d3-a456-426614174010",
                "organization_id": "123e4567-e89b-12d3-a456-426614174000",
                "created_by_membership_id": "123e4567-e89b-12d3-a456-426614174001",
                "minutes": 60,
                "rpe": 7,
                "internal_load": 420,
                "fatigue_after": 6,
                "mood_after": 7,
                "notes": None,
                "created_at": "2025-01-20T12:00:00Z",
                "updated_at": "2025-01-20T12:00:00Z",
            }
        },
    )
