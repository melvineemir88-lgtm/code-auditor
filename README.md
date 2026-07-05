# code-auditor

Auditor de código automático con **Claude Opus 4.8**. Recibe un diff de git, lo
analiza en busca de bugs de correctitud, vulnerabilidades y problemas de
rendimiento, y devuelve _findings_ con severidad en JSON o Markdown.

Pensado para venderse como servicio: se integra como **GitHub Action** que
comenta cada Pull Request, o se usa desde la línea de comandos.

## Instalación

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...   # o copia .env.example a .env
```

## Uso (CLI)

```bash
# Revisar los cambios en staging
python -m auditor.cli --staged

# Revisar un rango de commits
python -m auditor.cli --range main..HEAD

# Revisar un archivo .diff concreto, salida JSON
python -m auditor.cli --diff cambios.diff --json

# Demo con el diff de ejemplo (bugs intencionados: SQL injection, MD5, saldo sin validar…)
python -m auditor.cli --diff examples/sample.diff
```

Código de salida `1` si aparece algún finding de severidad `>= --fail-on`
(por defecto `high`), lo que permite bloquear un merge en CI.

## Uso (GitHub Action)

1. Copia este repo (o solo `auditor/`, `requirements.txt` y
   `.github/workflows/audit.yml`) a tu proyecto.
2. En **Settings → Secrets and variables → Actions**, añade el secret
   `ANTHROPIC_API_KEY`.
3. Cada PR dispara la auditoría y publica un comentario con los findings.

## Severidades

`critical` · `high` · `medium` · `low` · `info` — ordenadas de más a menos grave
en toda la salida.

## Cómo se monetiza

- **SaaS por repo/mes**: el cliente instala la Action; tú alojas la API key y
  cobras una suscripción por número de repositorios conectados.
- **Pago por review**: tarifa por PR analizado, ideal para consultoras.
- **Plan self-hosted**: el cliente pone su propia `ANTHROPIC_API_KEY` y paga
  licencia; útil para empresas con requisitos de privacidad.

Integra [Stripe](https://stripe.com) para suscripciones y usa el conteo de
repos/PRs como métrica de facturación.

## Arquitectura

| Archivo | Responsabilidad |
|---|---|
| `auditor/client.py` | Cliente Anthropic (Opus 4.8, adaptive thinking, structured outputs) |
| `auditor/review.py` | Orden por severidad, formato Markdown, umbral de bloqueo |
| `auditor/cli.py` | Interfaz de línea de comandos y lectura del `git diff` |
| `.github/workflows/audit.yml` | Action que audita cada PR y comenta el resultado |
