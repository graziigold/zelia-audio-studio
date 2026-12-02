import io
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path

import soundfile as sf
from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from starlette.concurrency import run_in_threadpool

from .config import settings
from .model import generate_audio
from .schemas import GenerationMetadata
from .security import verify_worker_token


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.validate()
    yield


app = FastAPI(
    title="ZELIA Qwen3-TTS Worker",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "qwen-tts-worker"}


@app.post(
    "/v1/generate",
    dependencies=[Depends(verify_worker_token)],
)
async def generate(
    reference_audio: UploadFile = File(...),
    text: str = Form(...),
    reference_text: str = Form(""),
    language: str = Form("Portuguese"),
    x_vector_only_mode: bool = Form(False),
):
    metadata = GenerationMetadata(
        text=text,
        reference_text=reference_text,
        language=language,
        x_vector_only_mode=x_vector_only_mode,
    )

    if metadata.language != settings.language:
        raise HTTPException(
            status_code=400,
            detail="Idioma não permitido para este worker.",
        )

    suffix = Path(reference_audio.filename or "").suffix.lower()

    if suffix not in {".wav"}:
        raise HTTPException(
            status_code=400,
            detail="O áudio de referência deve estar em formato WAV.",
        )

    try:
        with tempfile.NamedTemporaryFile(
            suffix=".wav",
            delete=False,
        ) as temporary_file:
            reference_path = Path(temporary_file.name)

            total_bytes = 0

            while chunk := await reference_audio.read(1024 * 1024):
                total_bytes += len(chunk)

                if total_bytes > settings.max_upload_bytes:
                    raise HTTPException(
                        status_code=413,
                        detail="Áudio de referência excede o limite permitido.",
                    )

                temporary_file.write(chunk)

        if total_bytes == 0:
            raise HTTPException(
                status_code=400,
                detail="O arquivo de referência está vazio.",
            )

        with reference_path.open("rb") as audio_file:
            header = audio_file.read(12)

        if header[:4] != b"RIFF" or header[8:12] != b"WAVE":
            raise HTTPException(
                status_code=400,
                detail="Arquivo WAV inválido.",
            )

        try:
            audio, sample_rate = await run_in_threadpool(
                generate_audio,
                reference_audio=reference_path,
                text=metadata.text,
                reference_text=metadata.reference_text,
                language=metadata.language,
                x_vector_only_mode=metadata.x_vector_only_mode,
            )
        except FileNotFoundError:
            raise HTTPException(
                status_code=400,
                detail="Áudio de referência inválido.",
            )
        except ValueError as exc:
            raise HTTPException(
                status_code=400,
                detail=str(exc),
            )

        output = io.BytesIO()
        sf.write(output, audio, sample_rate, format="WAV")
        audio_bytes = output.getvalue()

        if len(audio_bytes) > settings.max_response_bytes:
            raise HTTPException(
                status_code=413,
                detail="Áudio gerado excede o limite permitido.",
            )

        return Response(
            content=audio_bytes,
            media_type="audio/wav",
            headers={
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
            },
        )

    finally:
        await reference_audio.close()

        if "reference_path" in locals():
            reference_path.unlink(missing_ok=True)
