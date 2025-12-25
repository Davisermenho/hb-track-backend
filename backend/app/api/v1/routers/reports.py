"""
Routers para relatórios

Referências RAG:
- R26: Permissões por papel (coordenador, treinador)
- R42: Modo somente leitura sem vínculo
"""
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
from typing import Optional, Literal
from datetime import date
from uuid import UUID

from app.core.database import get_db
from app.core.context import ExecutionContext
from app.api.v1.deps.auth import require_role

# Schemas
from app.schemas.reports.training import (
    TrainingPerformanceReport,
    TrainingPerformanceFilters,
    TrainingPerformanceTrend
)
from app.schemas.reports.athlete import (
    AthleteIndividualReport,
    AthleteIndividualFilters
)
from app.schemas.reports.wellness import (
    WellnessSummaryReport,
    WellnessSummaryFilters
)
from app.schemas.reports.medical import (
    MedicalCasesReport,
    MedicalCasesFilters
)

# Services
from app.services.reports.training_report_service import TrainingReportService
from app.services.reports.athlete_report_service import AthleteReportService
from app.services.reports.wellness_report_service import WellnessReportService
from app.services.reports.medical_report_service import MedicalReportService


router = APIRouter(tags=["Reports"])


# ============================================================================
# R1: RELATÓRIOS DE PERFORMANCE EM TREINOS
# ============================================================================

