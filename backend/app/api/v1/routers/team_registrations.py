"""
Router para Team Registrations (Inscrições de Atletas em Equipes) — FASE 5.

Regras de negócio aplicáveis:
- RDB10: Períodos não sobrepostos por pessoa+equipe+temporada
- R38: Atleta deve estar vinculada a equipe para atuação
- R16: Categoria compatível com idade
- R25/R26: Permissões por papel

Erros mapeados:
- 404 not_found: Atleta ou inscrição não encontrada
- 409 period_overlap (RDB10): Período sobreposto
- 422 validation_error: Payload inválido
"""

import logging
from datetime import date
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.db import get_async_db
from app.core.context import ExecutionContext, get_current_context, require_role
from app.core.exceptions import NotFoundError
from app.services.team_registration_service import TeamRegistrationService
from app.models.team_registration import TeamRegistration as TeamRegistrationModel
from app.models.athlete import Athlete
from app.schemas.team_registrations import (
    TeamRegistration,
    TeamRegistrationCreate,
    TeamRegistrationPaginatedResponse,
    TeamRegistrationUpdate,
)
from app.schemas.error import ErrorResponse

logger = logging.getLogger(__name__)

router = APIRouter(tags=["team-registrations"])


# =============================================================================
# ENDPOINTS ANINHADOS EM /athletes/{athlete_id}
# =============================================================================


@router.get(
    "/athletes/{athlete_id}/team_registrations",
    status_code=status.HTTP_200_OK,
    summary="Listar inscrições por atleta",
    operation_id="listTeamRegistrationsByAthlete",
    response_model=list[TeamRegistration],
    responses={
        200: {"description": "Lista de inscrições do atleta"},
        401: {"description": "Token inválido ou ausente", "model": ErrorResponse},
        404: {"description": "Atleta não encontrado", "model": ErrorResponse},
    },
)
async def list_team_registrations_by_athlete(
    athlete_id: UUID,
    db: AsyncSession = Depends(get_async_db),
    context: ExecutionContext = Depends(get_current_context),
    season_id: Optional[UUID] = Query(None, description="Filtrar por temporada"),
    active_only: bool = Query(False, description="Filtrar apenas inscrições ativas"),
) -> list[TeamRegistration]:
    """
    Lista inscrições de um atleta em equipes.
    Ref: RDB10, R38
    """
    # Verificar se atleta existe
    stmt = select(Athlete).where(Athlete.id == athlete_id)
    result = await db.execute(stmt)
    athlete = result.scalar_one_or_none()
    
    if not athlete:
        raise NotFoundError(f"Athlete {athlete_id} not found")
    
    service = TeamRegistrationService(db)
    registrations = await service.list_by_athlete(
        athlete_id, 
        season_id=season_id, 
        active_only=active_only
    )
    
    return [TeamRegistration.model_validate(reg) for reg in registrations]


@router.post(
    "/athletes/{athlete_id}/team_registrations",
    status_code=status.HTTP_201_CREATED,
    summary="Criar inscrição para atleta",
    operation_id="createTeamRegistrationForAthlete",
    response_model=TeamRegistration,
    responses={
        201: {"description": "Inscrição criada com sucesso"},
        401: {"description": "Token inválido ou ausente", "model": ErrorResponse},
        403: {"description": "Permissão insuficiente", "model": ErrorResponse},
        404: {"description": "Atleta não encontrado", "model": ErrorResponse},
        409: {"description": "Período sobreposto (RDB10)", "model": ErrorResponse},
    },
)
async def create_team_registration_for_athlete(
    athlete_id: UUID,
    payload: TeamRegistrationCreate,
    db: AsyncSession = Depends(get_async_db),
    context: ExecutionContext = Depends(require_role(["treinador", "coordenador", "dirigente"])),
) -> TeamRegistration:
    """
    Cria nova inscrição (atleta↔equipe na temporada).
    Ref: R38, RDB10, R16
    """
    # Verificar se atleta existe
    stmt = select(Athlete).where(Athlete.id == athlete_id)
    result = await db.execute(stmt)
    athlete = result.scalar_one_or_none()
    
    if not athlete:
        raise NotFoundError(f"Athlete {athlete_id} not found")
    
    service = TeamRegistrationService(db)
    
    try:
        registration = await service.create(
            athlete_id=athlete_id,
            season_id=payload.season_id,
            category_id=payload.category_id,
            team_id=payload.team_id,
            organization_id=payload.organization_id,
            created_by_membership_id=payload.created_by_membership_id,
            role=payload.role,
            start_at=payload.start_at or date.today(),
            end_at=payload.end_at,
        )
        await db.commit()
        await db.refresh(registration)
        
        logger.info(f"Created team registration {registration.id} for athlete {athlete_id}")
        return TeamRegistration.model_validate(registration)
        
    except ValueError as e:
        await db.rollback()
        if str(e) == "period_overlap":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Period overlap: athlete already has an active registration for this team/season"
            )
        if str(e) == "invalid_date_range":
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Invalid date range: end_at must be >= start_at"
            )
        raise


