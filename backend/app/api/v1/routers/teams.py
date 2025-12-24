"""
Router Team - Endpoints de equipes.
Regras: RF6, RF7, RF8, R25/R26, RF5.2
"""
from uuid import UUID
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.auth import get_current_user, MockUser
from app.services.team_service import TeamService
from app.schemas.teams import (
    TeamBase,
    TeamCreate,
    TeamUpdate,
    TeamPaginatedResponse,
)

router = APIRouter(tags=["teams"])


@router.get("", response_model=TeamPaginatedResponse)
def list_teams(
    season_id: Optional[UUID] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: MockUser = Depends(get_current_user),
):
    """
    Lista equipes da organização.
    Regras: R25/R26
    """
    service = TeamService(db)
    items, total = service.list_teams(
        organization_id=current_user.organization_id,
        season_id=season_id,
        page=page,
        limit=limit,
    )
    
    return TeamPaginatedResponse(
        items=[TeamBase.model_validate(t) for t in items],
        page=page,
        limit=limit,
        total=total,
    )


@router.post("", response_model=TeamBase, status_code=status.HTTP_201_CREATED)
def create_team(
    data: TeamCreate,
    db: Session = Depends(get_db),
    current_user: MockUser = Depends(get_current_user),
):
    """
    Cria nova equipe.
    Regras: RF6, RF5.2
    """
    service = TeamService(db)
    
    try:
        team = service.create(
            name=data.name,
            organization_id=current_user.organization_id,
            season_id=data.season_id,
            category_id=data.category_id,
            coach_membership_id=data.coach_membership_id,
        )
        return TeamBase.model_validate(team)
    except ValueError as e:
        error_map = {
            "season_not_found": (404, "Temporada não encontrada"),
            "season_locked": (409, "Temporada interrompida"),
        }
        code = str(e)
        if code in error_map:
            status_code, message = error_map[code]
            raise HTTPException(status_code=status_code, detail={"code": code, "message": message})
        raise


@router.get("/{team_id}", response_model=TeamBase)
def get_team(
    team_id: UUID,
    db: Session = Depends(get_db),
    current_user: MockUser = Depends(get_current_user),
):
    """Retorna equipe por ID."""
    service = TeamService(db)
    team = service.get_by_id(team_id)
    
    if not team:
        raise HTTPException(status_code=404, detail="not_found")
    
    # TODO: Habilitar após migration RDB4
    # if team.deleted_at:
    #     raise HTTPException(status_code=404, detail="not_found")
    
    if str(team.organization_id) != str(current_user.organization_id):
        raise HTTPException(status_code=403, detail="permission_denied")
    
    return TeamBase.model_validate(team)


@router.patch("/{team_id}", response_model=TeamBase)
def update_team(
    team_id: UUID,
    data: TeamUpdate,
    db: Session = Depends(get_db),
    current_user: MockUser = Depends(get_current_user),
):
    """Atualiza equipe. Regras: RF7"""
    service = TeamService(db)
    team = service.get_by_id(team_id)
    
    if not team:
        raise HTTPException(status_code=404, detail="not_found")
    
    # TODO: Habilitar após migration RDB4
    # if team.deleted_at:
    #     raise HTTPException(status_code=404, detail="not_found")
    
    updated = service.update(team, **data.model_dump(exclude_unset=True))
    return TeamBase.model_validate(updated)
