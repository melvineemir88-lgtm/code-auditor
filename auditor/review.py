"""Lógica de revisión: ordena findings por severidad y formatea salidas."""

from __future__ import annotations

_SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
_SEVERITY_EMOJI = {
    "critical": "🔴",
    "high": "🟠",
    "medium": "🟡",
    "low": "🔵",
    "info": "⚪",
}


def sort_findings(findings: list[dict]) -> list[dict]:
    """Ordena de más grave a menos grave."""
    return sorted(findings, key=lambda f: _SEVERITY_ORDER.get(f.get("severity", "info"), 5))


def to_markdown(findings: list[dict]) -> str:
    """Formatea los findings como comentario de PR en Markdown."""
    if not findings:
        return "## 🟢 Auditoría de código\n\nNo se encontraron problemas relevantes."

    lines = [f"## Auditoría de código — {len(findings)} finding(s)\n"]
    for f in sort_findings(findings):
        emoji = _SEVERITY_EMOJI.get(f.get("severity", "info"), "⚪")
        sev = f.get("severity", "info").upper()
        loc = f"`{f.get('file', '?')}:{f.get('line', '?')}`"
        lines.append(f"### {emoji} {sev} · {f.get('category', '')} — {loc}")
        lines.append(f"**{f.get('summary', '')}**\n")
        lines.append(f.get("detail", ""))
        if f.get("suggestion"):
            lines.append(f"\n**Sugerencia:** {f['suggestion']}")
        lines.append("")
    return "\n".join(lines)


def has_blocking(findings: list[dict], threshold: str = "high") -> bool:
    """True si hay findings iguales o más graves que el umbral (para fallar el CI)."""
    limit = _SEVERITY_ORDER.get(threshold, 1)
    return any(_SEVERITY_ORDER.get(f.get("severity", "info"), 5) <= limit for f in findings)
