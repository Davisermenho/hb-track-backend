"""
Router para presenças em jogos (Match Attendance).

Rotas canônicas:
/teams/{team_id}/matches/{match_id}/attendance[...]

Regras aplicáveis:
- R19: Estatísticas primárias vinculadas a jogo + equipe
- R13: Flags de restrição (injured, suspended_until) bloqueiam participação
- RD4/RD7: Participação oficial exige convocação (roster)
- R25/R26: Permissões por papel e escopo
- R29/R33: Sem DELETE físico; histórico com rastro
- RF5.2: Temporada interrompida bloqueia criação/edição

Pré-condições:
- Atleta deve estar no roster do jogo
- team_registration ativo na temporada do jogo
"""
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.deps.auth import permission_dep
from app.core.cache import invalidate_report_cache
from app.core.context import ExecutionContext
from app.core.db import get_db
from app.core.permissions import require_team_registration_in_season
from app.models.match import Match
from app.models.match_attendance import MatchAttendance as MatchAttendanceModel
from app.models.match_roster import MatchRoster as MatchRosterModel
from app.models.season import Season
from app.models.team import Team
from app.schemas.match_attendance import (
    MatchAttendance,
    MatchAttendanceCreate,
    MatchAttendanceUpdate,
    AthleteMatchLoadSummary,
)

router = APIRouter(tags=["match-attendance"])
scoped_router = APIRouter(prefix="/teams/{team_id}", tags=["match-attendance"])


def _get_match_scoped(
    db: Session,
    ctx: ExecutionContext,
    team_id: UUID,
    match_id: UUID
) -> Match:
    """
    Busca match verificando escopo via season -> team -> organization.
    """
    query = (
        select(Match)
        .join(Season, Season.id == Match.season_id)
        .join(Team, Team.id == Season.team_id)
        .where(
            Match.id == match_id,
            Season.team_id == team_id,
            Match.deleted_at.is_(None)
        )
    )
    if not ctx.is_superadmin:
        query = query.where(Team.organization_id == ctx.organization_id)
    
    match = db.execute(query).scalar_one_or_none()
    if not match:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="match_not_found")
    return match


def _get_roster_entry(
    db: Session,
    match_id: UUID,
    team_id: UUID,
    athlete_id: UUID
) -> Optional[MatchRosterModel]:
    """
    Busca entrada no roster para o atleta no jogo.
    Retorna None se atleta não está no roster.
    """
    query = (
        select(MatchRosterModel)
        .where(
            MatchRosterModel.match_id == match_id,
            MatchRosterModel.team_id == team_id,
            MatchRosterModel.athlete_id == athlete_id
        )
    )
    return db.execute(query).scalar_one_or_none()


# =============================================================================
# ROTAS CANÔNICAS - MATCH ATTENDANCE
# =============================================================================

@scoped_router.get(
    "/matches/{match_id}/attendance",
    status_code=status.HTTP_200_OK,
    summary="Listar presenças do jogo",
    response_model=List[MatchAttendance],
)
async def scoped_list_match_attendance(
    team_id: UUID,
    match_id: UUID,
    db: Session = Depends(get_db),
    ctx: ExecutionContext = Depends(permission_dep(require_team=True)),
) -> List[MatchAttendance]:
    """
    Lista todos os registros de presença de um jogo.
    Retorna lista vazia se não houver registros.
    """
    match = _get_match_scoped(db, ctx, team_id, match_id)
    
    query = (
        select(MatchAttendanceModel)
        .where(
            MatchAttendanceModel.match_id == match_id,
            MatchAttendanceModel.deleted_at.is_(None)
        )
    )
    results = db.execute(query).scalars().all()
    return [MatchAttendance.model_validate(r) for r in results]


