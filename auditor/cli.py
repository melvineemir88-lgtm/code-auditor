"""CLI del auditor de código.

Uso:
    python -m auditor.cli --staged            # revisa git diff --staged
    python -m auditor.cli --diff cambios.diff # revisa un archivo de diff
    python -m auditor.cli --range main..HEAD  # revisa un rango de commits

Salida: Markdown (por defecto) o JSON con --json.
Código de salida 1 si hay findings >= umbral (--fail-on), útil para CI.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys

from . import client as client_mod
from . import review


def _get_diff(args: argparse.Namespace) -> str:
    if args.diff:
        with open(args.diff, encoding="utf-8") as f:
            return f.read()
    if args.staged:
        cmd = ["git", "diff", "--staged"]
    elif args.range:
        cmd = ["git", "diff", args.range]
    else:
        cmd = ["git", "diff", "HEAD"]
    return subprocess.check_output(cmd, text=True)


def main(argv: list[str] | None = None) -> int:
    # La salida incluye emojis de severidad; en consolas Windows (cp1252)
    # imprimir Unicode crashea. Forzamos UTF-8 en stdout/stderr.
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure:
            reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Auditor de código con Claude Opus 4.8")
    src = parser.add_mutually_exclusive_group()
    src.add_argument("--diff", help="Ruta a un archivo .diff")
    src.add_argument("--staged", action="store_true", help="Revisar git diff --staged")
    src.add_argument("--range", help="Rango de commits, p.ej. main..HEAD")
    parser.add_argument("--json", action="store_true", help="Salida en JSON")
    parser.add_argument(
        "--fail-on",
        default="high",
        choices=["critical", "high", "medium", "low", "info"],
        help="Salir con código 1 si hay findings >= este nivel (default: high)",
    )
    args = parser.parse_args(argv)

    diff_text = _get_diff(args)
    if not diff_text.strip():
        print("No hay cambios que revisar.", file=sys.stderr)
        return 0

    client = client_mod.build_client()
    findings = client_mod.review_diff(client, diff_text)
    findings = review.sort_findings(findings)

    if args.json:
        print(json.dumps({"findings": findings}, ensure_ascii=False, indent=2))
    else:
        print(review.to_markdown(findings))

    return 1 if review.has_blocking(findings, args.fail_on) else 0


if __name__ == "__main__":
    raise SystemExit(main())
