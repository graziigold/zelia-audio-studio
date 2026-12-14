import pytest
from fastapi.testclient import TestClient

from app import api as api_module


class SettingsStub:
    api_secret_key = "test-secret"

    def validate(self):
        pass


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(api_module, "settings", SettingsStub())

    with TestClient(api_module.app) as test_client:
        yield test_client



def test_production_requires_auth_even_for_loopback(monkeypatch):
    class ProductionSettings:
        app_env = "production"
        api_secret_key = "test-secret"

        def validate(self):
            pass

    monkeypatch.setattr(api_module, "settings", ProductionSettings())

    with TestClient(api_module.app, client=("127.0.0.1", 12345)) as test_client:
        response = test_client.get("/api/presets")

    assert response.status_code == 401


def test_api_rejects_missing_token(client):
    response = client.get("/api/presets")
    assert response.status_code == 401


def test_api_rejects_invalid_token(client):
    response = client.get(
        "/api/presets",
        headers={"Authorization": "Bearer invalid"},
    )
    assert response.status_code == 401


def test_api_accepts_valid_token(client):
    response = client.get(
        "/api/presets",
        headers={"Authorization": "Bearer test-secret"},
    )
    assert response.status_code == 200


def test_health_is_public(client):
    response = client.get("/health")
    assert response.status_code == 200


def test_runpod_ping_is_public(client):
    response = client.get("/ping")
    assert response.status_code == 200


def test_api_accepts_internal_service_header(client):
    response = client.get(
        "/api/presets",
        headers={"X-Audio-Studio-Key": "test-secret"},
    )
    assert response.status_code == 200


def test_lifespan_validates_settings(monkeypatch):
    calls = []

    class ValidatedSettings:
        api_secret_key = "test-secret"

        def validate(self):
            calls.append(True)

    monkeypatch.setattr(
        api_module,
        "settings",
        ValidatedSettings(),
    )

    with TestClient(api_module.app):
        assert calls == [True]


def test_lifespan_blocks_invalid_settings(monkeypatch):
    class InvalidSettings:
        api_secret_key = ""

        def validate(self):
            raise ValueError("Configuração inválida.")

    monkeypatch.setattr(
        api_module,
        "settings",
        InvalidSettings(),
    )

    with pytest.raises(ValueError, match="Configuração inválida"):
        with TestClient(api_module.app):
            pass


from app.core.config import Settings


def test_production_rejects_weak_api_secret():
    settings = Settings(app_env="production", api_secret_key="short")
    with pytest.raises(ValueError, match="API_SECRET_KEY"):
        settings.validate()


def test_production_accepts_valid_api_secret():
    settings = Settings(app_env="production", api_secret_key="s" * 40)
    settings.validate()