# =============================================================================
# ENDPOINTS INDEPENDENTES /team_registrations
# =============================================================================


@router.get(
    "/team_registrations/{team_registration_id}",
    status_code=status.HTTP_200_OK,
    summary="Obter inscrição por ID",
    operation_id="getTeamRegistrationById",
    response_model=TeamRegistration,
    responses={
        200: {"description": "Detalhes da inscrição"},
        401: {"description": "Token inválido ou ausente", "model": ErrorResponse},
        404: {"description": "Inscrição não encontrada", "model": ErrorResponse},
    },
)
async def get_team_registration_by_id(
    team_registration_id: UUID,
    db: AsyncSession = Depends(get_async_db),
    context: ExecutionContext = Depends(get_current_context),
) -> TeamRegistration:
    """
    Retorna detalhes de uma inscrição específica.
    Ref: R25/R26
    """
    service = TeamRegistrationService(db)
    registration = await service.get_by_id(team_registration_id)
    
    if not registration:
        raise NotFoundError(f"Team registration {team_registration_id} not found")
    
    return TeamRegistration.model_validate(registration)


@router.patch(
    "/team_registrations/{team_registration_id}",
    status_code=status.HTTP_200_OK,
    summary="Atualizar inscrição",
    operation_id="updateTeamRegistration",
    response_model=TeamRegistration,
    responses={
        200: {"description": "Inscrição atualizada com sucesso"},
        401: {"description": "Token inválido ou ausente", "model": ErrorResponse},
        403: {"description": "Permissão insuficiente", "model": ErrorResponse},
        404: {"description": "Inscrição não encontrada", "model": ErrorResponse},
        409: {"description": "Conflito: período sobreposto ou não pode reabrir", "model": ErrorResponse},
    },
)
async def update_team_registration(
    team_registration_id: UUID,
    payload: TeamRegistrationUpdate,
    db: AsyncSession = Depends(get_async_db),
    context: ExecutionContext = Depends(require_role(["treinador", "coordenador", "dirigente"])),
) -> TeamRegistration:
    """
    Atualiza campos permitidos: end_at, role.
    Ref: RDB10 (não reabrir período encerrado)
    """
    service = TeamRegistrationService(db)
    
    try:
        registration = await service.update(
            team_registration_id,
            end_at=payload.end_at,
            role=payload.role,
        )
        
        if not registration:
            raise NotFoundError(f"Team registration {team_registration_id} not found")
        
        await db.commit()
        await db.refresh(registration)
        
        logger.info(f"Updated team registration {team_registration_id}")
        return TeamRegistration.model_validate(registration)
        
    except ValueError as e:
        await db.rollback()
        if str(e) == "cannot_reopen_ended":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot reopen an ended registration (RDB10)"
            )
        if str(e) == "invalid_date_range":
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Invalid date range: end_at must be >= start_at"
            )
        raise


