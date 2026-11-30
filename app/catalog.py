"""Catálogo versionado de mensagens revisadas do ZELIA Áudio Contextual."""

from __future__ import annotations

import re
from typing import Any

CATALOG_VERSION = 1

_PRESETS: tuple[dict[str, Any], ...] = (
    {"id": "01", "context": "rideshare", "context_label": "Uber / 99", "persona": "amiga", "situation": "Aguardando embarque", "interaction_mode": "contextual_message", "text": "Oi, amiga! Já conseguiu seu carro? Quando chegar, me avisa, tá?", "variables": []},
    {"id": "02", "context": "rideshare", "context_label": "Uber / 99", "persona": "amiga", "situation": "Referência geográfica", "interaction_mode": "contextual_message", "text": "Oi, amiga! Você já passou pelo {{PONTO_REFERENCIA}}? Quando chegar, me avisa, tá?", "variables": [{"name": "PONTO_REFERENCIA", "required": True, "source": "user_confirmed_location_search", "sensitivity": "location", "transient": True}]},
    {"id": "03", "context": "rideshare", "context_label": "Uber / 99", "persona": "parceiro(a)", "situation": "Acompanhamento", "interaction_mode": "contextual_message", "text": "Oi, amor! Deu tudo certo com o carro? Quando chegar, me manda uma mensagem. Quero saber se chegou bem.", "variables": []},
    {"id": "04", "context": "rideshare", "context_label": "Uber / 99", "persona": "familiar", "situation": "Acompanhamento", "interaction_mode": "contextual_message", "text": "Oi! Só passando para saber se você conseguiu seu transporte. Me avisa quando chegar, combinado?", "variables": []},
    {"id": "05", "context": "public_transport", "context_label": "Transporte público", "persona": "amiga", "situation": "Durante o trajeto", "interaction_mode": "contextual_message", "text": "Amiga, como está o caminho? Espero que esteja tudo tranquilo. Depois me conta quando chegar!", "variables": []},
    {"id": "06", "context": "public_transport", "context_label": "Transporte público", "persona": "parceiro(a)", "situation": "Durante o trajeto", "interaction_mode": "contextual_message", "text": "Oi, amor! Como está indo a viagem? Quando chegar, me avisa. Estou com saudade!", "variables": []},
    {"id": "07", "context": "public_transport", "context_label": "Transporte público", "persona": "familiar", "situation": "Durante o trajeto", "interaction_mode": "contextual_message", "text": "Oi! Está tudo bem por aí? Quando chegar ao seu destino, me dá um retorno, tá?", "variables": []},
    {"id": "08", "context": "public_transport", "context_label": "Transporte público", "persona": "responsável", "situation": "Acompanhamento", "interaction_mode": "contextual_message", "text": "Oi! Passando para saber se está tudo certo no caminho. Me avisa quando chegar, por favor.", "variables": []},
    {"id": "09", "context": "work", "context_label": "Trabalho", "persona": "amiga", "situation": "Pausa no trabalho", "interaction_mode": "contextual_message", "text": "Amiga, lembrei de você! Já conseguiu fazer uma pausa hoje? Não esquece de se cuidar também.", "variables": []},
    {"id": "10", "context": "work", "context_label": "Trabalho", "persona": "parceiro(a)", "situation": "Contato cotidiano", "interaction_mode": "contextual_message", "text": "Oi, amor! Como está sendo seu dia? Passei para te dar um oi. Depois a gente se fala com calma.", "variables": []},
    {"id": "11", "context": "work", "context_label": "Trabalho", "persona": "familiar", "situation": "Contato cotidiano", "interaction_mode": "contextual_message", "text": "Oi! Como estão as coisas por aí? Espero que seu dia esteja tranquilo. Depois me conta como foi.", "variables": []},
    {"id": "12", "context": "work", "context_label": "Trabalho", "persona": "responsável", "situation": "Contato cotidiano", "interaction_mode": "contextual_message", "text": "Oi! Só passando para saber como você está. Quando tiver um tempinho, me dá notícias.", "variables": []},
    {"id": "13", "context": "unwanted_encounter", "context_label": "Conversa ou encontro indesejado", "persona": "amiga", "situation": "Ligação simulada", "interaction_mode": "simulated_call", "text": "Alô? Amiga, tudo bem?\n\n(pausa)\n\nEntão, preciso te contar uma coisa! Você consegue falar comigo agora?\n\n(pausa)\n\nAh, entendi. Quando puder, me retorna, tá? Beijo!", "variables": []},
    {"id": "14", "context": "unwanted_encounter", "context_label": "Conversa ou encontro indesejado", "persona": "parceiro(a)", "situation": "Ligação simulada", "interaction_mode": "simulated_call", "text": "Oi, amor! Está podendo falar?\n\n(pausa)\n\nQueria combinar uma coisa com você.\n\n(pausa)\n\nTudo bem, depois conversamos. Me manda uma mensagem quando puder.", "variables": []},
    {"id": "15", "context": "unwanted_encounter", "context_label": "Conversa ou encontro indesejado", "persona": "familiar", "situation": "Ligação simulada", "interaction_mode": "simulated_call", "text": "Oi! Tudo bem por aí?\n\n(pausa)\n\nEstava precisando falar com você rapidinho.\n\n(pausa)\n\nAh, sem problema. Me retorna quando puder, tá?", "variables": []},
    {"id": "16", "context": "unwanted_encounter", "context_label": "Conversa ou encontro indesejado", "persona": "responsável", "situation": "Ligação simulada", "interaction_mode": "simulated_call", "text": "Oi! Está tudo bem?\n\n(pausa)\n\nQueria confirmar uma informação com você.\n\n(pausa)\n\nCerto, depois conversamos. Fica bem!", "variables": []},
)


def list_presets() -> list[dict[str, Any]]:
    """Return copies so callers cannot mutate the reviewed catalog."""
    return [dict(item, variables=[dict(v) for v in item["variables"]]) for item in _PRESETS]


def get_preset(preset_id: str) -> dict[str, Any] | None:
    for preset in _PRESETS:
        if preset["id"] == preset_id:
            return dict(preset, variables=[dict(v) for v in preset["variables"]])
    return None


def render_text(preset: dict[str, Any], variables: dict[str, str]) -> str:
    allowed = {item["name"] for item in preset["variables"]}
    if set(variables) - allowed:
        raise ValueError("Variável não permitida para este preset.")
    text = preset["text"]
    for name in allowed:
        value = variables.get(name, "").strip()
        if not value or not re.fullmatch(r"[\wÀ-ÿ][\wÀ-ÿ .,'’()/\-]{0,99}", value):
            raise ValueError("Informe um ponto de referência válido e confirmado.")
        text = text.replace("{{" + name + "}}", value)
    if "{{" in text or "}}" in text:
        raise ValueError("Há variável obrigatória não preenchida.")
    return text