@scoped_router.post(
    "/matches/{match_id}/attendance",
    status_code=status.HTTP_201_CREATED,
    summary="Registrar presença no jogo",
    response_model=MatchAttendance,
)
async def scoped_add_match_attendance(
    team_id: UUID,
    match_id: UUID,
    payload: MatchAttendanceCreate,
    db: Session = Depends(get_db),
    ctx: ExecutionContext = Depends(permission_dep(require_team=True)),
) -> MatchAttendance:
    """
    Registra presença de um atleta em um jogo.
    
    Validações:
    - Atleta deve estar no roster do jogo (RD4/RD7)
    - Não permite duplicata (1 presença por atleta por jogo)
    - team_registration ativo na temporada do jogo
    """
    match = _get_match_scoped(db, ctx, team_id, match_id)
    
    # Buscar entrada no roster
    roster_entry = _get_roster_entry(db, match_id, team_id, payload.athlete_id)
    if not roster_entry:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            detail="athlete_not_in_roster"
        )
    
    # Validar team_registration na temporada
    if match.season_id:
        season = db.get(Season, str(match.season_id))
        if season:
            require_team_registration_in_season(
                team_id=team_id,
                athlete_id=payload.athlete_id,
                season_start=season.start_date,
                season_end=season.end_date,
                db=db,
                ctx=ctx,
            )
    
    # Verificar duplicata
    existing = db.execute(
        select(MatchAttendanceModel)
        .where(
            MatchAttendanceModel.match_id == match_id,
            MatchAttendanceModel.athlete_id == payload.athlete_id,
            MatchAttendanceModel.deleted_at.is_(None)
        )
    ).scalar_one_or_none()
    
    if existing:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            detail="attendance_already_exists"
        )
    
    # Criar registro
    attendance = MatchAttendanceModel(
        match_id=match_id,
        match_roster_id=roster_entry.id,
        athlete_id=payload.athlete_id,
        played=payload.played,
        minutes_played=payload.minutes_played,
        started=payload.started,
        comment=payload.comment,
        created_by_user_id=ctx.user_id,
    )
    db.add(attendance)
    db.commit()
    invalidate_report_cache()
    db.refresh(attendance)
    return MatchAttendance.model_validate(attendance)


@scoped_router.patch(
    "/matches/{match_id}/attendance/{attendance_id}",
    status_code=status.HTTP_200_OK,
    summary="Atualizar registro de presença no jogo",
    response_model=MatchAttendance,
)
async def scoped_update_match_attendance(
    team_id: UUID,
    match_id: UUID,
    attendance_id: UUID,
    payload: MatchAttendanceUpdate,
    db: Session = Depends(get_db),
    ctx: ExecutionContext = Depends(permission_dep(require_team=True)),
) -> MatchAttendance:
    """
    Atualiza registro de presença existente.
    
    Validações:
    - minutes_played <= 80 (duração máxima com prorrogação)
    - Se played=false, minutes_played deve ser 0 ou null
    """
    _get_match_scoped(db, ctx, team_id, match_id)
    
    # Buscar attendance
    attendance = db.execute(
        select(MatchAttendanceModel)
        .where(
            MatchAttendanceModel.id == attendance_id,
            MatchAttendanceModel.match_id == match_id,
            MatchAttendanceModel.deleted_at.is_(None)
        )
    ).scalar_one_or_none()
    
    if not attendance:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="attendance_not_found")
    
    # Atualizar campos
    update_data = payload.model_dump(exclude_unset=True)
    
    # Validar consistência played/minutes_played
    new_played = update_data.get('played', attendance.played)
    new_minutes = update_data.get('minutes_played', attendance.minutes_played)
    
    if not new_played and new_minutes and new_minutes > 0:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="minutes_played deve ser 0 ou null se played=false"
        )
    
    for key, value in update_data.items():
        setattr(attendance, key, value)
    
    attendance.updated_at = datetime.utcnow()
    db.commit()
    invalidate_report_cache()
    db.refresh(attendance)
    return MatchAttendance.model_validate(attendance)


