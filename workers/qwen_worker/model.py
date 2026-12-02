from pathlib import Path
from threading import Lock
from typing import Any

import numpy as np


_model: Any = None
_model_lock = Lock()
_inference_lock = Lock()


def get_model() -> Any:
    """Carrega o Qwen3-TTS uma única vez na GPU."""

    global _model

    if _model is not None:
        return _model

    with _model_lock:
        if _model is not None:
            return _model

        import torch
        from qwen_tts import Qwen3TTSModel

        if not torch.cuda.is_available():
            raise RuntimeError(
                "GPU CUDA indisponível. "
                "Verifique a configuração do RunPod."
            )

        dtype = (
            torch.bfloat16
            if torch.cuda.is_bf16_supported()
            else torch.float16
        )

        from .config import settings

        _model = Qwen3TTSModel.from_pretrained(
            settings.model_id,
            device_map="cuda:0",
            dtype=dtype,
            attn_implementation="sdpa",
        )

    return _model


def generate_audio(
    *,
    reference_audio: Path,
    text: str,
    reference_text: str,
    language: str,
    x_vector_only_mode: bool,
) -> tuple[np.ndarray, int]:
    """Gera áudio usando prompt de clonagem do Qwen3-TTS."""

    if not reference_audio.is_file():
        raise FileNotFoundError(
            "Áudio de referência não encontrado."
        )

    if not text.strip():
        raise ValueError("Texto de geração vazio.")

    if not reference_text.strip():
        raise ValueError(
            "Transcrição da referência obrigatória."
        )

    model = get_model()

    with _inference_lock:
        voice_clone_prompt = model.create_voice_clone_prompt(
            ref_audio=str(reference_audio),
            ref_text=reference_text,
            x_vector_only_mode=x_vector_only_mode,
        )

        wavs, sample_rate = model.generate_voice_clone(
            text=text,
            language=language,
            voice_clone_prompt=voice_clone_prompt,
        )

    if not wavs:
        raise RuntimeError("O Qwen não retornou áudio.")

    audio = np.asarray(wavs[0], dtype=np.float32)

    if audio.size == 0:
        raise RuntimeError("O Qwen retornou áudio vazio.")

    return audio, int(sample_rate)
