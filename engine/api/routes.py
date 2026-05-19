"""
Generic API - All integrations go through the same endpoints.
The workflow config determines what actually happens.
"""
from fastapi import APIRouter, Request, Response, HTTPException
from engine.core.workflow import run_workflow, list_workflows
from engine.core.executor import execute_login, download_binary, get_cli_path, BIN_DIR, KUBECONFIG_PATH
from engine.core.session import create_session, get_session_info, delete_session, list_active_sessions
from engine.core.storage import get_state, set_state, list_jobs, get_job
from engine.core.ui_schema import load_ui_schema, list_ui_schemas
from pathlib import Path

router = APIRouter(prefix="/api")


def _sid(request: Request) -> str:
    return getattr(request.state, "session_id", None)


# --- Workflow Execution ---

@router.get("/workflows")
async def get_workflows():
    """List all available workflows."""
    return {"workflows": list_workflows()}


@router.post("/workflows/{workflow_id}/execute")
async def execute_workflow(workflow_id: str, request: Request):
    """Execute a workflow with user input."""
    session_id = _sid(request)
    if not session_id or not get_session_info(session_id):
        raise HTTPException(status_code=401, detail="Not logged in. Please login first.")
    data = await request.json()
    result = await run_workflow(workflow_id, data, session_id=session_id)
    return result


# --- UI Schema ---

@router.get("/ui-schemas")
async def get_ui_schemas():
    """List all UI schemas (for auto-generating forms)."""
    return {"schemas": list_ui_schemas()}


@router.get("/ui-schemas/{schema_id}")
async def get_ui_schema(schema_id: str):
    """Get a specific UI schema."""
    schema = load_ui_schema(schema_id)
    if not schema:
        raise HTTPException(status_code=404, detail="Schema not found")
    return schema


# --- Setup ---

@router.get("/setup/status")
async def setup_status(request: Request):
    state = get_state("setup") or {}
    state["beamctl_exists"] = Path(get_cli_path("beamctl")).exists()
    state["bamctl_exists"] = Path(get_cli_path("bamctl")).exists()
    state["kubeconfig_exists"] = Path(KUBECONFIG_PATH).exists()
    session_id = _sid(request)
    if session_id:
        info = get_session_info(session_id)
        state["logged_in"] = info is not None
        state["username"] = info.get("username") if info else None
    else:
        state["logged_in"] = False
    return state


@router.post("/setup/initialize")
async def initialize(request: Request):
    """One-time cluster setup: download CLIs, save kubeconfig."""
    data = await request.json()
    oam = data["oam_site_domain_name"]
    beam_fqdn = data.get("beam_cli_fqdn") or f"eric-bss-beam-cli.{oam}"
    bam_fqdn = data.get("bam_cli_fqdn") or f"eric-bss-bam-cli.{oam}"

    results = {}
    j1 = await download_binary(f"https://{beam_fqdn}/images/linux/beamctl", str(BIN_DIR / "beamctl"))
    results["beamctl"] = j1.status
    j2 = await download_binary(f"https://{bam_fqdn}/images/linux/bamctl", str(BIN_DIR / "bamctl"))
    results["bamctl"] = j2.status

    if data.get("kubeconfig_content"):
        Path(KUBECONFIG_PATH).write_text(data["kubeconfig_content"])
        results["kubeconfig"] = "saved"

    set_state("setup", {
        "oam_site_domain_name": oam,
        "beam_cli_fqdn": beam_fqdn,
        "bam_cli_fqdn": bam_fqdn,
        "iam_fqdn": data.get("iam_fqdn") or f"eric-sec-access-mgmt.{oam}",
        "namespace": data.get("namespace") or "caf",
        "setup_complete": True,
    })
    return {"status": "success", "results": results}


@router.post("/setup/login")
async def login(request: Request, response: Response):
    """Per-user login: creates session, logs in both CLIs."""
    data = await request.json()
    username = data["username"]
    password = data["password"]

    setup = get_state("setup")
    if not setup or not setup.get("setup_complete"):
        raise HTTPException(status_code=400, detail="Cluster setup not complete")

    iam_fqdn = setup.get("iam_fqdn", "")
    iam_url = data.get("iam_url") or f"https://{iam_fqdn}/auth/realms/master/protocol/openid-connect/token"

    session_id = create_session(username)

    beam_job = await execute_login("beamctl", username, password, iam_url, session_id)
    bam_job = await execute_login("bamctl", username, password, iam_url, session_id)

    if beam_job.status != "success":
        delete_session(session_id)
        return {"status": "failed", "error": beam_job.stderr}

    response.set_cookie(key="session_id", value=session_id, httponly=False, samesite="lax", max_age=86400)
    return {"status": "success", "session_id": session_id, "username": username}


@router.post("/setup/logout")
async def logout(request: Request, response: Response):
    session_id = _sid(request)
    if session_id:
        delete_session(session_id)
        response.delete_cookie("session_id")
    return {"status": "success"}


# --- Jobs ---

@router.get("/jobs")
async def get_jobs(limit: int = 50):
    return {"jobs": list_jobs(limit)}


@router.get("/jobs/{job_id}")
async def get_job_detail(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return {"job": job}


# --- Config Management (hot-reload) ---

@router.post("/admin/reload")
async def reload_config():
    """Reload all config files without restart."""
    from engine.core.executor import reload_commands
    from engine.core.template_engine import reload_templates
    from engine.core.validator import reload_validations
    reload_commands()
    reload_templates()
    reload_validations()
    return {"status": "success", "message": "All configs reloaded"}
