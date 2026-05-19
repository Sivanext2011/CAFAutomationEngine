"""
Workflow Engine - Executes config-driven workflows.
Reads step definitions from YAML, runs them in order, handles conditions and data passing.
"""
import yaml
import json
import copy
import re
from pathlib import Path
from typing import Optional

from engine.core.executor import execute_cli, execute_script_tty
from engine.core.template_engine import render_template, transform_payload
from engine.core.validator import validate_input

CONFIG_DIR = Path("config")
WORKFLOWS_DIR = CONFIG_DIR / "workflows"


def load_yaml(path: Path) -> dict:
    with open(path) as f:
        return yaml.safe_load(f) or {}


def resolve_vars(value, context: dict):
    """Resolve {{variable}} placeholders in strings using context."""
    if isinstance(value, str):
        def replacer(m):
            key = m.group(1).strip()
            parts = key.split(".")
            obj = context
            for p in parts:
                if isinstance(obj, dict):
                    obj = obj.get(p, "")
                else:
                    return ""
            return str(obj) if obj is not None else ""
        return re.sub(r"\{\{(.+?)\}\}", replacer, value)
    elif isinstance(value, list):
        return [resolve_vars(v, context) for v in value]
    elif isinstance(value, dict):
        return {k: resolve_vars(v, context) for k, v in value.items()}
    return value


async def run_workflow(workflow_id: str, user_input: dict, session_id: Optional[str] = None) -> dict:
    """Load and execute a workflow by ID."""
    workflow_file = WORKFLOWS_DIR / f"{workflow_id}.yaml"
    if not workflow_file.exists():
        return {"status": "failed", "error": f"Workflow '{workflow_id}' not found"}

    workflow = load_yaml(workflow_file)
    steps = workflow.get("steps", [])
    context = {"input": user_input, "session_id": session_id, "results": {}}

    results = []
    for step in steps:
        step_id = step.get("id", "unknown")
        step_type = step.get("type", "execute")

        # Check condition
        condition = step.get("condition")
        if condition:
            resolved_cond = resolve_vars(condition, context)
            if resolved_cond.lower() in ("false", "0", "none", ""):
                results.append({"step": step_id, "status": "skipped", "reason": "condition not met"})
                continue

        # Resolve variables in step config
        resolved_step = resolve_vars(step, context)

        try:
            if step_type == "execute":
                result = await _run_execute_step(resolved_step, context, session_id)
            elif step_type == "transform":
                result = await _run_transform_step(resolved_step, context)
            elif step_type == "validate":
                result = await _run_validate_step(resolved_step, context)
            elif step_type == "loop":
                result = await _run_loop_step(resolved_step, context, session_id)
            elif step_type == "plugin":
                result = await _run_plugin_step(resolved_step, context)
            else:
                result = {"status": "failed", "error": f"Unknown step type: {step_type}"}

            results.append({"step": step_id, **result})
            context["results"][step_id] = result

            # Handle on_fail
            if result.get("status") == "failed" and step.get("on_fail") == "stop":
                break

        except Exception as e:
            results.append({"step": step_id, "status": "failed", "error": str(e)})
            if step.get("on_fail") == "stop":
                break

    overall_status = "failed" if any(r.get("status") == "failed" for r in results) else "success"
    return {"status": overall_status, "workflow": workflow_id, "steps": results}


async def _run_execute_step(step: dict, context: dict, session_id: Optional[str]) -> dict:
    """Execute a CLI command."""
    cli = step.get("cli", "beamctl")
    args = step.get("args", [])
    stdin_data = step.get("stdin")
    append_id = step.get("append_id")
    use_script_tty = step.get("use_script_tty", False)

    # Resolve stdin from context if it's a reference
    if stdin_data and isinstance(stdin_data, str) and stdin_data.startswith("{{"):
        resolved = resolve_vars(stdin_data, context)
        try:
            stdin_data = json.loads(resolved)
        except:
            stdin_data = resolved

    if append_id:
        args = args + [str(append_id)]

    if use_script_tty:
        job = await execute_script_tty(cli, args, session_id=session_id)
    else:
        job = await execute_cli(cli, args, stdin_json=stdin_data if isinstance(stdin_data, (dict, list)) else None, session_id=session_id)

    return {"status": job.status, "stdout": job.stdout, "stderr": job.stderr, "job_id": job.id}


async def _run_transform_step(step: dict, context: dict) -> dict:
    """Transform input data using a template."""
    template_name = step.get("template")
    input_data = resolve_vars(step.get("input", "{{input}}"), context)
    output_key = step.get("output", "transformed")

    if isinstance(input_data, str):
        try:
            input_data = json.loads(input_data)
        except:
            pass

    result = transform_payload(template_name, input_data)
    context["results"][output_key] = result
    context[output_key] = result
    return {"status": "success", "output_key": output_key, "count": len(result) if isinstance(result, list) else 1}


async def _run_validate_step(step: dict, context: dict) -> dict:
    """Validate input against rules."""
    rules_name = step.get("rules")
    input_data = resolve_vars(step.get("input", "{{input}}"), context)

    if isinstance(input_data, str):
        try:
            input_data = json.loads(input_data)
        except:
            pass

    errors = validate_input(rules_name, input_data)
    if errors:
        return {"status": "failed", "errors": errors}
    return {"status": "success"}


async def _run_loop_step(step: dict, context: dict, session_id: Optional[str]) -> dict:
    """Loop over items and execute a sub-step for each."""
    items_ref = step.get("items", "")
    items = resolve_vars(items_ref, context)
    if isinstance(items, str):
        try:
            items = json.loads(items)
        except:
            items = []

    sub_step = step.get("do", {})
    results = []
    for i, item in enumerate(items):
        ctx = {**context, "item": item, "index": i}
        resolved_sub = resolve_vars(sub_step, ctx)
        result = await _run_execute_step(resolved_sub, ctx, session_id)
        results.append(result)
        if result.get("status") == "failed" and step.get("on_fail") == "stop":
            break

    failed = sum(1 for r in results if r.get("status") == "failed")
    return {"status": "failed" if failed else "success", "total": len(results), "failed": failed}


def list_workflows() -> list:
    """List all available workflows."""
    workflows = []
    for f in WORKFLOWS_DIR.glob("*.yaml"):
        wf = load_yaml(f)
        workflows.append({
            "id": f.stem,
            "name": wf.get("name", f.stem),
            "description": wf.get("description", ""),
            "category": wf.get("category", "general"),
        })
    return workflows


async def _run_plugin_step(step: dict, context: dict) -> dict:
    """Execute a Python plugin function."""
    import importlib
    module_path = step.get("module", "")  # e.g., "engine.plugins.sdp_plugin"
    function_name = step.get("function", "")  # e.g., "build_sdp_config"
    input_ref = step.get("input", "{{input}}")
    output_key = step.get("output", "plugin_result")

    input_data = resolve_vars(input_ref, context)
    if isinstance(input_data, str):
        try:
            input_data = json.loads(input_data)
        except:
            pass

    try:
        mod = importlib.import_module(module_path)
        func = getattr(mod, function_name)
        # Support both sync and async functions
        import asyncio
        if asyncio.iscoroutinefunction(func):
            result = await func(input_data)
        else:
            result = func(input_data)

        context["results"][output_key] = result
        context[output_key] = result
        return {"status": "success", "output_key": output_key, "data": result}
    except Exception as e:
        return {"status": "failed", "error": str(e)}
