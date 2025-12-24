"""
API v1 router aggregator.

Este módulo centraliza todos os routers da API v1, definindo prefixos
e organizando os endpoints por domínio.

FASE 4 — FastAPI mínimo
"""

from fastapi import APIRouter

# Health
from app.api.v1.routers import health

# Domain routers
from app.api.v1.routers import (
    seasons,
    teams,
    athletes,
    athlete_states,
    attendance,
    audit_logs,
    competitions,
    competition_seasons,
    match_events,
    match_roster,
    match_teams,
    organizations,
    permissions,
    roles,
    team_registrations,
    training_sessions,
    users,
    wellness_post,
    wellness_pre,
)

# Memberships tem 2 routers - importar ambos
from app.api.v1.routers.memberships import router as memberships_router
from app.api.v1.routers.memberships import org_memberships_router

api_router = APIRouter()

# =============================================================================
# HEALTH
# =============================================================================
# health.router já tem /health nas rotas internas
api_router.include_router(health.router, tags=["health"])

# =============================================================================
# RECURSOS PRINCIPAIS
# =============================================================================

# Seasons (prefix removido do router em PC-01)
api_router.include_router(seasons.router, prefix="/seasons", tags=["seasons"])

# Teams (prefix removido do router em PC-02)
api_router.include_router(teams.router, prefix="/teams", tags=["teams"])

# Athletes (já tem prefix="/athletes" interno)
api_router.include_router(athletes.router, tags=["athletes"])

# Memberships - DOIS routers (verificado em PC-03)
# memberships_router já tem prefix="/memberships" interno
api_router.include_router(memberships_router, tags=["memberships"])
# org_memberships_router já tem prefix="/organizations" e rotas /{id}/memberships
api_router.include_router(org_memberships_router, tags=["memberships"])

# Competitions
api_router.include_router(competitions.router, prefix="/competitions", tags=["competitions"])

# Training Sessions
api_router.include_router(training_sessions.router, prefix="/training-sessions", tags=["training-sessions"])

# Audit Logs
api_router.include_router(audit_logs.router, prefix="/audit-logs", tags=["audit-logs"])

# =============================================================================
# SUBRECURSOS
# =============================================================================

# Subrecursos de Athletes (já tem prefix="/athletes" interno)
api_router.include_router(athlete_states.router, tags=["athlete-states"])

# Team Registrations (rotas internas já definem paths completos)
api_router.include_router(team_registrations.router, prefix="/team-registrations", tags=["team-registrations"])

# Subrecursos de Competitions
api_router.include_router(competition_seasons.router, prefix="/competition-seasons", tags=["competition-seasons"])

# Matches e subrecursos (rotas internas já definem paths completos)
api_router.include_router(match_teams.router, prefix="/matches", tags=["match-teams"])
api_router.include_router(match_roster.router, prefix="/matches", tags=["match-roster"])
api_router.include_router(match_events.router, prefix="/matches", tags=["match-events"])

# Subrecursos de Training
api_router.include_router(attendance.router, prefix="/attendance", tags=["attendance"])

# Wellness
api_router.include_router(wellness_pre.router, prefix="/wellness-pre", tags=["wellness"])
api_router.include_router(wellness_post.router, prefix="/wellness-post", tags=["wellness"])

# =============================================================================
# RBAC
# =============================================================================

api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(organizations.router, prefix="/organizations", tags=["organizations"])
api_router.include_router(roles.router, prefix="/roles", tags=["roles"])
api_router.include_router(permissions.router, prefix="/permissions", tags=["permissions"])
