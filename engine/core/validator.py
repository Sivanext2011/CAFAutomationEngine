"""
Validator - Validates user input against config-defined rules.
Rules are defined in config/validations/*.yaml
"""
import re
import yaml
from pathlib import Path
from typing import Any

VALIDATIONS_DIR = Path("config") / "validations"

_rules_cache = {}


def _load_rules(name: str) -> list:
    if name not in _rules_cache:
        path = VALIDATIONS_DIR / f"{name}.yaml"
        if path.exists():
            with open(path) as f:
                data = yaml.safe_load(f) or {}
                _rules_cache[name] = data.get("rules", [])
        else:
            _rules_cache[name] = []
    return _rules_cache[name]


def reload_validations():
    global _rules_cache
    _rules_cache = {}


def validate_input(rules_name: str, data: Any) -> list[str]:
    """Validate data against named rules. Returns list of error messages."""
    rules = _load_rules(rules_name)
    if not rules:
        return []

    errors = []
    items = data if isinstance(data, list) else [data]

    for i, item in enumerate(items):
        prefix = f"[{i}] " if isinstance(data, list) else ""
        for rule in rules:
            field = rule.get("field", "")
            value = item.get(field) if isinstance(item, dict) else None

            # Required check
            if rule.get("required") and not value:
                errors.append(f"{prefix}{field} is required")
                continue

            if value is None:
                continue

            # Type check
            expected_type = rule.get("type")
            if expected_type == "integer" and not isinstance(value, int):
                try:
                    int(value)
                except:
                    errors.append(f"{prefix}{field} must be an integer")

            # Pattern check
            pattern = rule.get("pattern")
            if pattern and isinstance(value, str):
                if not re.match(pattern, value):
                    errors.append(f"{prefix}{field} does not match pattern: {pattern}")

            # Min/Max
            min_val = rule.get("min")
            max_val = rule.get("max")
            if min_val is not None and isinstance(value, (int, float)) and value < min_val:
                errors.append(f"{prefix}{field} must be >= {min_val}")
            if max_val is not None and isinstance(value, (int, float)) and value > max_val:
                errors.append(f"{prefix}{field} must be <= {max_val}")

            # Enum check
            allowed = rule.get("enum")
            if allowed and value not in allowed:
                errors.append(f"{prefix}{field} must be one of: {allowed}")

            # Min items (for lists)
            min_items = rule.get("min_items")
            if min_items and isinstance(value, list) and len(value) < min_items:
                errors.append(f"{prefix}{field} must have at least {min_items} item(s)")

    return errors
