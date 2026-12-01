"""Grava o esquema OpenAPI da API em docs/openapi.json (para gerar tipos e clientes no front).

Uso, na pasta api/: python -m app.export_openapi
"""
import json
from pathlib import Path

from .main import app

path = Path(__file__).resolve().parents[2] / "docs" / "openapi.json"
path.write_text(json.dumps(app.openapi(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"gravado {path}")
