"""
CLI Executor - Runs beamctl/bamctl/kubectl commands.
Generic executor that doesn't know about specific integrations.
"""
import asyncio
import json
import os
import uuid
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Optional

import yaml

from engine.core.models import Job, JobStatus
from engine.core.storage import save_job
from engine.core.session import get_session_dir

BIN_DIR = Path(".") / "bin"
BIN_DIR.mkdir(parents=True, exist_ok=True)

CONFIG_DIR = Path("config")
KUBECONFIG_PATH = str(BIN_DIR / "kubeconfig")

_commands_cache = None


def _load_commands() -> dict:
    global _commands_cache
    if _commands_cache is None:
        with open(CONFIG_DIR / "commands.yaml") as f:
            _commands_cache = yaml.safe_load(f)
    return _commands_cache


def reload_commands():
    """Force reload commands from file (call after editing commands.yaml)."""
    global _commands_cache
    _commands_cache = None


def get_cli_path(cli: str) -> str:
    if cli == "bamctl":
        return str(BIN_DIR / "bamctl")
    if cli == "kubectl":
        return "kubectl"
    return str(BIN_DIR / "beamctl")


def _get_env(session_id: Optional[str] = None) -> dict:
    env = os.environ.copy()
    if Path(KUBECONFIG_PATH).exists():
        env["KUBECONFIG"] = str(Path(KUBECONFIG_PATH).resolve())
    if session_id:
        session_dir = get_session_dir(session_id)
        if session_dir:
            env["HOME"] = str(session_dir.resolve())
    return env


async def execute_cli(
    cli: str,
    args: list[str],
    stdin_json=None,
    session_id: Optional[str] = None,
    operation: str = "",
) -> Job:
    """Execute a CLI command and return a Job."""
    cli_path = get_cli_path(cli)
    full_command = [cli_path] + args

    job = Job(
        id=str(uuid.uuid4()),
        command=" ".join(full_command),
        status=JobStatus.RUNNING,
        operation=operation or " ".join(args[:2]),
    )
    save_job(job.dict())

    try:
        stdin_data = json.dumps(stdin_json).encode() if stdin_json else None
        env = _get_env(session_id)

        process = await asyncio.create_subprocess_exec(
            *full_command,
            stdin=asyncio.subprocess.PIPE if stdin_data else None,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=env,
        )

        if stdin_data:
            stdout, stderr = await process.communicate(input=stdin_data)
        else:
            stdout, stderr = await process.communicate()

        job.stdout = stdout.decode("utf-8", errors="replace")
        job.stderr = stderr.decode("utf-8", errors="replace")
        job.status = JobStatus.SUCCESS if process.returncode == 0 else JobStatus.FAILED
        job.completed_at = datetime.utcnow().isoformat()
    except Exception as e:
        job.status = JobStatus.FAILED
        job.stderr = str(e)
        job.completed_at = datetime.utcnow().isoformat()

    save_job(job.dict())
    return job


async def execute_login(cli: str, username: str, password: str, iam_url: str, session_id: Optional[str] = None) -> Job:
    """Execute login with temp password file and auto-accept cert trust."""
    cli_path = get_cli_path(cli)

    pass_file = tempfile.NamedTemporaryFile(mode="w", suffix=".pass", delete=False)
    pass_file.write(password)
    pass_file.close()

    full_command = [cli_path, "login", "-u", username, "-p", pass_file.name, "-t", iam_url]

    job = Job(
        id=str(uuid.uuid4()),
        command=f"{cli_path} login -u {username} -p *** -t {iam_url}",
        status=JobStatus.RUNNING,
        operation=f"login-{cli}",
    )
    save_job(job.dict())

    try:
        env = _get_env(session_id)
        process = await asyncio.create_subprocess_exec(
            *full_command,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=env,
        )
        stdout, stderr = await process.communicate(input=b"yes\n")
        job.stdout = stdout.decode("utf-8", errors="replace")
        job.stderr = stderr.decode("utf-8", errors="replace")
        job.status = JobStatus.SUCCESS if process.returncode == 0 else JobStatus.FAILED
        job.completed_at = datetime.utcnow().isoformat()
    except Exception as e:
        job.status = JobStatus.FAILED
        job.stderr = str(e)
        job.completed_at = datetime.utcnow().isoformat()
    finally:
        Path(pass_file.name).unlink(missing_ok=True)

    save_job(job.dict())
    return job


async def execute_script_tty(cli: str, args: list[str], session_id: Optional[str] = None) -> Job:
    """Execute command that requires TTY using script -qc."""
    cli_path = get_cli_path(cli)
    full_cmd = " ".join([cli_path] + args)
    exec_args = ["script", "-qc", full_cmd, "/dev/null"]

    job = Job(
        id=str(uuid.uuid4()),
        command=full_cmd,
        status=JobStatus.RUNNING,
        operation="script-exec",
    )
    save_job(job.dict())

    try:
        env = _get_env(session_id)
        process = await asyncio.create_subprocess_exec(
            *exec_args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=env,
        )
        stdout, stderr = await process.communicate()
        job.stdout = stdout.decode("utf-8", errors="replace")
        job.stderr = stderr.decode("utf-8", errors="replace")
        job.status = JobStatus.SUCCESS if process.returncode == 0 else JobStatus.FAILED
        job.completed_at = datetime.utcnow().isoformat()
    except Exception as e:
        job.status = JobStatus.FAILED
        job.stderr = str(e)
        job.completed_at = datetime.utcnow().isoformat()

    save_job(job.dict())
    return job


async def download_binary(url: str, target_path: str) -> Job:
    """Download a binary using curl."""
    args = ["curl", "-k", url, "-o", target_path]
    job = Job(
        id=str(uuid.uuid4()),
        command=" ".join(args),
        status=JobStatus.RUNNING,
        operation=f"download-{Path(target_path).name}",
    )
    save_job(job.dict())

    try:
        process = await asyncio.create_subprocess_exec(
            *args, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await process.communicate()
        job.stdout = stdout.decode("utf-8", errors="replace")
        job.stderr = stderr.decode("utf-8", errors="replace")

        if process.returncode == 0:
            await (await asyncio.create_subprocess_exec("chmod", "750", target_path)).wait()
            job.status = JobStatus.SUCCESS
        else:
            job.status = JobStatus.FAILED
        job.completed_at = datetime.utcnow().isoformat()
    except Exception as e:
        job.status = JobStatus.FAILED
        job.stderr = str(e)
        job.completed_at = datetime.utcnow().isoformat()

    save_job(job.dict())
    return job
