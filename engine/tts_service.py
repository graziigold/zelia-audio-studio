from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from threading import BoundedSemaphore

from app.core.config import settings
from app.integrations.audio_worker import (
    generate_audio as request_audio,
)
from voice_manager import (
    get_authorized_voice,
    get_reference_audio,
)


BASE_DIR = Path(__file__).resolve().parent
GENERATED_DIR = BASE_DIR / "generated"

_generation_semaphore = BoundedSemaphore(value=1)


class AudioGenerationBusyError(Exception):
    """Indica que já existe uma geração de áudio em andamento."""


def generate_audio(voice_id: str, text: str) -> Path:
    """
    Solicita a geração ao worker remoto e salva o WAV recebido.

    Mantém compatibilidade com a API atual, retornando um Path.
    """

    if not text or not text.strip():
        raise ValueError("O texto não pode estar vazio.")

    voice = get_authorized_voice(voice_id)
    reference_audio = get_reference_audio(voice_id)

    if not reference_audio.is_file():
        raise FileNotFoundError("Áudio de referência não encontrado.")

    if not _generation_semaphore.acquire(blocking=False):
        raise AudioGenerationBusyError(
            "Já existe uma geração de áudio em andamento."
        )

    try:
        audio_bytes = request_audio(
            reference_audio=reference_audio,
            text=text.strip(),
            reference_text=voice["reference_text"],
            language=settings.tts_language,
            x_vector_only_mode=voice["x_vector_only_mode"],
        )
    finally:
        _generation_semaphore.release()

    if not audio_bytes.startswith(b"RIFF") or audio_bytes[8:12] != b"WAVE":
        raise ValueError("O worker retornou um arquivo WAV inválido.")

    voice_output_dir = GENERATED_DIR / voice_id
    voice_output_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    output_path = voice_output_dir / (
        f"zelia_{voice_id}_{timestamp}_{uuid4().hex[:8]}.wav"
    )

    output_path.write_bytes(audio_bytes)

    return output_path
