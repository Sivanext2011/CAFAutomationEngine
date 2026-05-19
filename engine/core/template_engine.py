"""
Template Engine - Transforms user input into CLI JSON payloads.
Templates are defined in config/templates/*.yaml
"""
import yaml
import json
import copy
from pathlib import Path
from typing import Any

TEMPLATES_DIR = Path("config") / "templates"

_templates_cache = {}


def _load_template(name: str) -> dict:
    if name not in _templates_cache:
        path = TEMPLATES_DIR / f"{name}.yaml"
        if path.exists():
            with open(path) as f:
                _templates_cache[name] = yaml.safe_load(f) or {}
        else:
            _templates_cache[name] = {}
    return _templates_cache[name]


def reload_templates():
    """Force reload all templates."""
    global _templates_cache
    _templates_cache = {}


def render_template(template_name: str, data: dict) -> Any:
    """Render a named template with data."""
    tmpl = _load_template(template_name)
    if not tmpl:
        return data
    return _apply_template(tmpl, data)


def transform_payload(template_name: str, input_data: Any) -> Any:
    """Transform input data using a template definition."""
    tmpl = _load_template(template_name)
    if not tmpl:
        return input_data

    transform_type = tmpl.get("type", "map")

    if transform_type == "map":
        return _transform_map(tmpl, input_data)
    elif transform_type == "loop":
        return _transform_loop(tmpl, input_data)
    elif transform_type == "group":
        return _transform_group(tmpl, input_data)
    return input_data


def _transform_map(tmpl: dict, data: dict) -> dict:
    """Map input fields to output fields."""
    mapping = tmpl.get("mapping", {})
    result = {}
    for out_key, source in mapping.items():
        if isinstance(source, str):
            if source.startswith("$"):
                # Direct reference: $fieldName
                field = source[1:]
                result[out_key] = _get_nested(data, field)
            elif source.startswith("="):
                # Literal value
                result[out_key] = source[1:]
            else:
                result[out_key] = source
        elif isinstance(source, dict):
            # Nested transform
            result[out_key] = _transform_map({"mapping": source}, data)
        else:
            result[out_key] = source

    # Include defaults
    defaults = tmpl.get("defaults", {})
    for k, v in defaults.items():
        if k not in result or result[k] is None:
            result[k] = v

    return result


def _transform_loop(tmpl: dict, data: Any) -> list:
    """Loop over input items and transform each."""
    items = data if isinstance(data, list) else data.get(tmpl.get("items_key", "entries"), [])
    item_template = tmpl.get("item_template", {})
    results = []
    for item in items:
        if isinstance(item_template, dict) and "mapping" in item_template:
            results.append(_transform_map(item_template, item))
        else:
            results.append(item)
    return results


def _transform_group(tmpl: dict, data: list) -> dict:
    """Group list items by a key."""
    group_by = tmpl.get("group_by", "")
    groups = {}
    for item in data:
        key = item.get(group_by, "default")
        if key not in groups:
            groups[key] = []
        groups[key].append(item)
    return groups


def _get_nested(data: dict, path: str) -> Any:
    """Get nested value from dict using dot notation."""
    parts = path.split(".")
    obj = data
    for p in parts:
        if isinstance(obj, dict):
            obj = obj.get(p)
        elif isinstance(obj, list) and p.isdigit():
            obj = obj[int(p)] if int(p) < len(obj) else None
        else:
            return None
    return obj


def _apply_template(tmpl: dict, data: dict) -> Any:
    """Generic template application."""
    if "mapping" in tmpl:
        return _transform_map(tmpl, data)
    if "type" in tmpl:
        return transform_payload("", data)
    return data
