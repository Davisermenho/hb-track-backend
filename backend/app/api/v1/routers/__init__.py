"""API v1 routers package (FASE 5 - recursos conforme RAG V1.1)"""

from app.api.v1.routers import (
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

__all__ = [
    "health",
    "persons",
    "categories",
    "roles",
    "organizations",
    "seasons",
    "users",
    "memberships",
    "teams",
    "athletes",
    "athlete_states",
    "team_registrations",
    "training_sessions",
    "matches",
    "match_events",
    "reports",
]

# Routers disponíveis mas não registrados ainda na API v1 (FASE 6+):
# - attendance
# - audit_logs
# - competitions
# - competition_seasons
# - match_roster
# - match_teams
# - permissions
# - wellness_post
# - wellness_pre
