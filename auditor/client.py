"""Cliente Anthropic para el auditor. Usa Claude Opus 4.8 con adaptive thinking,
effort alto y structured outputs para garantizar findings en JSON válido."""

from __future__ import annotations

import anthropic

MODEL = "claude-opus-4-8"

# Esquema de salida: lista de findings. La API garantiza que la respuesta
# valida contra este esquema (structured outputs), así que no hay que parsear
# texto libre ni tolerar JSON mal formado.
FINDINGS_SCHEMA = {
    "type": "object",
    "properties": {
        "findings": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "file": {"type": "string", "description": "Ruta del archivo"},
                    "line": {"type": "integer", "description": "Línea aproximada (1-indexed)"},
                    "severity": {
                        "type": "string",
                        "enum": ["critical", "high", "medium", "low", "info"],
                    },
                    "category": {
                        "type": "string",
                        "description": "p.ej. security, correctness, performance, style",
                    },
                    "summary": {"type": "string", "description": "Una frase describiendo el problema"},
                    "detail": {"type": "string", "description": "Explicación y cómo dispararlo"},
                    "suggestion": {"type": "string", "description": "Arreglo propuesto"},
                },
                "required": ["file", "line", "severity", "category", "summary", "detail", "suggestion"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["findings"],
    "additionalProperties": False,
}

SYSTEM_PROMPT = """Eres un revisor de código senior. Analizas diffs en busca de bugs de \
correctitud, vulnerabilidades de seguridad y problemas serios de rendimiento.

Reporta cada problema que encuentres, incluyendo los de baja severidad y aquellos sobre \
los que tengas dudas: un paso posterior filtrará por importancia. Tu objetivo aquí es \
cobertura, no filtrar. Para cada finding indica confianza mediante la severidad y da un \
arreglo concreto.

Ignora cuestiones de puro estilo o naming salvo que afecten la correctitud. No inventes \
líneas ni archivos que no estén en el diff."""


def build_client() -> anthropic.Anthropic:
    """Cliente por defecto: resuelve credenciales del entorno o del perfil `ant`."""
    return anthropic.Anthropic()


def review_diff(client: anthropic.Anthropic, diff_text: str) -> list[dict]:
    """Envía el diff a Opus 4.8 y devuelve la lista de findings (dicts)."""
    user_content = (
        "Revisa el siguiente diff de git y reporta los findings.\n\n"
        f"```diff\n{diff_text}\n```"
    )

    # Streaming: max_tokens alto puede tardar, streaming evita timeouts HTTP.
    with client.messages.stream(
        model=MODEL,
        max_tokens=32000,
        system=SYSTEM_PROMPT,
        thinking={"type": "adaptive"},
        output_config={
            "effort": "high",
            "format": {"type": "json_schema", "schema": FINDINGS_SCHEMA},
        },
        messages=[{"role": "user", "content": user_content}],
    ) as stream:
        response = stream.get_final_message()

    if response.stop_reason == "refusal":
        raise RuntimeError(
            f"El modelo rechazó la solicitud: "
            f"{response.stop_details.category if response.stop_details else 'desconocido'}"
        )

    # output_config.format garantiza que el primer bloque de texto es JSON válido.
    import json

    text = next((b.text for b in response.content if b.type == "text"), "")
    data = json.loads(text)
    return data.get("findings", [])
