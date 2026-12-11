import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv

PROJECT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_DIR / ".env")


def get_int(name: str, default: str) -> int:
    try:
        return int(os.getenv(name, default))
    except ValueError:
        raise ValueError(f"{name} deve ser um número inteiro.") from None


def get_float(name: str, default: str) -> float:
    try:
        return float(os.getenv(name, default))
    except ValueError:
        raise ValueError(f"{name} deve ser numérico.") from None


@dataclass(frozen=True)
class Settings:
    app_env: str = os.getenv("APP_ENV", "development")

    audio_worker_url: str = os.getenv(
        "AUDIO_WORKER_URL", ""
    ).rstrip("/")

    audio_worker_token: str = os.getenv(
        "AUDIO_WORKER_TOKEN", ""
    )

    audio_worker_connect_timeout_seconds: float = get_float(
        "AUDIO_WORKER_CONNECT_TIMEOUT_SECONDS", "10"
    )

    audio_worker_read_timeout_seconds: float = get_float(
        "AUDIO_WORKER_READ_TIMEOUT_SECONDS", "60"
    )

    audio_worker_write_timeout_seconds: float = get_float(
        "AUDIO_WORKER_WRITE_TIMEOUT_SECONDS", "30"
    )

    audio_worker_max_upload_bytes: int = get_int(
        "AUDIO_WORKER_MAX_UPLOAD_BYTES", "10485760"
    )

    audio_worker_max_response_bytes: int = get_int(
        "AUDIO_WORKER_MAX_RESPONSE_BYTES", "52428800"
    )

    api_secret_key: str = os.getenv("API_SECRET_KEY", "")

    # Contexto geográfico - Geoapify
    geoapify_api_key: str = os.getenv("GEOAPIFY_API_KEY", "")

    geoapify_timeout_seconds: float = get_float(
        "GEOAPIFY_TIMEOUT_SECONDS", "10"
    )

    geoapify_places_radius_meters: int = get_int(
        "GEOAPIFY_PLACES_RADIUS_METERS", "1000"
    )

    tts_model_id: str = os.getenv(
        "TTS_MODEL_ID",
        "Qwen/Qwen3-TTS-12Hz-1.7B-Base",
    )

    tts_language: str = os.getenv("TTS_LANGUAGE", "Portuguese")

    def validate(self) -> None:
        if not 1 <= self.geoapify_timeout_seconds <= 30:
            raise ValueError(
                "GEOAPIFY_TIMEOUT_SECONDS deve estar entre 1 e 30."
            )

        if not 100 <= self.geoapify_places_radius_meters <= 5000:
            raise ValueError(
                "GEOAPIFY_PLACES_RADIUS_METERS deve estar entre 100 e 5000."
            )

        if self.app_env not in {
            "development",
            "testing",
            "production",
        }:
            raise ValueError("APP_ENV inválido.")

        positive_values = {
            "AUDIO_WORKER_CONNECT_TIMEOUT_SECONDS":
                self.audio_worker_connect_timeout_seconds,
            "AUDIO_WORKER_READ_TIMEOUT_SECONDS":
                self.audio_worker_read_timeout_seconds,
            "AUDIO_WORKER_WRITE_TIMEOUT_SECONDS":
                self.audio_worker_write_timeout_seconds,
            "AUDIO_WORKER_MAX_UPLOAD_BYTES":
                self.audio_worker_max_upload_bytes,
            "AUDIO_WORKER_MAX_RESPONSE_BYTES":
                self.audio_worker_max_response_bytes,
        }

        invalid = [
            name
            for name, value in positive_values.items()
            if value <= 0
        ]

        if invalid:
            raise ValueError(
                "Configurações devem ser maiores que zero: "
                + ", ".join(invalid)
            )

        timeout_limits = {
            "AUDIO_WORKER_CONNECT_TIMEOUT_SECONDS": (1, 30),
            "AUDIO_WORKER_READ_TIMEOUT_SECONDS": (1, 120),
            "AUDIO_WORKER_WRITE_TIMEOUT_SECONDS": (1, 120),
        }

        for name, (minimum, maximum) in timeout_limits.items():
            value = positive_values[name]

            if not minimum <= value <= maximum:
                raise ValueError(
                    f"{name} deve estar entre {minimum} e {maximum}."
                )

        if self.audio_worker_max_upload_bytes > 10 * 1024 * 1024:
            raise ValueError(
                "AUDIO_WORKER_MAX_UPLOAD_BYTES não pode exceder 10 MB."
            )

        if self.audio_worker_max_response_bytes > 50 * 1024 * 1024:
            raise ValueError(
                "AUDIO_WORKER_MAX_RESPONSE_BYTES não pode exceder 50 MB."
            )

        if self.app_env == "production":
            required = {
                "AUDIO_WORKER_URL": self.audio_worker_url,
                "AUDIO_WORKER_TOKEN": self.audio_worker_token,
                "API_SECRET_KEY": self.api_secret_key,
            }

            missing = [
                name
                for name, value in required.items()
                if not value
            ]

            if missing:
                raise ValueError(
                    "Configurações obrigatórias ausentes: "
                    + ", ".join(missing)
                )

            if len(self.api_secret_key) < 32:
                raise ValueError(
                    "API_SECRET_KEY deve possuir pelo menos 32 caracteres."
                )

            if len(self.audio_worker_token) < 32:
                raise ValueError(
                    "AUDIO_WORKER_TOKEN deve possuir pelo menos 32 caracteres."
                )

            parsed_url = urlparse(self.audio_worker_url)

            if (
                parsed_url.scheme != "https"
                or not parsed_url.hostname
                or parsed_url.username
                or parsed_url.password
                or parsed_url.query
                or parsed_url.fragment
            ):
                raise ValueError(
                    "AUDIO_WORKER_URL deve utilizar HTTPS, "
                    "sem credenciais, query string ou fragmento."
                )


settings = Settings()
