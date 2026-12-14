import json
import os
from pathlib import Path
from typing import Any, TypedDict


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("ZELIA_DATA_DIR", "/runpod-volume/zelia-audio"))
CATALOG_PATH = DATA_DIR / "voices.json"
BUNDLED_CATALOG_PATH = BASE_DIR / "voices.json"
EXAMPLE_CATALOG_PATH = BASE_DIR / "voices.example.json"

REFERENCES_DIR = DATA_DIR / "references"
GENERATED_DIR = Path(os.getenv("ZELIA_GENERATED_DIR", "/tmp/zelia-audio/generated"))


class Voice(TypedDict):
    voice_id: str
    name: str
    persona: str
    relationship: str
    reference_audio: str
    generated_audio: str
    reference_text: str
    authorized_for_voice_cloning: bool
    x_vector_only_mode: bool


def _validate_voice(voice: Any, index: int) -> None:
    """Valida os campos e os tipos de um registro de voz."""
    if not isinstance(voice, dict):
        raise ValueError(f"Registro de voz inválido na posição {index}.")

    required_strings = (
        "voice_id",
        "name",
        "persona",
        "relationship",
        "reference_audio",
        "generated_audio",
        "reference_text",
    )

    for field in required_strings:
        value = voice.get(field)
        if not isinstance(value, str):
            raise ValueError(
                f"Campo '{field}' inválido na posição {index}."
            )

    if not voice["voice_id"].strip():
        raise ValueError(f"voice_id vazio na posição {index}.")

    if not voice["name"].strip():
        raise ValueError(f"name vazio na posição {index}.")

    for field in (
        "authorized_for_voice_cloning",
        "x_vector_only_mode",
    ):
        if type(voice.get(field)) is not bool:
            raise ValueError(
                f"Campo '{field}' deve ser booleano na posição {index}."
            )


def load_catalog() -> dict[str, Any]:
    """Carrega e valida o catálogo local ou o catálogo de exemplo."""
    catalog_path = next(
        (path for path in (CATALOG_PATH, BUNDLED_CATALOG_PATH, EXAMPLE_CATALOG_PATH) if path.is_file()),
        None,
    )

    if catalog_path is None:
        raise FileNotFoundError("Catálogo de vozes não encontrado no volume persistente.")

    with catalog_path.open("r", encoding="utf-8") as file:
        catalog = json.load(file)

    if not isinstance(catalog, dict):
        raise ValueError("O catálogo deve ser um objeto JSON.")

    voices = catalog.get("voices")

    if not isinstance(voices, list):
        raise ValueError("O catálogo deve conter uma lista de vozes.")

    voice_ids: set[str] = set()

    for index, voice in enumerate(voices):
        _validate_voice(voice, index)

        voice_id = voice["voice_id"]

        if voice_id in voice_ids:
            raise ValueError(f"voice_id duplicado: {voice_id}")

        voice_ids.add(voice_id)

    return catalog


def list_voices() -> list[Voice]:
    """Lista as vozes cadastradas e validadas."""
    catalog = load_catalog()
    return catalog["voices"]


def get_voice(voice_id: str) -> Voice:
    """Retorna uma voz pelo identificador."""
    for voice in list_voices():
        if voice["voice_id"] == voice_id:
            return voice

    raise ValueError(f"Voz não encontrada: {voice_id}")


def get_authorized_voice(voice_id: str) -> Voice:
    """Retorna somente vozes com autorização explícita para clonagem."""
    voice = get_voice(voice_id)

    if voice["authorized_for_voice_cloning"] is not True:
        raise PermissionError(
            f"A voz '{voice_id}' não possui autorização para clonagem."
        )

    return voice


def _resolve_voice_path(
    voice: Voice,
    field: str,
    allowed_directory: Path,
) -> Path:
    """Resolve um caminho e impede acesso fora do diretório permitido."""
    relative_path = Path(voice[field])

    if relative_path.is_absolute():
        raise ValueError(f"Caminho absoluto não permitido: {field}")

    allowed_root = allowed_directory.resolve()
    path_base = DATA_DIR if field == "reference_audio" else GENERATED_DIR.parent
    resolved_path = (path_base / relative_path).resolve()

    try:
        resolved_path.relative_to(allowed_root)
    except ValueError:
        raise ValueError(
            f"Caminho fora do diretório permitido: {field}"
        ) from None

    return resolved_path


def get_reference_audio(voice_id: str) -> Path:
    """Retorna o áudio de referência dentro da pasta privada."""
    voice = get_voice(voice_id)
    return _resolve_voice_path(
        voice,
        "reference_audio",
        REFERENCES_DIR,
    )


def get_generated_audio(voice_id: str) -> Path:
    """Retorna o caminho de saída dentro da pasta de áudios gerados."""
    voice = get_voice(voice_id)
    return _resolve_voice_path(
        voice,
        "generated_audio",
        GENERATED_DIR,
    )


if __name__ == "__main__":
    for voice in list_voices():
        print(
            f'{voice["voice_id"]}: '
            f'{voice["name"]} ({voice["persona"]})'
        )
