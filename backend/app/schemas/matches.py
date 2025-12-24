"""
Schemas Pydantic para Matches (Partidas).

Regras RAG aplicadas:
- R19: Partida registra opponent_name, status (rascunho/em_revisao/finalizado), etc.
- RF14/RF15: Status finalizado => Somente SuperAdmin pode reabrir
- RDB13: Tabela matches com campos de controle de status
- 6.1.2: Match status flow (rascunho -> em_revisao -> finalizado)
"""

from datetime import date, datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.match import MatchStatus, MatchType


class MatchBase(BaseModel):
    """
    Campos base para Match.
    Ref: R19, RDB13
    """
    match_date: date = Field(..., description="Data da partida")
    opponent_name: str = Field(..., min_length=1, max_length=200, description="Nome do adversário")
    match_type: MatchType = Field(default=MatchType.amistoso, description="Tipo da partida")
    is_home: bool = Field(default=True, description="Se é jogo em casa")
    location: Optional[str] = Field(None, max_length=200, description="Local da partida")


class MatchCreate(MatchBase):
    """
    Schema para criação de partida.
    Ref: RF6 - Partida vinculada a team -> season -> organization
    """
    team_id: UUID = Field(..., description="ID do time")
    # season_id e organization_id derivados do team
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "team_id": "123e4567-e89b-12d3-a456-426614174000",
                "match_date": "2024-03-15",
                "opponent_name": "Adversário FC",
                "match_type": "friendly",
                "is_home": True,
                "location": "Ginásio Municipal"
            }
        }
    )


class MatchUpdate(BaseModel):
    """
    Schema para atualização de partida.
    Ref: RF14 - Apenas campos editáveis quando status != finalizado
    """
    match_date: Optional[date] = None
    opponent_name: Optional[str] = Field(None, min_length=1, max_length=200)
    match_type: Optional[MatchType] = None
    is_home: Optional[bool] = None
    location: Optional[str] = Field(None, max_length=200)
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "opponent_name": "Novo Nome Adversário",
                "location": "Novo Local"
            }
        }
    )


class MatchStatusUpdate(BaseModel):
    """
    Schema para alteração de status da partida.
    Ref: 6.1.2, RF14, RF15
    - rascunho -> em_revisao: Treinador ou superior
    - em_revisao -> finalizado: Admin/SuperAdmin
    - finalizado -> em_revisao: APENAS SuperAdmin (reopen)
    """
    status: MatchStatus = Field(..., description="Novo status da partida")
    admin_note: Optional[str] = Field(None, max_length=500, description="Nota administrativa (obrigatória para reabrir)")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "em_revisao",
                "admin_note": "Revisão solicitada para correção de estatísticas"
            }
        }
    )


class MatchResponse(BaseModel):
    """
    Schema de resposta para partida.
    Ref: R19, RDB13
    """
    id: UUID
    organization_id: UUID
    season_id: UUID
    team_id: UUID
    match_date: date
    opponent_name: str
    match_type: MatchType
    is_home: bool
    location: Optional[str]
    status: MatchStatus
    
    # Campos de controle de status
    finalized_at: Optional[datetime] = Field(None, description="Data/hora da finalização")
    validated_at: Optional[datetime] = Field(None, description="Data/hora da validação")
    reopened_at: Optional[datetime] = Field(None, description="Data/hora da última reabertura")
    
    # Soft delete
    deleted_at: Optional[datetime] = None
    deleted_reason: Optional[str] = None
    
    # Auditoria
    admin_note: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    # Campos calculados
    is_finalized: bool = Field(default=False, description="Se a partida está finalizada")
    can_edit: bool = Field(default=True, description="Se a partida pode ser editada")
    
    model_config = ConfigDict(from_attributes=True)


class MatchSummary(BaseModel):
    """
    Schema resumido para listagens.
    """
    id: UUID
    match_date: date
    opponent_name: str
    match_type: MatchType
    is_home: bool
    status: MatchStatus
    
    model_config = ConfigDict(from_attributes=True)


class MatchList(BaseModel):
    """
    Schema para listagem paginada de partidas.
    Ref: RDB14 - Paginação padrão
    """
    items: list[MatchSummary]
    total: int
    page: int
    size: int
    pages: int


class MatchWithEvents(MatchResponse):
    """
    Schema de partida com eventos inclusos.
    Ref: RD1-RD91 - Eventos estatísticos
    """
    events: list["MatchEventResponse"] = []
    total_events: int = 0


# Import circular - definido aqui para uso em MatchWithEvents
from app.schemas.match_events import MatchEventResponse  # noqa: E402

MatchWithEvents.model_rebuild()
