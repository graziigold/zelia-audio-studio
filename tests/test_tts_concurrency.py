import threading

import pytest

from app import api  # Garante a inclusão de engine no caminho de importação.
import tts_service


@pytest.fixture
def mocked_voice(monkeypatch, tmp_path):
    reference = tmp_path / "reference.wav"
    reference.write_bytes(b"reference")

    monkeypatch.setattr(
        tts_service,
        "get_authorized_voice",
        lambda voice_id: {
            "reference_text": "Texto de referência",
            "x_vector_only_mode": False,
        },
    )
    monkeypatch.setattr(
        tts_service,
        "get_reference_audio",
        lambda voice_id: reference,
    )
    monkeypatch.setattr(tts_service, "GENERATED_DIR", tmp_path / "generated")

    return tmp_path


def test_second_generation_is_rejected_while_first_is_running(
    monkeypatch, mocked_voice
):
    started = threading.Event()
    release = threading.Event()
    result = []

    def slow_worker(**kwargs):
        started.set()
        assert release.wait(timeout=5)
        return b"RIFF0000WAVE"

    monkeypatch.setattr(tts_service, "request_audio", slow_worker)

    def first_generation():
        try:
            result.append(tts_service.generate_audio("bruna", "Mensagem"))
        except Exception as exc:
            result.append(exc)

    thread = threading.Thread(target=first_generation)
    thread.start()

    try:
        assert started.wait(timeout=5)

        with pytest.raises(tts_service.AudioGenerationBusyError):
            tts_service.generate_audio("bruna", "Segunda mensagem")
    finally:
        release.set()
        thread.join(timeout=5)

    assert not thread.is_alive()
    assert len(result) == 1
    assert not isinstance(result[0], Exception)
    assert result[0].is_file()


def test_semaphore_is_released_after_generation_error(
    monkeypatch, mocked_voice
):
    def failing_worker(**kwargs):
        raise RuntimeError("Falha simulada")

    monkeypatch.setattr(tts_service, "request_audio", failing_worker)

    with pytest.raises(RuntimeError, match="Falha simulada"):
        tts_service.generate_audio("bruna", "Mensagem")

    monkeypatch.setattr(
        tts_service,
        "request_audio",
        lambda **kwargs: b"RIFF0000WAVE",
    )

    output = tts_service.generate_audio("bruna", "Nova mensagem")

    assert output.is_file()
