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


from app.core.config import Settings, get_float


def production_settings(**overrides):
    values = {
        "app_env": "production",
        "audio_worker_url": "https://worker.example.com",
        "audio_worker_token": "w" * 40,
        "runpod_api_key": "r" * 32,
        "api_secret_key": "s" * 40,
    }
    values.update(overrides)
    return Settings(**values)


def test_production_rejects_weak_api_secret():
    settings = production_settings(api_secret_key="short")

    with pytest.raises(ValueError, match="API_SECRET_KEY"):
        settings.validate()


def test_production_rejects_short_worker_token():
    settings = production_settings(audio_worker_token="short")

    with pytest.raises(ValueError, match="AUDIO_WORKER_TOKEN"):
        settings.validate()


def test_production_rejects_excessive_timeout():
    settings = production_settings(
        audio_worker_read_timeout_seconds=121
    )

    with pytest.raises(ValueError, match="READ_TIMEOUT"):
        settings.validate()


def test_production_rejects_url_with_query_string():
    settings = production_settings(
        audio_worker_url="https://worker.example.com?token=secret"
    )

    with pytest.raises(ValueError, match="AUDIO_WORKER_URL"):
        settings.validate()


def test_invalid_numeric_configuration_is_rejected():
    with pytest.raises(ValueError, match="deve ser numérico"):
        get_float("TEST_INVALID_TIMEOUT", "abc")


def test_generation_rate_limit_blocks_sixth_request(client):
    api_module.limiter._storage.reset()

    headers = {"Authorization": "Bearer test-secret"}
    payload = {
        "voice_id": "voz_inexistente",
        "text": "Mensagem de teste",
    }

    try:
        responses = [
            client.post(
                "/api/generate",
                headers=headers,
                json=payload,
            )
            for _ in range(6)
        ]

        assert all(
            response.status_code == 404
            for response in responses[:5]
        )

        assert responses[5].status_code == 429

    finally:
        api_module.limiter._storage.reset()
