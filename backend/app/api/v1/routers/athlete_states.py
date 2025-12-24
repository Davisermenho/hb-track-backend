"""
Router AthleteStates - Histórico de estados.
Regras: R13, R14, RF16
"""
from uuid import UUID
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.core.db import get_db
from app.core.auth import get_current_user, MockUser
from app.services.athlete_service import AthleteService
from app.models.athlete import AthleteState


class StateChangeRequest(BaseModel):
    state: AthleteState
    reason: Optional[str] = None
    notes: Optional[str] = None


router = APIRouter(tags=["athlete-states"])


@router.get("/athletes/{athlete_id}/states")
def list_athlete_states(
    athlete_id: UUID,
    db: Session = Depends(get_db),
    current_user: MockUser = Depends(get_current_user),
):
    """
    Lista histórico de estados da atleta.
    Regras: R13, RF16
    """
    service = AthleteService(db)
    athlete = service.get_by_id(athlete_id)
    
    if not athlete:
        raise HTTPException(status_code=404, detail="not_found")
    
    states = service.get_state_history(athlete_id)
    return {"items": states}


@router.post("/athletes/{athlete_id}/state", status_code=status.HTTP_201_CREATED)
def change_athlete_state(
    athlete_id: UUID,
    data: StateChangeRequest,
    db: Session = Depends(get_db),
    current_user: MockUser = Depends(get_current_user),
):
    """
    Altera estado da atleta.
    
    Regras:
    - R13: Estados válidos (ativa, lesionada, dispensada)
    - R14: Impacto nos relatórios
    - RF16: Alteração auditável
    - V1.1: "dispensada" encerra team_registrations
    """
    service = AthleteService(db)
    athlete = service.get_by_id(athlete_id)
    
    if not athlete:
        raise HTTPException(status_code=404, detail="not_found")
    
    try:
        new_state = service.change_state(
            athlete,
            data.state,
            reason=data.reason,
            notes=data.notes,
        )
        return {"message": "Estado alterado", "new_state": new_state.state}
    except ValueError as e:
        if str(e) == "invalid_state_transition":
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "invalid_state_transition",
                    "message": "Transição de estado inválida",
                    "details": {"regra": "R13"}
                }
            )
        raise
