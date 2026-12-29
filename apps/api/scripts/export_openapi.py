"""Writes the API's OpenAPI schema to openapi.json. The web app makes its TypeScript types from it.

Run from apps/api:  uv run python -m scripts.export_openapi
"""

import json
from pathlib import Path

from app.main import app

OUT = Path(__file__).resolve().parent.parent / "openapi.json"

OUT.write_text(json.dumps(app.openapi(), indent=2) + "\n")
print(f"Wrote {OUT}")