@router.get(
    "/training-performance",
    response_model=list[TrainingPerformanceReport],
    summary="Relatório de Performance em Treinos",
    description="""
    Retorna métricas agregadas de performance de treinos.

    **Referências RAG:**
    - R18: Treinos como eventos operacionais
    - R22: Métricas de carga, PSE, assiduidade
    - RP5: Ausência gera carga = 0
    - RP6: Participação gera métricas obrigatórias

    **Permissões:**
    - Coordenador: acesso total
    - Treinador: acesso às suas equipes (R26)
    """
)
async def get_training_performance_report(
    season_id: Optional[UUID] = Query(None, description="Filtrar por temporada"),
    team_id: Optional[UUID] = Query(None, description="Filtrar por equipe"),
    start_date: Optional[date] = Query(None, description="Data inicial"),
    end_date: Optional[date] = Query(None, description="Data final"),
    min_attendance_rate: Optional[float] = Query(None, ge=0, le=100, description="Taxa mínima de presença (%)"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    ctx: ExecutionContext = Depends(require_role(["coordenador", "treinador"]))
):
    """
    Lista relatórios de performance de treinos
    """
    filters = TrainingPerformanceFilters(
        organization_id=ctx.organization_id,
        season_id=season_id,
        team_id=team_id,
        start_date=start_date,
        end_date=end_date,
        min_attendance_rate=min_attendance_rate,
        skip=skip,
        limit=limit
    )

    return TrainingReportService.get_training_performance(db, filters)


@router.get(
    "/training-trends",
    response_model=list[TrainingPerformanceTrend],
    summary="Tendências de Performance em Treinos",
    description="""
    Retorna tendências agregadas por período (semana ou mês).

    **Referências RAG:**
    - R21: Estatísticas agregadas derivadas
    - R22: Métricas de treino
    """
)
async def get_training_trends(
    season_id: Optional[UUID] = Query(None),
    team_id: Optional[UUID] = Query(None),
    period: str = Query("week", pattern="^(week|month)$"),
    db: Session = Depends(get_db),
    ctx: ExecutionContext = Depends(require_role(["coordenador", "treinador"]))
):
    """
    Calcula tendências de performance ao longo do tempo
    """
    return TrainingReportService.get_training_trends(
        db=db,
        organization_id=ctx.organization_id,
        season_id=season_id,
        team_id=team_id,
        period=period
    )


@router.post(
    "/refresh-training-performance",
    status_code=status.HTTP_200_OK,
    summary="Atualizar Materialized View de Treinos",
    description="""
    Atualiza a materialized view de performance de treinos.

    **Referências RAG:**
    - R21: Estatísticas agregadas recalculáveis

    **Permissões:**
    - Apenas Coordenador
    """
)
async def refresh_training_performance(
    db: Session = Depends(get_db),
    ctx: ExecutionContext = Depends(require_role(["coordenador"]))
):
    """
    Força atualização da materialized view
    """
    return TrainingReportService.refresh_materialized_view(db)


# ============================================================================
# R2: RELATÓRIOS INDIVIDUAIS DE ATLETA
# ============================================================================

@router.get(
    "/athletes/{athlete_id}",
    response_model=AthleteIndividualReport,
    summary="Relatório Individual de Atleta",
    description="""
    Retorna relatório completo de uma atleta (treinos, wellness, carga).

    **Referências RAG:**
    - R12: Atleta permanente no histórico
    - R13/R14: Estados e impactos
    - RP4: Escopo de participação
    - RP5: Ausência = carga 0
    - RP6: Participação = métricas obrigatórias

    **Permissões:**
    - Coordenador: acesso total
    - Treinador: acesso às suas atletas (R26)
    """
)
async def get_athlete_individual_report(
    athlete_id: UUID,
    db: Session = Depends(get_db),
    ctx: ExecutionContext = Depends(require_role(["coordenador", "treinador"]))
):
    """
    Retorna relatório individual de uma atleta
    """
    return AthleteReportService.get_athlete_report(db, athlete_id)


@router.get(
    "/athletes",
    response_model=list[AthleteIndividualReport],
    summary="Lista Relatórios de Atletas",
    description="""
    Lista relatórios individuais de atletas com filtros.

    **Referências RAG:**
    - R12: Atleta permanente
    - R13/R14: Estados e impactos
    - RP4: Escopo de participação

    **Permissões:**
    - Coordenador: acesso total
    - Treinador: acesso às suas atletas (R26)
    """
)
async def list_athlete_reports(
    season_id: Optional[UUID] = Query(None, description="Filtrar por temporada"),
    team_id: Optional[UUID] = Query(None, description="Filtrar por equipe"),
    state: Optional[str] = Query(None, pattern="^(ativa|lesionada|dispensada)$", description="Estado da atleta"),
    min_attendance_rate: Optional[float] = Query(None, ge=0, le=100, description="Taxa mínima de assiduidade (%)"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    ctx: ExecutionContext = Depends(require_role(["coordenador", "treinador"]))
):
    """
    Lista relatórios individuais de atletas
    """
    filters = AthleteIndividualFilters(
        organization_id=ctx.organization_id,
        season_id=season_id,
        team_id=team_id,
        state=state,
        min_attendance_rate=min_attendance_rate,
        skip=skip,
        limit=limit
    )

    return AthleteReportService.list_athlete_reports(db, filters)


# ============================================================================
# R3: RELATÓRIOS DE PRONTIDÃO E BEM-ESTAR
# ============================================================================

@router.get(
    "/wellness-summary",
    response_model=WellnessSummaryReport,
    summary="Relatório de Prontidão e Bem-Estar",
    description="""
    Retorna resumo de bem-estar (wellness pré e pós-treino).

    **Referências RAG:**
    - RP6: Wellness obrigatório
    - RP7: Escalas padronizadas
    - RP8: Alertas de sobrecarga e fadiga

    **Permissões:**
    - Coordenador: acesso total
    - Treinador: acesso às suas equipes (R26)
    """
)
async def get_wellness_summary_report(
    season_id: Optional[UUID] = Query(None, description="Filtrar por temporada"),
    team_id: Optional[UUID] = Query(None, description="Filtrar por equipe"),
    start_date: Optional[date] = Query(None, description="Data inicial"),
    end_date: Optional[date] = Query(None, description="Data final"),
    db: Session = Depends(get_db),
    ctx: ExecutionContext = Depends(require_role(["coordenador", "treinador"]))
):
    """
    Retorna resumo de bem-estar
    """
    filters = WellnessSummaryFilters(
        organization_id=ctx.organization_id,
        season_id=season_id,
        team_id=team_id,
        start_date=start_date,
        end_date=end_date
    )

    return WellnessReportService.get_wellness_summary(db, filters)


@router.get(
    "/wellness-trends",
    response_model=list[dict],
    summary="Tendências de Bem-Estar",
    description="""
    Retorna tendências de wellness ao longo do tempo.

    **Referências RAG:**
    - RP8: Monitoramento de sobrecarga

    **Permissões:**
    - Coordenador: acesso total
    - Treinador: acesso às suas equipes (R26)
    """
)
async def get_wellness_trends(
    season_id: Optional[UUID] = Query(None),
    team_id: Optional[UUID] = Query(None),
    period: str = Query("week", pattern="^(week|month)$"),
    db: Session = Depends(get_db),
    ctx: ExecutionContext = Depends(require_role(["coordenador", "treinador"]))
):
    """
    Calcula tendências de wellness
    """
    return WellnessReportService.get_wellness_trends(
        db=db,
        organization_id=ctx.organization_id,
        season_id=season_id,
        team_id=team_id,
        period=period
    )


# ============================================================================
# R4: RELATÓRIOS DE GERENCIAMENTO DE LESÕES
# ============================================================================

@router.get(
    "/medical-summary",
    response_model=MedicalCasesReport,
    summary="Relatório de Gerenciamento de Lesões",
    description="""
    Retorna resumo de casos médicos e lesões.

    **Referências RAG:**
    - R13: Estados de atleta (lesionada)
    - R14: Impacto de estados em participação
    - RP7: Rastreamento de casos médicos

    **Permissões:**
    - Coordenador: acesso total
    - Treinador: acesso às suas equipes (R26)
    """
)
async def get_medical_summary_report(
    season_id: Optional[UUID] = Query(None, description="Filtrar por temporada"),
    team_id: Optional[UUID] = Query(None, description="Filtrar por equipe"),
    start_date: Optional[date] = Query(None, description="Data inicial"),
    end_date: Optional[date] = Query(None, description="Data final"),
    status: Optional[str] = Query(None, pattern="^(ativo|resolvido)$", description="Status do caso"),
    db: Session = Depends(get_db),
    ctx: ExecutionContext = Depends(require_role(["coordenador", "treinador"]))
):
    """
    Retorna resumo de casos médicos
    """
    filters = MedicalCasesFilters(
        organization_id=ctx.organization_id,
        season_id=season_id,
        team_id=team_id,
        start_date=start_date,
        end_date=end_date,
        status=status
    )

    return MedicalReportService.get_medical_summary(db, filters)


@router.get(
    "/athletes/{athlete_id}/medical-history",
    response_model=list[dict],
    summary="Histórico Médico de Atleta",
    description="""
    Retorna histórico completo de casos médicos de uma atleta.

    **Referências RAG:**
    - R13: Estados de atleta
    - RP7: Rastreamento médico

    **Permissões:**
    - Coordenador: acesso total
    - Treinador: acesso às suas atletas (R26)
    """
)
async def get_athlete_medical_history(
    athlete_id: UUID,
    limit: int = Query(10, ge=1, le=100, description="Limite de registros"),
    db: Session = Depends(get_db),
    ctx: ExecutionContext = Depends(require_role(["coordenador", "treinador"]))
):
    """
    Retorna histórico médico de uma atleta
    """
    return MedicalReportService.get_athlete_medical_history(db, athlete_id, limit)


# ============================================================================
# REFRESH ENDPOINTS - Atualização de Materialized Views
# ============================================================================

@router.post(
    "/refresh/{view_name}",
    summary="Refresh Materialized View Específica",
    description="""
    Atualiza uma materialized view específica.

    **Views disponíveis:**
    - training_performance (R1)
    - athlete_training_summary (R2)
    - wellness_summary (R3)
    - medical_cases_summary (R4)

    **Referências RAG:**
    - RF29: Performance de queries
    - RD85: Índices e otimizações
    - R21: Atualização de relatórios

    **Permissões:**
    - Coordenador: acesso total
    """,
    tags=["Reports - Maintenance"]
)
async def refresh_specific_view(
    view_name: Literal["training_performance", "athlete_training_summary", "wellness_summary", "medical_cases_summary"],
    concurrent: bool = Query(True, description="Usar CONCURRENTLY (recomendado)"),
    db: Session = Depends(get_db),
    ctx: ExecutionContext = Depends(require_role(["coordenador"]))
):
    """
    Refresh de uma materialized view específica (RF29, RD85)
    """
    from app.services.reports.refresh_service import RefreshService
    return RefreshService.refresh_view(db, view_name, concurrent)


@router.post(
    "/refresh-all",
    summary="Refresh de Todas as Materialized Views",
    description="""
    Atualiza todas as 4 materialized views do sistema de relatórios.

    **Operação:**
    - Refresha todas as views com CONCURRENTLY (não bloqueia leituras)
    - Retorna estatísticas de cada view após refresh

    **Referências RAG:**
    - RF29: Performance de queries
    - RD85: Índices e otimizações
    - R21: Atualização de relatórios

    **Permissões:**
    - Coordenador: acesso total
    """,
    tags=["Reports - Maintenance"]
)
async def refresh_all_views(
    concurrent: bool = Query(True, description="Usar CONCURRENTLY"),
    db: Session = Depends(get_db),
    ctx: ExecutionContext = Depends(require_role(["coordenador"]))
):
    """
    Refresh de todas as materialized views (RF29, RD85)
    """
    from app.services.reports.refresh_service import RefreshService
    return RefreshService.refresh_all(db, concurrent)


@router.get(
    "/stats",
    summary="Estatísticas das Materialized Views",
    description="""
    Retorna estatísticas sobre todas as materialized views.

    **Informações retornadas:**
    - Número de registros em cada view
    - Schema e metadados
    - Último vacuum/refresh

    **Referências RAG:**
    - RF29: Monitoramento de performance
    - RD85: Otimizações

    **Permissões:**
    - Coordenador: acesso total
    """,
    tags=["Reports - Maintenance"]
)
async def get_views_stats(
    db: Session = Depends(get_db),
    ctx: ExecutionContext = Depends(require_role(["coordenador"]))
):
    """
    Estatísticas das materialized views (RF29)
    """
    from app.services.reports.refresh_service import RefreshService
    return RefreshService.get_view_stats(db)