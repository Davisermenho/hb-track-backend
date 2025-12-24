"""
Testes de autenticação JWT.
Ref: FASE 6 — Autenticação com JWT

Cobre:
- Login endpoint
- JWT validation
- Protected endpoints
- Role-based access control
"""

import pytest
from app.core.security import hash_password, verify_password, create_access_token, decode_access_token


class TestPasswordHashing:
    """Testes de hashing de senha."""

    def test_hash_password_returns_hash(self):
        """Verifica que hash_password retorna hash bcrypt."""
        password = "senhaSegura123"
        hashed = hash_password(password)
        
        assert hashed.startswith("$2b$")  # bcrypt prefix
        assert len(hashed) == 60  # bcrypt hash length

    def test_verify_password_correct(self):
        """Verifica senha correta."""
        password = "senhaSegura123"
        hashed = hash_password(password)
        
        assert verify_password(password, hashed) is True

    def test_verify_password_incorrect(self):
        """Verifica senha incorreta."""
        password = "senhaSegura123"
        hashed = hash_password(password)
        
        assert verify_password("senhaErrada", hashed) is False


class TestJWTToken:
    """Testes de criação e validação de JWT."""

    def test_create_access_token(self):
        """Verifica criação de JWT."""
        data = {
            "sub": "user-123",
            "person_id": "person-456",
            "role_code": "coordenador",
            "is_superadmin": False,
            "organization_id": "org-789",
            "membership_id": "mem-abc"
        }
        token = create_access_token(data)
        
        assert token is not None
        assert len(token) > 100  # JWT is long
        assert token.count(".") == 2  # JWT has 3 parts

    def test_decode_access_token(self):
        """Verifica decodificação de JWT."""
        data = {
            "sub": "user-123",
            "person_id": "person-456",
            "role_code": "coordenador",
            "is_superadmin": False,
            "organization_id": "org-789",
            "membership_id": "mem-abc"
        }
        token = create_access_token(data)
        payload = decode_access_token(token)
        
        assert payload["sub"] == "user-123"
        assert payload["person_id"] == "person-456"
        assert payload["role_code"] == "coordenador"
        assert payload["is_superadmin"] is False
        assert payload["organization_id"] == "org-789"
        assert payload["membership_id"] == "mem-abc"
        assert "exp" in payload  # expiration claim

    def test_decode_invalid_token_raises(self):
        """Verifica que token inválido gera exceção."""
        from jose import JWTError
        
        with pytest.raises(JWTError):
            decode_access_token("invalid.token.here")


class TestLoginEndpoint:
    """Testes do endpoint de login."""

    def test_login_success(self, client):
        """Verifica login com credenciais válidas."""
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": "superadmin@seed.local",
                "password": "admin123"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert data["email"] == "superadmin@seed.local"
        assert data["is_superadmin"] is True

    def test_login_wrong_password(self, client):
        """Verifica login com senha errada."""
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": "superadmin@seed.local",
                "password": "senhaErrada"
            }
        )
        
        assert response.status_code == 401
        data = response.json()
        # FastAPI coloca o erro em 'detail'
        assert data["detail"]["error_code"] == "UNAUTHORIZED"

    def test_login_user_not_found(self, client):
        """Verifica login com usuário inexistente."""
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": "naoexiste@teste.com",
                "password": "qualquerSenha"
            }
        )
        
        assert response.status_code == 401
        data = response.json()
        # FastAPI coloca o erro em 'detail'
        assert data["detail"]["error_code"] == "UNAUTHORIZED"


class TestProtectedEndpoints:
    """Testes de endpoints protegidos."""

    def test_access_without_token_401(self, client):
        """Verifica que endpoint protegido sem token retorna 401."""
        response = client.get("/api/v1/teams")
        
        assert response.status_code == 401

    def test_access_with_valid_token(self, client):
        """Verifica que endpoint protegido com token válido funciona."""
        # Login
        login_response = client.post(
            "/api/v1/auth/login",
            json={
                "email": "superadmin@seed.local",
                "password": "admin123"
            }
        )
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]
        
        # Access protected endpoint
        response = client.get(
            "/api/v1/teams",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 200

    def test_access_with_invalid_token_401(self, client):
        """Verifica que token inválido retorna 401."""
        response = client.get(
            "/api/v1/teams",
            headers={"Authorization": "Bearer invalid.token.here"}
        )
        
        assert response.status_code == 401
