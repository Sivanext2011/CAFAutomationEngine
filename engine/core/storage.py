import json
from pathlib import Path
from typing import Optional

DATA_DIR = Path("data")
JOBS_DIR = DATA_DIR / "jobs"
STATE_DIR = DATA_DIR / "state"

for d in [JOBS_DIR, STATE_DIR]:
    d.mkdir(parents=True, exist_ok=True)


def save_job(job_data: dict):
    path = JOBS_DIR / f"{job_data['id']}.json"
    path.write_text(json.dumps(job_data, indent=2))


def get_job(job_id: str) -> Optional[dict]:
    path = JOBS_DIR / f"{job_id}.json"
    if path.exists():
        return json.loads(path.read_text())
    return None


def list_jobs(limit: int = 50) -> list:
    files = sorted(JOBS_DIR.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)[:limit]
    return [json.loads(f.read_text()) for f in files]


def get_state(key: str) -> Optional[dict]:
    path = STATE_DIR / f"{key}.json"
    if path.exists():
        return json.loads(path.read_text())
    return None


def set_state(key: str, data: dict):
    path = STATE_DIR / f"{key}.json"
    path.write_text(json.dumps(data, indent=2))
