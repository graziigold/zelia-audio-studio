import os
from dataclasses import dataclass


@dataclass(frozen=True)
class WorkerSettings:
    model_id: str = os.getenv(
        "TTS_MODEL_ID",
        "Qwen/Qwen3-TTS-12Hz-1.7B-Base",
    )
    language: str = os.getenv("TTS_LANGUAGE", "Portuguese")
    worker_token: str = os.getenv("AUDIO_WORKER_TOKEN", "")
    max_upload_bytes: int = int(
        os.getenv("AUDIO_WORKER_MAX_UPLOAD_BYTES", "10485760")
    )
    max_response_bytes: int = int(
        os.getenv("AUDIO_WORKER_MAX_RESPONSE_BYTES", "52428800")
    )
    max_text_chars: int = int(
        os.getenv("AUDIO_WORKER_MAX_TEXT_CHARS", "1200")
    )

    def validate(self) -> None:
        if len(self.worker_token) < 32:
            raise ValueError(
                "AUDIO_WORKER_TOKEN deve possuir pelo menos 32 caracteres."
            )

        if not self.model_id:
            raise ValueError("TTS_MODEL_ID não configurado.")

        if not self.language:
            raise ValueError("TTS_LANGUAGE não configurado.")

        if not 1 <= self.max_upload_bytes <= 10 * 1024 * 1024:
            raise ValueError("Limite de upload inválido.")

        if not 1 <= self.max_response_bytes <= 50 * 1024 * 1024:
            raise ValueError("Limite de resposta inválido.")

        if not 1 <= self.max_text_chars <= 1200:
            raise ValueError("Limite de texto inválido.")


settings = WorkerSettings()
