"""API local independente do ZELIA Audio Studio."""
from __future__ import annotations
import sys
from pathlib import Path
from typing import Any
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.background import BackgroundTask
PROJECT_DIR = Path(__file__).resolve().parents[1]
ENGINE_DIR = PROJECT_DIR / "engine"
WEB_DIR = PROJECT_DIR / "web"
sys.path.insert(0, str(ENGINE_DIR))
from app.catalog import CATALOG_VERSION, get_preset, list_presets, render_text
from voice_manager import get_voice, list_voices
app = FastAPI(title="ZELIA Audio Studio", version="1.0.0", description="Ambiente local independente para testes de voz e mensagens da ZELIA.")
class GenerateRequest(BaseModel):
    voice_id: str = Field(min_length=1, max_length=40)
    text: str = Field(min_length=1, max_length=1200)
class PresetGenerateRequest(BaseModel):
    voice_id: str = Field(min_length=1, max_length=40)
    preset_id: str = Field(pattern=r"^(0[1-9]|1[0-6])$")
    variables: dict[str, str] = Field(default_factory=dict)
@app.get("/api/voices")
def voices() -> dict[str, Any]:
    return {"voices": [{"voice_id":v["voice_id"],"name":v["name"],"persona":v["persona"],"relationship":v["relationship"]} for v in list_voices() if v.get("authorized_for_voice_cloning") is True]}
@app.get("/api/presets")
def presets() -> dict[str, Any]:
    return {"catalog_version":CATALOG_VERSION,"presets":list_presets()}
def generate(voice_id: str, text: str) -> FileResponse:
    try: voice=get_voice(voice_id)
    except ValueError: raise HTTPException(status_code=404,detail="Voz não encontrada.") from None
    if voice.get("authorized_for_voice_cloning") is not True: raise HTTPException(status_code=403,detail="Voz não autorizada.")
    if not text.strip(): raise HTTPException(status_code=422,detail="Digite uma mensagem.")
    try:
        from tts_service import generate_audio
        output_path=generate_audio(voice_id=voice_id,text=text.strip())
    except Exception as exc:
        raise HTTPException(status_code=503,detail=f"Não foi possível gerar o áudio ({type(exc).__name__}).") from None
    return FileResponse(path=output_path,media_type="audio/wav",filename=f"zelia_{voice_id}.wav",headers={"Cache-Control":"no-store, no-cache, must-revalidate, private","Pragma":"no-cache","X-Content-Type-Options":"nosniff"},background=BackgroundTask(output_path.unlink,missing_ok=True))
@app.post("/api/generate")
def generate_custom(payload: GenerateRequest) -> FileResponse: return generate(payload.voice_id,payload.text)
@app.post("/api/generate-preset")
def generate_preset(payload: PresetGenerateRequest) -> FileResponse:
    preset=get_preset(payload.preset_id)
    if preset is None: raise HTTPException(status_code=404,detail="Preset não encontrado.")
    try: text=render_text(preset,payload.variables)
    except ValueError as exc: raise HTTPException(status_code=422,detail=str(exc)) from None
    return generate(payload.voice_id,text)
@app.get("/health")
def health() -> dict[str,str]: return {"status":"ok","service":"ZELIA Audio Studio"}
app.mount("/",StaticFiles(directory=str(WEB_DIR),html=True),name="audio-studio")
