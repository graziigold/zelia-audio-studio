import hmac
import os

from fastapi import Header, HTTPException


def verify_worker_token(
    authorization: str | None = Header(default=None),
) -> None:
    token = os.getenv("AUDIO_WORKER_TOKEN", "")

    if not token:
        raise HTTPException(
            status_code=503,
            detail="Autenticação do worker não configurada.",
        )

    expected = f"Bearer {token}"

    if not authorization or not hmac.compare_digest(
        authorization,
        expected,
    ):
        raise HTTPException(
            status_code=401,
            detail="Não autorizado.",
        )
