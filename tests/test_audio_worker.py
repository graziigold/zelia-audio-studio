from dataclasses import replace
from pathlib import Path

import httpx
import pytest

import app.integrations.audio_worker as audio_worker
from app.integrations.audio_worker import (
    AudioWorkerError,
    generate_audio,
)


@pytest.fixture
def configured_worker(monkeypatch):
    test_settings = replace(
        audio_worker.settings,
        audio_worker_url="https://worker.example.com",
        audio_worker_token="token-de-teste",
        audio_worker_max_upload_bytes=10,
        audio_worker_max_response_bytes=20,
    )

    monkeypatch.setattr(
        audio_worker,
        "settings",
        test_settings,
    )

    return test_settings


@pytest.fixture
def reference_audio(tmp_path):
    path = tmp_path / "reference.wav"
    path.write_bytes(b"reference")
    return path


def test_worker_not_configured():
    with pytest.raises(
        AudioWorkerError,
        match="Worker não configurado",
    ):
        generate_audio(
            reference_audio=Path("referencia.wav"),
            text="Mensagem de teste",
            reference_text="Texto de referência",
            language="Portuguese",
            x_vector_only_mode=False,
        )


def test_reference_audio_exceeds_upload_limit(
    configured_worker,
    tmp_path,
):
    reference = tmp_path / "reference.wav"
    reference.write_bytes(b"12345678901")

    with pytest.raises(
        AudioWorkerError,
        match="excede 10 MB",
    ):
        generate_audio(
            reference_audio=reference,
            text="Mensagem de teste",
            reference_text="Texto de referência",
            language="Portuguese",
            x_vector_only_mode=False,
        )


def test_worker_timeout(
    configured_worker,
    reference_audio,
    monkeypatch,
):
    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def stream(self, *args, **kwargs):
            raise httpx.ReadTimeout("timeout")

    monkeypatch.setattr(
        audio_worker.httpx,
        "Client",
        FakeClient,
    )

    with pytest.raises(
        AudioWorkerError,
        match="Tempo limite excedido",
    ):
        generate_audio(
            reference_audio=reference_audio,
            text="Mensagem de teste",
            reference_text="Texto de referência",
            language="Portuguese",
            x_vector_only_mode=False,
        )


def test_worker_connection_error(
    configured_worker,
    reference_audio,
    monkeypatch,
):
    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def stream(self, *args, **kwargs):
            raise httpx.ConnectError("connection failed")

    monkeypatch.setattr(
        audio_worker.httpx,
        "Client",
        FakeClient,
    )

    with pytest.raises(
        AudioWorkerError,
        match="Falha na conexão",
    ):
        generate_audio(
            reference_audio=reference_audio,
            text="Mensagem de teste",
            reference_text="Texto de referência",
            language="Portuguese",
            x_vector_only_mode=False,
        )


def test_worker_http_500(
    configured_worker,
    reference_audio,
    monkeypatch,
):
    class FakeResponse:
        def raise_for_status(self):
            request = httpx.Request("POST", "https://worker.example.com")
            response = httpx.Response(500, request=request)
            raise httpx.HTTPStatusError(
                "Server error",
                request=request,
                response=response,
            )

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def stream(self, *args, **kwargs):
            from contextlib import nullcontext
            return nullcontext(FakeResponse())

    monkeypatch.setattr(audio_worker.httpx, "Client", FakeClient)

    with pytest.raises(AudioWorkerError, match="HTTP 500"):
        generate_audio(
            reference_audio=reference_audio,
            text="Teste",
            reference_text="Referência",
            language="Portuguese",
            x_vector_only_mode=False,
        )


def test_invalid_content_type(
    configured_worker,
    reference_audio,
    monkeypatch,
):
    from contextlib import nullcontext

    class FakeResponse:
        headers = {"content-type": "application/json"}

        def raise_for_status(self):
            pass

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def stream(self, *args, **kwargs):
            return nullcontext(FakeResponse())

    monkeypatch.setattr(audio_worker.httpx, "Client", FakeClient)

    with pytest.raises(AudioWorkerError, match="Formato de áudio inesperado"):
        generate_audio(
            reference_audio=reference_audio,
            text="Teste",
            reference_text="Referência",
            language="Portuguese",
            x_vector_only_mode=False,
        )


def test_invalid_wav(
    configured_worker,
    reference_audio,
    monkeypatch,
):
    from contextlib import nullcontext

    class FakeResponse:
        headers = {"content-type": "audio/wav"}

        def raise_for_status(self):
            pass

        def iter_bytes(self):
            yield b"NOT_A_VALID_WAV"

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def stream(self, *args, **kwargs):
            return nullcontext(FakeResponse())

    monkeypatch.setattr(audio_worker.httpx, "Client", FakeClient)

    with pytest.raises(AudioWorkerError, match="WAV inválido"):
        generate_audio(
            reference_audio=reference_audio,
            text="Teste",
            reference_text="Referência",
            language="Portuguese",
            x_vector_only_mode=False,
        )


def test_response_exceeds_limit(
    configured_worker,
    reference_audio,
    monkeypatch,
):
    from contextlib import nullcontext

    class FakeResponse:
        headers = {
            "content-type": "audio/wav",
            "content-length": "21",
        }

        def raise_for_status(self):
            pass

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def stream(self, *args, **kwargs):
            return nullcontext(FakeResponse())

    monkeypatch.setattr(audio_worker.httpx, "Client", FakeClient)

    with pytest.raises(
        AudioWorkerError,
        match="Áudio excede o limite permitido",
    ):
        generate_audio(
            reference_audio=reference_audio,
            text="Teste",
            reference_text="Referência",
            language="Portuguese",
            x_vector_only_mode=False,
        )


def test_successful_wav_response(
    configured_worker,
    reference_audio,
    monkeypatch,
):
    from contextlib import nullcontext

    wav_bytes = (
        b"RIFF"
        + (4).to_bytes(4, "little")
        + b"WAVE"
    )

    class FakeResponse:
        headers = {
            "content-type": "audio/wav",
            "content-length": str(len(wav_bytes)),
        }

        def raise_for_status(self):
            pass

        def iter_bytes(self):
            yield wav_bytes

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def stream(self, *args, **kwargs):
            return nullcontext(FakeResponse())

    monkeypatch.setattr(
        audio_worker.httpx,
        "Client",
        FakeClient,
    )

    result = generate_audio(
        reference_audio=reference_audio,
        text="Teste",
        reference_text="Referência",
        language="Portuguese",
        x_vector_only_mode=False,
    )

    assert result == wav_bytes
