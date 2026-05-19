"""
UI Schema - Defines what forms to render in the frontend.
Frontend reads these schemas and auto-generates input forms.
"""
import yaml
from pathlib import Path
from typing import Optional

UI_SCHEMA_DIR = Path("config") / "ui-schema"


def load_ui_schema(schema_id: str) -> Optional[dict]:
    path = UI_SCHEMA_DIR / f"{schema_id}.yaml"
    if path.exists():
        with open(path) as f:
            return yaml.safe_load(f)
    return None


def list_ui_schemas() -> list:
    schemas = []
    if UI_SCHEMA_DIR.exists():
        for f in sorted(UI_SCHEMA_DIR.glob("*.yaml")):
            with open(f) as fh:
                data = yaml.safe_load(fh) or {}
            schemas.append({
                "id": f.stem,
                "name": data.get("name", f.stem),
                "category": data.get("category", "general"),
                "icon": data.get("icon", ""),
            })
    return schemas
