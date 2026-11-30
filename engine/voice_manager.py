import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
CATALOG_PATH = BASE_DIR / "voices.json"


def load_catalog():
    """Carrega o catálogo de vozes da ZELIA."""
    with open(CATALOG_PATH, "r", encoding="utf-8") as file:
        return json.load(file)


def list_voices():
    """Lista as vozes cadastradas."""
    catalog = load_catalog()
    return catalog["voices"]


def get_voice(voice_id):
    """Retorna os dados de uma voz pelo identificador."""
    for voice in list_voices():
        if voice["voice_id"] == voice_id:
            return voice

    raise ValueError(f"Voz não encontrada: {voice_id}")


def get_reference_audio(voice_id):
    """Retorna o caminho do áudio de referência."""
    voice = get_voice(voice_id)
    return BASE_DIR / voice["reference_audio"]


def get_generated_audio(voice_id):
    """Retorna o caminho do áudio gerado."""
    voice = get_voice(voice_id)
    return BASE_DIR / voice["generated_audio"]


if __name__ == "__main__":
    for voice in list_voices():
        print(
            f'{voice["voice_id"]}: '
            f'{voice["name"]} ({voice["persona"]})'
        )
