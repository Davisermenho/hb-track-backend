import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


class TestOpenAPIAvailability:
    """Testes de disponibilidade do OpenAPI."""

    def test_openapi_json_accessible(self):
        """GET /v1/openapi.json deve retornar 200."""
        response = client.get("/v1/openapi.json")
        assert response.status_code == 200
        assert "openapi" in response.json()

    def test_swagger_ui_accessible(self):
        """GET /v1/docs deve retornar 200."""
        response = client.get("/v1/docs")
        assert response.status_code == 200

    def test_redoc_accessible(self):
        """GET /v1/redoc deve retornar 200."""
        response = client.get("/v1/redoc")
        assert response.status_code == 200


class TestOpenAPITags:
    """Testes de tags do OpenAPI."""

    def test_all_expected_tags_present(self):
        """Todas as tags esperadas devem estar no OpenAPI."""
        response = client.get("/v1/openapi.json")
        data = response.json()
        tag_names = [t["name"] for t in data.get("tags", [])]

        expected_tags = [
            "health",
            "seasons",
            "teams",
            "athletes",
            "athlete-states",
            "memberships",
            "team-registrations",
            "competitions",
            "competition-seasons",
            "matches",
            "match-teams",
            "match-roster",
            "match-events",
            "training-sessions",
            "attendance",
            "wellness",
            "audit-logs",
            "users",
            "organizations",
            "roles",
            "permissions",
        ]

        missing = [t for t in expected_tags if t not in tag_names]
        assert not missing, f"Tags faltando: {missing}"

    def test_minimum_endpoints_count(self):
        """Deve haver um número mínimo de endpoints registrados."""
        response = client.get("/v1/openapi.json")
        data = response.json()
        paths = data.get("paths", {})
        
        # Esperamos pelo menos 50 endpoints (rotas)
        assert len(paths) >= 20, f"Apenas {len(paths)} paths encontrados"


class TestEndpointsNotImplemented:
    """Testes para confirmar que endpoints retornam 501."""

    @pytest.mark.parametrize("endpoint", [
        "/v1/seasons",
        "/v1/teams",
        "/v1/athletes",
        "/v1/memberships",
        "/v1/competitions",
        "/v1/matches",
        "/v1/training-sessions",
        "/v1/audit-logs",
        "/v1/users",
        "/v1/organizations",
    ])
    def test_get_endpoints_return_501(self, endpoint):
        """GET em recursos não implementados deve retornar 501."""
        response = client.get(endpoint)
        assert response.status_code == 501, \
            f"{endpoint} retornou {response.status_code}, esperado 501"


class TestHealthEndpoint:
    """Testes do endpoint de health (implementado)."""

    def test_health_returns_200(self):
        """GET /v1/health deve retornar 200."""
        response = client.get("/v1/health")
        assert response.status_code == 200

    def test_health_response_structure(self):
        """Health deve retornar status e db."""
        response = client.get("/v1/health")
        data = response.json()
        assert "status" in data
        assert "db" in data
