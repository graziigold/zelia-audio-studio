"""API de áudio integrada à aplicação principal da ZELIA."""

from __future__ import annotations

import hmac
import ipaddress
from contextlib import asynccontextmanager
import logging
import sys
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from pydantic import BaseModel, Field
from starlette.background import BackgroundTask

from app.core.config import settings
from app.services.geographic_context import (
    GeographicContextError,
    GeographicContextService,
)
from app.services.dynamic_context import DynamicContextBuilder

PROJECT_DIR = Path(__file__).resolve().parents[1]
ENGINE_DIR = PROJECT_DIR / "engine"

sys.path.insert(0, str(ENGINE_DIR))

from app.catalog import CATALOG_VERSION, get_preset, list_presets, render_text
from voice_manager import get_voice, list_voices
from tts_service import (
    AudioGenerationBusyError,
    AudioGenerationError,
    generate_audio,
)


logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.validate()
    yield


limiter = Limiter(key_func=get_remote_address)

app = FastAPI(
    title="ZELIA Audio Studio",
    version="1.0.0",
    description="Serviço integrado de áudio contextual da ZELIA.",
    lifespan=lifespan,
)


app.state.limiter = limiter
app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler,
)

@app.middleware("http")
async def authenticate_api(request: Request, call_next):
    if request.url.path.startswith("/api/"):
        client_host = (
            request.client.host
            if request.client
            else ""
        )

        try:
            is_loopback = ipaddress.ip_address(client_host).is_loopback
        except ValueError:
            is_loopback = False

        # Em produção, nunca confie no IP do peer para dispensar autenticação:
        # proxies/gateways podem fazer a conexão upstream parecer local.
        is_production = getattr(settings, "app_env", "development") == "production"
        if is_production or not is_loopback:
            secret = settings.api_secret_key

            if not secret:
                return JSONResponse(
                    status_code=503,
                    content={"detail": "Autenticação da API não configurada."},
                )

            expected = secret
            received = request.headers.get("x-audio-studio-key", "")
            bearer_received = request.headers.get("authorization", "")
            authenticated = (
                hmac.compare_digest(received, expected)
                or hmac.compare_digest(bearer_received, f"Bearer {expected}")
            )

            if not authenticated:
                return JSONResponse(
                    status_code=401,
                    content={"detail": "Não autorizado."},
                )

    return await call_next(request)


class GenerateRequest(BaseModel):
    voice_id: str = Field(min_length=1, max_length=40)
    text: str = Field(min_length=1, max_length=1200)


class PresetGenerateRequest(BaseModel):
    voice_id: str = Field(min_length=1, max_length=40)
    preset_id: str = Field(pattern=r"^(0[1-9]|1[0-6])$")
    variables: dict[str, str] = Field(default_factory=dict)


class LocationContextRequest(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


@app.get("/api/voices")
@limiter.limit("60/minute")
def voices(request: Request) -> dict[str, Any]:
    return {
        "voices": [
            {
                "voice_id": voice["voice_id"],
                "name": voice["name"],
                "persona": voice["persona"],
                "relationship": voice["relationship"],
            }
            for voice in list_voices()
            if voice.get("authorized_for_voice_cloning") is True
        ]
    }


@app.get("/api/presets")
@limiter.limit("60/minute")
def presets(request: Request) -> dict[str, Any]:
    return {
        "catalog_version": CATALOG_VERSION,
        "presets": list_presets(),
    }


def generate(voice_id: str, text: str) -> FileResponse:
    try:
        voice = get_voice(voice_id)
    except ValueError:
        raise HTTPException(
            status_code=404,
            detail="Voz não encontrada.",
        ) from None

    if voice.get("authorized_for_voice_cloning") is not True:
        raise HTTPException(
            status_code=403,
            detail="Voz não autorizada.",
        )

    if not text.strip():
        raise HTTPException(
            status_code=422,
            detail="Digite uma mensagem.",
        )

    try:
        output_path = generate_audio(
            voice_id=voice_id,
            text=text.strip(),
        )

    except PermissionError:
        raise HTTPException(
            status_code=403,
            detail="A voz não possui autorização para esta operação.",
        ) from None

    except AudioGenerationBusyError:
        raise HTTPException(
            status_code=503,
            detail="Serviço de áudio ocupado. Tente novamente em instantes.",
            headers={"Retry-After": "2"},
        ) from None

    except AudioGenerationError:
        raise HTTPException(
            status_code=503,
            detail="Serviço de áudio indisponível no momento.",
        ) from None

    except ValueError:
        raise HTTPException(
            status_code=502,
            detail="O serviço de áudio retornou uma resposta inválida.",
        ) from None

    except OSError:
        logger.exception("Falha operacional durante a geração de áudio.")
        raise HTTPException(
            status_code=503,
            detail="Não foi possível concluir a geração do áudio.",
        ) from None

    except Exception:
        logger.exception("Erro inesperado durante a geração de áudio.")
        raise HTTPException(
            status_code=500,
            detail="Ocorreu um erro interno ao gerar o áudio.",
        ) from None

    return FileResponse(
        path=output_path,
        media_type="audio/wav",
        filename=f"zelia_{voice_id}.wav",
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate, private",
            "Pragma": "no-cache",
            "X-Content-Type-Options": "nosniff",
        },
        background=BackgroundTask(
            output_path.unlink,
            missing_ok=True,
        ),
    )


@app.post("/api/location-context")
@limiter.limit("10/minute")
async def location_context(
    request: Request,
    payload: LocationContextRequest,
) -> dict[str, Any]:

    service = GeographicContextService()

    try:
        geographic_context = await service.resolve(
            payload.latitude,
            payload.longitude,
        )

        nearby_places = await service.find_nearby(
            payload.latitude,
            payload.longitude,
            limit=10,
        )

        dynamic_context = DynamicContextBuilder.build(
            geographic_context,
            nearby_places,
        )

        candidates = [
            {
                "name": place["name"],
                "distance": place["distance"],
                "address": place["address"],
            }
            for place in nearby_places
            if (
                place.get("name")
                and isinstance(place.get("distance"), (int, float))
                and place["distance"] <= 2000
            )
        ]

        return {
            "context": dynamic_context,
            "candidates": candidates,
        }

    except GeographicContextError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from None


@app.post("/api/generate")
@limiter.limit("5/minute")
def generate_custom(request: Request, payload: GenerateRequest) -> FileResponse:
    return generate(payload.voice_id, payload.text)


@app.post("/api/generate-preset")
@limiter.limit("5/minute")
def generate_preset(request: Request, payload: PresetGenerateRequest) -> FileResponse:
    preset = get_preset(payload.preset_id)

    if preset is None:
        raise HTTPException(
            status_code=404,
            detail="Preset não encontrado.",
        )

    try:
        text = render_text(preset, payload.variables)
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from None

    return generate(payload.voice_id, text)


@app.get("/ping")
@app.get("/health")
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "service": "ZELIA Audio Studio",
    }


@app.get("/")
def root() -> dict[str, str]:
    return {
        "service": "ZELIA Audio Studio",
        "status": "ok",
        "health": "/health",
    }
