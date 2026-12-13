import threading

import numpy as np
import pytest

from app import api  # noqa: F401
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
    monkeypatch.setattr(tts_service, "get_reference_audio", lambda voice_id: reference)
    monkeypatch.setattr(tts_service, "GENERATED_DIR", tmp_path / "generated")
    return tmp_path


def test_second_generation_is_rejected_while_first_is_running(monkeypatch, mocked_voice):
    started = threading.Event()
    release = threading.Event()
    result = []

    def slow_model(**kwargs):
        started.set()
        assert release.wait(timeout=5)
        return np.ones(160, dtype=np.float32), 24000

    monkeypatch.setattr(tts_service, "run_qwen", slow_model)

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


def test_semaphore_is_released_after_generation_error(monkeypatch, mocked_voice):
    def failing_model(**kwargs):
        raise RuntimeError("Falha simulada")

    monkeypatch.setattr(tts_service, "run_qwen", failing_model)
    with pytest.raises(tts_service.AudioGenerationError):
        tts_service.generate_audio("bruna", "Mensagem")

    monkeypatch.setattr(
        tts_service,
        "run_qwen",
        lambda **kwargs: (np.ones(160, dtype=np.float32), 24000),
    )
    output = tts_service.generate_audio("bruna", "Nova mensagem")
    assert output.is_file()
