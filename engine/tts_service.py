from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from threading import BoundedSemaphore

from app.core.config import settings
from voice_manager import get_authorized_voice, get_reference_audio
from workers.qwen_worker.model import generate_audio as run_qwen

GENERATED_DIR = Path("/tmp/zelia-audio/generated")
_generation_semaphore = BoundedSemaphore(value=1)


class AudioGenerationBusyError(Exception):
    """Indica que já existe uma geração de áudio em andamento."""


class AudioGenerationError(Exception):
    """Falha operacional controlada durante a geração de áudio."""


def generate_audio(voice_id: str, text: str) -> Path:
    """Gera áudio diretamente no modelo Qwen do mesmo processo Serverless."""
    if not text or not text.strip():
        raise ValueError("O texto não pode estar vazio.")

    voice = get_authorized_voice(voice_id)
    reference_audio = get_reference_audio(voice_id)
    if not reference_audio.is_file():
        raise AudioGenerationError("Áudio de referência não encontrado no volume persistente.")

    if not _generation_semaphore.acquire(blocking=False):
        raise AudioGenerationBusyError("Já existe uma geração de áudio em andamento.")

    try:
        audio, sample_rate = run_qwen(
            reference_audio=reference_audio,
            text=text.strip(),
            reference_text=voice["reference_text"],
            language=settings.tts_language,
            x_vector_only_mode=voice["x_vector_only_mode"],
        )
    except (FileNotFoundError, RuntimeError, OSError) as exc:
        raise AudioGenerationError("Falha na inferência Qwen3-TTS.") from exc
    finally:
        _generation_semaphore.release()

    if audio.size == 0 or sample_rate <= 0:
        raise ValueError("O modelo retornou um áudio inválido.")

    import soundfile as sf
    voice_output_dir = GENERATED_DIR / voice_id
    voice_output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    output_path = voice_output_dir / f"zelia_{voice_id}_{timestamp}_{uuid4().hex[:8]}.wav"
    sf.write(output_path, audio, sample_rate, format="WAV")
    return output_path