@router.post(
    "/team_registrations/{team_registration_id}/end",
    status_code=status.HTTP_200_OK,
    summary="Encerrar inscrição",
    operation_id="endTeamRegistration",
    response_model=TeamRegistration,
    responses={
        200: {"description": "Inscrição encerrada com sucesso"},
        401: {"description": "Token inválido ou ausente", "model": ErrorResponse},
        403: {"description": "Permissão insuficiente", "model": ErrorResponse},
        404: {"description": "Inscrição não encontrada", "model": ErrorResponse},
    },
)
async def end_team_registration(
    team_registration_id: UUID,
    end_date: Optional[date] = Query(None, description="Data de encerramento (default: hoje)"),
    db: AsyncSession = Depends(get_async_db),
    context: ExecutionContext = Depends(require_role(["treinador", "coordenador", "dirigente"])),
) -> TeamRegistration:
    """
    Encerra uma inscrição (define end_at).
    Ref: RDB10
    """
    service = TeamRegistrationService(db)
    registration = await service.end_registration(team_registration_id, end_date)
    
    if not registration:
        raise NotFoundError(f"Team registration {team_registration_id} not found")
    
    await db.commit()
    await db.refresh(registration)
    
    logger.info(f"Ended team registration {team_registration_id}")
    return TeamRegistration.model_validate(registration)


@router.get(
    "/team_registrations",
    status_code=status.HTTP_200_OK,
    summary="Listar inscrições (admin/coordenador)",
    operation_id="listTeamRegistrations",
    response_model=TeamRegistrationPaginatedResponse,
    responses={
        200: {"description": "Lista paginada de inscrições"},
        401: {"description": "Token inválido ou ausente", "model": ErrorResponse},
        403: {"description": "Permissão insuficiente", "model": ErrorResponse},
    },
)
async def list_team_registrations(
    db: AsyncSession = Depends(get_async_db),
    context: ExecutionContext = Depends(require_role(["coordenador", "dirigente"])),
    page: int = Query(1, ge=1, description="Número da página"),
    limit: int = Query(50, ge=1, le=100, description="Itens por página"),
    athlete_id: Optional[UUID] = Query(None, description="Filtrar por atleta"),
    season_id: Optional[UUID] = Query(None, description="Filtrar por temporada"),
    team_id: Optional[UUID] = Query(None, description="Filtrar por equipe"),
    category_id: Optional[int] = Query(None, description="Filtrar por categoria"),
    active_only: bool = Query(False, description="Filtrar apenas inscrições ativas"),
) -> TeamRegistrationPaginatedResponse:
    """
    Lista paginada de inscrições com filtros (acesso administrativo).
    Ref: R25/R26
    """
    from sqlalchemy import select, or_
    
    # Build base query
    stmt = select(TeamRegistrationModel)
    count_stmt = select(func.count(TeamRegistrationModel.id))
    
    # Apply filters
    if athlete_id:
        stmt = stmt.where(TeamRegistrationModel.athlete_id == athlete_id)
        count_stmt = count_stmt.where(TeamRegistrationModel.athlete_id == athlete_id)
    if season_id:
        stmt = stmt.where(TeamRegistrationModel.season_id == season_id)
        count_stmt = count_stmt.where(TeamRegistrationModel.season_id == season_id)
    if team_id:
        stmt = stmt.where(TeamRegistrationModel.team_id == team_id)
        count_stmt = count_stmt.where(TeamRegistrationModel.team_id == team_id)
    if category_id:
        stmt = stmt.where(TeamRegistrationModel.category_id == category_id)
        count_stmt = count_stmt.where(TeamRegistrationModel.category_id == category_id)
    if active_only:
        today = date.today()
        condition = or_(
            TeamRegistrationModel.end_at.is_(None),
            TeamRegistrationModel.end_at >= today,
        )
        stmt = stmt.where(condition)
        count_stmt = count_stmt.where(condition)
    
    # Get total count
    count_result = await db.execute(count_stmt)
    total = count_result.scalar() or 0
    
    # Apply pagination
    offset = (page - 1) * limit
    stmt = stmt.offset(offset).limit(limit).order_by(TeamRegistrationModel.created_at.desc())
    
    result = await db.execute(stmt)
    registrations = result.scalars().all()
    
    return TeamRegistrationPaginatedResponse(
        items=[TeamRegistration.model_validate(reg) for reg in registrations],
        page=page,
        limit=limit,
        total=total,
    )
