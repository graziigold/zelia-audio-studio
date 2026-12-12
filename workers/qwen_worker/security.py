import hmac
import os

from fastapi import Header, HTTPException


def verify_worker_token(
    x_audio_worker_token: str | None = Header(default=None, alias="X-Audio-Worker-Token"),
) -> None:
    token = os.getenv("AUDIO_WORKER_TOKEN", "")
    if not token:
        raise HTTPException(status_code=503, detail="Autenticação do worker não configurada.")
    if not x_audio_worker_token or not hmac.compare_digest(x_audio_worker_token, token):
        raise HTTPException(status_code=401, detail="Não autorizado.")
