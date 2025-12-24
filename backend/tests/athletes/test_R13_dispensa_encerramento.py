"""
Testes da regra R13/R14 - Estados da atleta.
Ref: Matriz de enforcement

R13: Estados (ativa, lesionada, dispensada) e impactos
R14: "dispensada" encerra participações vigentes
"""
import pytest
from app.services.athlete_service import AthleteService
from app.models.athlete import AthleteState


class TestR13EstadosAtleta:
    """R13: Estados da atleta e transições."""
    
    def test_R13_create_athlete_state_ativa(self, db, organization):
        """Atleta criada com estado 'ativa' por padrão."""
        service = AthleteService(db)
        
        athlete = service.create(
            organization_id=organization.id,
            full_name="Maria Silva",
        )
        
        assert athlete.state == AthleteState.ativa.value
    
    def test_R13_change_to_lesionada(self, db, athlete):
        """Transição para 'lesionada'."""
        service = AthleteService(db)
        
        new_state = service.change_state(
            athlete,
            AthleteState.lesionada,
            reason="Lesão no joelho",
        )
        
        assert new_state.state == AthleteState.lesionada.value
        assert athlete.state == AthleteState.lesionada.value
    
    def test_R13_change_to_dispensada(self, db, athlete):
        """Transição para 'dispensada'."""
        service = AthleteService(db)
        
        new_state = service.change_state(
            athlete,
            AthleteState.dispensada,
            reason="Desligamento a pedido",
        )
        
        assert new_state.state == AthleteState.dispensada.value
        assert athlete.state == AthleteState.dispensada.value
    
    def test_RF16_state_change_creates_history(self, db, athlete):
        """RF16: Alteração cria registro no histórico."""
        service = AthleteService(db)
        
        service.change_state(athlete, AthleteState.lesionada)
        service.change_state(athlete, AthleteState.ativa)
        
        history = service.get_state_history(athlete.id)
        
        # Deve ter: inicial (ativa) + lesionada + ativa
        assert len(history) >= 2


class TestR13DispensadaEncerraParticipacoes:
    """
    R13 Complemento V1.1: "dispensada" encerra team_registrations.
    TODO: Implementar quando TeamRegistration existir
    """
    
    @pytest.mark.skip(reason="Aguardando TeamRegistration model")
    def test_R13_dispensada_closes_registrations(self, db, athlete, team_registration):
        """Ao dispensar, encerra team_registrations vigentes."""
        pass
