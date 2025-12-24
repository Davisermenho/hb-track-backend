# Models package
"""
Exporta Base e todos os models SQLAlchemy.

FASE 5 - Modelos conforme RAG V1.1:
- R1: Person (entidade raiz)
- R2/R3: User (usuários + superadmin)
- R4: Role (papéis)
- R6-R8: Membership (vínculos)
- R12-R14: Athlete + AthleteState (atletas + estados)
- R15: Category (categorias por idade)
- R17: TeamRegistration (inscrições)
- R18: TrainingSession (treinos)
- R19: Match (jogos)
- R20: MatchEvent (estatísticas primárias)
- R34: Organization (clube único V1)
- RF6: Team (equipes)
"""

from app.models.base import Base
from app.models.role import Role
from app.models.person import Person
from app.models.user import User
from app.models.organization import Organization
from app.models.membership import Membership
from app.models.season import Season
from app.models.category import Category
from app.models.team import Team
from app.models.athlete import Athlete, AthleteState
from app.models.athlete_state import AthleteStateHistory
from app.models.team_registration import TeamRegistration
from app.models.training_session import TrainingSession
from app.models.match import Match, MatchStatus, MatchType
from app.models.match_event import MatchEvent, EventType

__all__ = [
    # Base
    "Base",
    # Core entities (R1-R4)
    "Role",
    "Person",
    "User",
    # Organization & Access (R34, R6-R8)
    "Organization",
    "Membership",
    "Season",
    # Categories & Teams (R15, RF6)
    "Category",
    "Team",
    # Athletes (R12-R14)
    "Athlete",
    "AthleteState",
    "AthleteStateHistory",
    # Team Registrations (R17)
    "TeamRegistration",
    # Training (R18)
    "TrainingSession",
    # Matches (R19, R20)
    "Match",
    "MatchStatus",
    "MatchType",
    "MatchEvent",
    "EventType",
]
