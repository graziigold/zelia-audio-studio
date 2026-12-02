from pathlib import Path

import httpx

from app.core.config import settings


class AudioWorkerError(Exception):
    """Erro controlado na comunicação com o worker."""


def generate_audio(
    *,
    reference_audio: Path,
    text: str,
    reference_text: str,
    language: str,
    x_vector_only_mode: bool,
) -> bytes:

    if not settings.audio_worker_url:
        raise AudioWorkerError("Worker não configurado.")

    if not settings.audio_worker_token:
        raise AudioWorkerError("Token do worker não configurado.")

    if not reference_audio.is_file():
        raise AudioWorkerError("Referência não encontrada.")

    if not text or not text.strip():
        raise ValueError("Texto vazio.")

    if not x_vector_only_mode and (
        not reference_text or not reference_text.strip()
    ):
        raise ValueError("Texto de referência vazio.")

    size = reference_audio.stat().st_size

    if size == 0:
        raise AudioWorkerError("Referência vazia.")

    if size > settings.audio_worker_max_upload_bytes:
        raise AudioWorkerError("Referência excede 10 MB.")

    url = f"{settings.audio_worker_url}/v1/generate"

    headers = {
        "Authorization": f"Bearer {settings.audio_worker_token}",
        "Accept": "audio/wav",
    }

    data = {
        "text": text,
        "reference_text": reference_text,
        "language": language,
        "x_vector_only_mode": str(x_vector_only_mode).lower(),
    }

    timeout = httpx.Timeout(
        connect=settings.audio_worker_connect_timeout_seconds,
        read=settings.audio_worker_read_timeout_seconds,
        write=settings.audio_worker_write_timeout_seconds,
        pool=settings.audio_worker_connect_timeout_seconds,
    )

    try:
        with reference_audio.open("rb") as audio_file:
            files = {
                "reference_audio": (
                    reference_audio.name,
                    audio_file,
                    "audio/wav",
                )
            }

            with httpx.Client(
                timeout=timeout,
                follow_redirects=False,
            ) as client:
                with client.stream(
                    "POST",
                    url,
                    headers=headers,
                    data=data,
                    files=files,
                ) as response:

                    response.raise_for_status()

                    content_type = response.headers.get(
                        "content-type", ""
                    ).lower()

                    valid_types = (
                        "audio/wav",
                        "audio/x-wav",
                    )

                    if not any(
                        item in content_type for item in valid_types
                    ):
                        raise AudioWorkerError(
                            "Formato de áudio inesperado."
                        )

                    content_length = response.headers.get(
                        "content-length"
                    )

                    if content_length is not None:
                        try:
                            declared_size = int(content_length)
                        except ValueError:
                            raise AudioWorkerError(
                                "Tamanho de resposta inválido."
                            ) from None

                        if (
                            declared_size
                            > settings.audio_worker_max_response_bytes
                        ):
                            raise AudioWorkerError(
                                "Áudio excede o limite permitido."
                            )

                    chunks = []
                    total_size = 0

                    for chunk in response.iter_bytes():
                        total_size += len(chunk)

                        if (
                            total_size
                            > settings.audio_worker_max_response_bytes
                        ):
                            raise AudioWorkerError(
                                "Áudio excede o limite permitido."
                            )

                        chunks.append(chunk)

                    audio_bytes = b"".join(chunks)

    except httpx.TimeoutException:
        raise AudioWorkerError("Tempo limite excedido.") from None

    except httpx.HTTPStatusError as exc:
        raise AudioWorkerError(
            f"Worker retornou HTTP {exc.response.status_code}."
        ) from None

    except httpx.RequestError:
        raise AudioWorkerError(
            "Falha na conexão com o worker."
        ) from None

    if not audio_bytes:
        raise AudioWorkerError("Áudio retornado está vazio.")

    if (
        len(audio_bytes) < 12
        or audio_bytes[:4] != b"RIFF"
        or audio_bytes[8:12] != b"WAVE"
    ):
        raise AudioWorkerError("Arquivo WAV inválido.")

    return audio_bytes
