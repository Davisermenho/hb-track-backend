"""
Schemas para Team.
Ref: FASE 3 — Contrato Teams
Regras: RF6, RF7, RF8, RDB4
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class TeamBase(BaseModel):
    """Response completo de equipe."""
    id: UUID
    organization_id: UUID
    season_id: UUID
    name: str
    category_id: Optional[int] = None
    coach_membership_id: Optional[UUID] = None
    is_active: bool = True
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class TeamCreate(BaseModel):
    """
    Payload para criação de equipe (RF6).
    
    Regras:
    - RF6: Equipe vinculada à temporada
    - UNIQUE(season_id, category_id, name)
    """
    name: str = Field(..., min_length=1, max_length=100, description="Nome da equipe")
    season_id: UUID = Field(..., description="UUID da temporada")
    category_id: Optional[int] = Field(None, ge=1, description="ID da categoria")
    coach_membership_id: Optional[UUID] = Field(None, description="UUID do treinador responsável (RF7)")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "IDEC",
                "season_id": "123e4567-e89b-12d3-a456-426614174000",
                "category_id": 1,
            }
        }
    )


class TeamUpdate(BaseModel):
    """
    Payload para atualização de equipe.
    
    Regras:
    - RF7: Pode alterar coach_membership_id
    """
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    category_id: Optional[int] = Field(None, ge=1)
    coach_membership_id: Optional[UUID] = None
    is_active: Optional[bool] = None

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "IDEC Atualizado",
            }
        }
    )


class TeamPaginatedResponse(BaseModel):
    """Response paginado para listagem de equipes."""
    items: list[TeamBase]
    page: int
    limit: int
    total: int


# Schemas auxiliares

class TeamCoachAssignment(BaseModel):
    """Payload para associação de treinador (RF7)."""
    coach_membership_id: UUID


class TeamSoftDelete(BaseModel):
    """Payload para soft delete (RF8/RDB4)."""
    reason: str = Field(..., min_length=1, max_length=500)