@scoped_router.delete(
    "/matches/{match_id}/attendance/{attendance_id}",
    status_code=status.HTTP_200_OK,
    summary="Remover registro de presença (soft delete)",
    response_model=dict,
)
async def scoped_delete_match_attendance(
    team_id: UUID,
    match_id: UUID,
    attendance_id: UUID,
    db: Session = Depends(get_db),
    ctx: ExecutionContext = Depends(permission_dep(require_team=True)),
) -> dict:
    """
    Remove registro de presença via soft delete.
    
    Regras:
    - R29/R33: Sem DELETE físico; histórico com rastro
    """
    _get_match_scoped(db, ctx, team_id, match_id)
    
    # Buscar attendance
    attendance = db.execute(
        select(MatchAttendanceModel)
        .where(
            MatchAttendanceModel.id == attendance_id,
            MatchAttendanceModel.match_id == match_id,
            MatchAttendanceModel.deleted_at.is_(None)
        )
    ).scalar_one_or_none()
    
    if not attendance:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="attendance_not_found")
    
    # Soft delete
    attendance.deleted_at = datetime.utcnow()
    attendance.deleted_reason = "Removed by user"
    db.commit()
    invalidate_report_cache()
    
    return {"detail": "attendance_deleted"}


# =============================================================================
# CARGA DE JOGOS DO ATLETA
# =============================================================================

@scoped_router.get(
    "/athletes/{athlete_id}/match-load",
    status_code=status.HTTP_200_OK,
    summary="Obter carga de jogos do atleta",
    response_model=AthleteMatchLoadSummary,
)
async def scoped_get_athlete_match_load(
    team_id: UUID,
    athlete_id: UUID,
    season_id: Optional[UUID] = Query(default=None, description="Filtrar por temporada"),
    db: Session = Depends(get_db),
    ctx: ExecutionContext = Depends(permission_dep(require_team=True)),
) -> AthleteMatchLoadSummary:
    """
    Retorna resumo de carga de jogos do atleta.
    
    Métricas:
    - total_matches: jogos convocado (no roster)
    - total_played: jogos que efetivamente jogou
    - total_minutes: minutos totais jogados
    - total_started: jogos como titular
    - participation_rate: % de jogos que jogou / convocado
    - avg_minutes_per_match: média de minutos por jogo jogado
    """
    # Verificar se equipe pertence à organização
    team = db.execute(
        select(Team)
        .where(Team.id == team_id, Team.deleted_at.is_(None))
    ).scalar_one_or_none()
    
    if not team:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="team_not_found")
    
    if not ctx.is_superadmin and team.organization_id != ctx.organization_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="team_out_of_scope")
    
    # Query de attendance do atleta
    query = (
        select(MatchAttendanceModel)
        .join(Match, Match.id == MatchAttendanceModel.match_id)
        .join(Season, Season.id == Match.season_id)
        .where(
            MatchAttendanceModel.athlete_id == athlete_id,
            MatchAttendanceModel.deleted_at.is_(None),
            Season.team_id == team_id,
            Match.deleted_at.is_(None)
        )
    )
    
    # Filtro por temporada
    if season_id:
        query = query.where(Match.season_id == season_id)
    
    results = db.execute(query).scalars().all()
    
    # Calcular métricas
    total_matches = len(results)
    total_played = sum(1 for r in results if r.played)
    total_minutes = sum(r.minutes_played or 0 for r in results if r.played)
    total_started = sum(1 for r in results if r.started)
    
    participation_rate = (total_played / total_matches * 100) if total_matches > 0 else 0.0
    avg_minutes = (total_minutes / total_played) if total_played > 0 else 0.0
    
    return AthleteMatchLoadSummary(
        athlete_id=athlete_id,
        total_matches=total_matches,
        total_played=total_played,
        total_minutes=total_minutes,
        total_started=total_started,
        participation_rate=round(participation_rate, 2),
        avg_minutes_per_match=round(avg_minutes, 2)
    )
