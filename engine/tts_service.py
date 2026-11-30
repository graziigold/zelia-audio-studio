import torch
import soundfile as sf

from pathlib import Path
from datetime import datetime
from qwen_tts import Qwen3TTSModel

from voice_manager import (
    get_voice,
    get_reference_audio,
)

MODEL_ID = "Qwen/Qwen3-TTS-12Hz-1.7B-Base"

BASE_DIR = Path(__file__).resolve().parent
GENERATED_DIR = BASE_DIR / "generated"

# O modelo será carregado apenas uma vez.
print("Carregando modelo Qwen3-TTS...")

DEVICE = "mps" if torch.backends.mps.is_available() else "cpu"
DTYPE = torch.float16 if DEVICE == "mps" else torch.float32

model = Qwen3TTSModel.from_pretrained(
    MODEL_ID,
    device_map=DEVICE,
    dtype=DTYPE,
    attn_implementation="sdpa"
)

print("Modelo carregado com sucesso!")


def generate_audio(voice_id: str, text: str) -> Path:
    """
    Gera uma mensagem utilizando uma das vozes cadastradas na ZELIA.
    """

    if not text or not text.strip():
        raise ValueError("O texto não pode estar vazio.")

    voice = get_voice(voice_id)
    reference_audio = get_reference_audio(voice_id)

    if not reference_audio.exists():
        raise FileNotFoundError(
            f"Áudio de referência não encontrado: {reference_audio}"
        )

    print(f"Persona selecionada: {voice['persona']}")
    print(f"Gerando áudio com a voz de {voice['name']}...")

    prompt = model.create_voice_clone_prompt(
        ref_audio=str(reference_audio),
        ref_text=voice["reference_text"],
        x_vector_only_mode=voice["x_vector_only_mode"]
    )

    wavs, sample_rate = model.generate_voice_clone(
        text=text,
        language="Portuguese",
        voice_clone_prompt=prompt
    )

    voice_output_dir = GENERATED_DIR / voice_id
    voice_output_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = voice_output_dir / f"zelia_{voice_id}_{timestamp}.wav"

    sf.write(str(output_path), wavs[0], sample_rate)

    print(f"Áudio gerado: {output_path}")

    return output_path


if __name__ == "__main__":
    output = generate_audio(
        voice_id="bruna",
        text="Oi, amiga! Já chegou em casa? Estou te esperando. Me avisa quando chegar, tá?"
    )

    print(f"Teste concluído: {output}")
