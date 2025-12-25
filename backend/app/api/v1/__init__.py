"""
Router principal da API v1

FASE 5 - Todos os recursos implementados conforme RAG V1.1
FASE 6 - Autenticação JWT adicionada
"""
from fastapi import APIRouter
from app.api.v1.routers import (
    auth,
    health,
    persons,
    categories,
    roles,
    organizations,
    seasons,
    users,
    memberships,
    teams,
    athletes,
    athlete_states,
    team_registrations,
    training_sessions,
    matches,
    match_events,
    reports,
)

api_router = APIRouter()

# === Authentication (FASE 6) ===
api_router.include_router(auth.router)

# === Health Check ===
api_router.include_router(health.router)

# === Core Resources (R1-R4) ===
api_router.include_router(persons.router, prefix="/persons", tags=["Persons"])
api_router.include_router(categories.router, prefix="/categories", tags=["Categories"])
api_router.include_router(roles.router, prefix="/roles", tags=["Roles"])

# === Organization & Access (R34, R2-R3, R6-R7) ===
api_router.include_router(organizations.router, prefix="/organizations", tags=["Organizations"])
api_router.include_router(users.router, prefix="/users", tags=["Users"])
api_router.include_router(memberships.router)  # Já tem prefix em memberships.py

# === Seasons & Teams (R8, RF5, RF6) ===
api_router.include_router(seasons.router, prefix="/seasons", tags=["Seasons"])
api_router.include_router(teams.router, prefix="/teams", tags=["Teams"])

# === Athletes (R12-R14, R38) ===
api_router.include_router(athletes.router, tags=["Athletes"])  # Já tem prefix /athletes
api_router.include_router(athlete_states.router, prefix="/athlete-states", tags=["Athlete States"])

# === Team Registrations (R17, RDB10) ===
api_router.include_router(team_registrations.router)  # Múltiplos prefixes internos

# === Training Sessions (R18, R40) ===
api_router.include_router(training_sessions.router, prefix="/training-sessions", tags=["Training Sessions"])

# === Matches & Events (R19, RD1-RD91, RDB13) ===
api_router.include_router(matches.router)  # Já tem prefix /matches
api_router.include_router(match_events.router)  # Já tem prefix definido internamente

# === Reports (R1-R4: Training, Athlete, Wellness, Medical) ===
api_router.include_router(reports.router, prefix="/reports", tags=["Reports"])
