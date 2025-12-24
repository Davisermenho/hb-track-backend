"""
Router Athlete - Endpoints de atletas.
Regras: R12, R13, R14, R25/R26, R38, RF16
"""
from uuid import UUID
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.auth import get_current_user, MockUser
from app.services.athlete_service import AthleteService
from app.models.athlete import AthleteState
from app.schemas.athletes import (
    Athlete,
    AthleteCreate,
    AthleteUpdate,
    AthletePaginatedResponse,
)

router = APIRouter(prefix="/athletes", tags=["athletes"])


@router.get("", response_model=AthletePaginatedResponse)
def list_athletes(
    state: Optional[AthleteState] = Query(None),
    search: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: MockUser = Depends(get_current_user),
):
    """Lista atletas. Regras: R25/R26, R14"""
    service = AthleteService(db)
    items, total = service.list_athletes(
        organization_id=current_user.organization_id,
        state=state,
        search=search,
        page=page,
        limit=limit,
    )
    
    return AthletePaginatedResponse(
        items=[Athlete.model_validate(a) for a in items],
        page=page,
        limit=limit,
        total=total,
    )


@router.post("", response_model=Athlete, status_code=status.HTTP_201_CREATED)
def create_athlete(
    data: AthleteCreate,
    db: Session = Depends(get_db),
    current_user: MockUser = Depends(get_current_user),
):
    """Cria atleta. Regras: R12, R38"""
    service = AthleteService(db)
    
    athlete = service.create(
        organization_id=current_user.organization_id,
        full_name=data.full_name,
        nickname=data.nickname,
        birth_date=data.birth_date,
        position=data.position,
        created_by_membership_id=current_user.membership_id,
    )
    
    return Athlete.model_validate(athlete)


@router.get("/{athlete_id}", response_model=Athlete)
def get_athlete(
    athlete_id: UUID,
    db: Session = Depends(get_db),
    current_user: MockUser = Depends(get_current_user),
):
    """Retorna atleta por ID."""
    service = AthleteService(db)
    athlete = service.get_by_id(athlete_id)
    
    if not athlete or athlete.deleted_at:
        raise HTTPException(status_code=404, detail="not_found")
    
    if athlete.organization_id != current_user.organization_id:
        raise HTTPException(status_code=403, detail="permission_denied")
    
    return Athlete.model_validate(athlete)


@router.patch("/{athlete_id}", response_model=Athlete)
def update_athlete(
    athlete_id: UUID,
    data: AthleteUpdate,
    db: Session = Depends(get_db),
    current_user: MockUser = Depends(get_current_user),
):
    """Atualiza atleta. Regras: R25/R26"""
    service = AthleteService(db)
    athlete = service.get_by_id(athlete_id)
    
    if not athlete or athlete.deleted_at:
        raise HTTPException(status_code=404, detail="not_found")
    
    updated = service.update(athlete, **data.model_dump(exclude_unset=True))
    return Athlete.model_validate(updated)