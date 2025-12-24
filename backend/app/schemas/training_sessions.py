"""
Schemas Pydantic para sessões de treino (Training Sessions).

Campos baseados na tabela training_sessions:
- id: UUID PK
- organization_id: UUID NOT NULL
- created_by_membership_id: UUID NOT NULL
- session_at: timestamptz NOT NULL
- main_objective: text (opcional)
- planned_load: int (opcional)
- actual_load_avg: int (opcional)
- group_climate: int (opcional)
- highlight: text (opcional)
- next_corrections: text (opcional)
- created_at: timestamptz
- updated_at: timestamptz
"""

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class TrainingSessionBase(BaseModel):
    """Campos compartilhados de sessão de treino."""

    organization_id: UUID = Field(..., description="ID da organização")
    created_by_membership_id: UUID = Field(..., description="ID do membership que criou")
    session_at: datetime = Field(..., description="Data/hora da sessão de treino")
    main_objective: Optional[str] = Field(None, description="Objetivo principal do treino")
    planned_load: Optional[int] = Field(None, description="Carga planejada (escala 0-10)")
    group_climate: Optional[int] = Field(None, description="Clima do grupo (escala 1-5)")
    highlight: Optional[str] = Field(None, description="Destaques do treino")
    next_corrections: Optional[str] = Field(None, description="Correções para próximas sessões")


class TrainingSessionCreate(BaseModel):
    """Payload para criação de sessão de treino."""

    organization_id: UUID = Field(..., description="ID da organização")
    created_by_membership_id: UUID = Field(..., description="ID do membership que criou")
    session_at: datetime = Field(..., description="Data/hora da sessão de treino")
    main_objective: Optional[str] = Field(None, description="Objetivo principal do treino")
    planned_load: Optional[int] = Field(None, description="Carga planejada (escala 0-10)")
    group_climate: Optional[int] = Field(None, description="Clima do grupo (escala 1-5)")
    highlight: Optional[str] = Field(None, description="Destaques do treino")
    next_corrections: Optional[str] = Field(None, description="Correções para próximas sessões")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "organization_id": "123e4567-e89b-12d3-a456-426614174000",
                "created_by_membership_id": "123e4567-e89b-12d3-a456-426614174001",
                "session_at": "2025-01-20T10:00:00Z",
                "main_objective": "Preparação física e técnica",
                "planned_load": 8,
                "group_climate": 4,
            }
        }
    )


class TrainingSessionUpdate(BaseModel):
    """Payload para atualização de sessão de treino."""

    session_at: Optional[datetime] = Field(None, description="Data/hora da sessão de treino")
    main_objective: Optional[str] = Field(None, description="Objetivo principal do treino")
    planned_load: Optional[int] = Field(None, description="Carga planejada (escala 0-10)")
    actual_load_avg: Optional[int] = Field(None, description="Média de carga realizada")
    group_climate: Optional[int] = Field(None, description="Clima do grupo (escala 1-5)")
    highlight: Optional[str] = Field(None, description="Destaques do treino")
    next_corrections: Optional[str] = Field(None, description="Correções para próximas sessões")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "actual_load_avg": 7,
                "highlight": "Treino intenso, boa recuperação",
                "next_corrections": "Ajustar carga no próximo ciclo",
            }
        }
    )


class TrainingSession(TrainingSessionBase):
    """Resposta completa de sessão de treino."""

    id: UUID = Field(..., description="ID da sessão de treino")
    actual_load_avg: Optional[int] = Field(None, description="Média de carga realizada")
    created_at: datetime = Field(..., description="Data/hora de criação")
    updated_at: datetime = Field(..., description="Data/hora da última atualização")

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "123e4567-e89b-12d3-a456-426614174002",
                "organization_id": "123e4567-e89b-12d3-a456-426614174000",
                "created_by_membership_id": "123e4567-e89b-12d3-a456-426614174001",
                "session_at": "2025-01-20T10:00:00Z",
                "main_objective": "Preparação física e técnica",
                "planned_load": 8,
                "actual_load_avg": 7,
                "group_climate": 4,
                "highlight": "Boa intensidade geral",
                "next_corrections": "Melhorar transição defesa-ataque",
                "created_at": "2025-01-20T08:00:00Z",
                "updated_at": "2025-01-20T12:30:00Z",
            }
        },
    )


class TrainingSessionPaginatedResponse(BaseModel):
    """Resposta paginada de sessões de treino."""

    items: List[TrainingSession] = Field(..., description="Lista de sessões de treino")
    page: int = Field(..., ge=1, description="Número da página atual")
    limit: int = Field(..., ge=1, le=100, description="Itens por página")
    total: int = Field(..., ge=0, description="Total de itens")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "items": [
                    {
                        "id": "123e4567-e89b-12d3-a456-426614174002",
                        "organization_id": "123e4567-e89b-12d3-a456-426614174000",
                        "created_by_membership_id": "123e4567-e89b-12d3-a456-426614174001",
                        "session_at": "2025-01-20T10:00:00Z",
                        "main_objective": "Preparação física e técnica",
                        "planned_load": 8,
                        "actual_load_avg": 7,
                        "group_climate": 4,
                        "highlight": "Boa intensidade geral",
                        "next_corrections": None,
                        "created_at": "2025-01-20T08:00:00Z",
                        "updated_at": "2025-01-20T12:30:00Z",
                    }
                ],
                "page": 1,
                "limit": 50,
                "total": 1,
            }
        }
    )
