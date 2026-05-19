"""
Git Plugin - Push generated YAML to a Git repository.
"""
import asyncio
import tempfile
import shutil
import os


async def push_to_git(input_data: dict) -> dict:
    """Clone repo, write file, commit, push."""
    repo_url = input_data.get("repoUrl", "")
    branch = input_data.get("branch", "main")
    file_path = input_data.get("filePath", "")
    yaml_content = input_data.get("yamlContent", "")
    commit_msg = input_data.get("commitMessage", "feat: update config")
    username = input_data.get("username", "")
    token = input_data.get("token", "")

    if not repo_url or not yaml_content:
        return {"status": "failed", "error": "repoUrl and yamlContent required"}

    clone_url = repo_url
    if username and token and "://" in clone_url:
        proto, rest = clone_url.split("://", 1)
        clone_url = f"{proto}://{username}:{token}@{rest}"

    tmp_dir = tempfile.mkdtemp()
    try:
        # Clone
        proc = await asyncio.create_subprocess_exec(
            "git", "clone", "--branch", branch, "--depth", "1", clone_url, tmp_dir,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await proc.communicate()
        if proc.returncode != 0:
            return {"status": "failed", "error": f"Clone failed: {stderr.decode()}"}

        # Write file
        full_path = os.path.join(tmp_dir, file_path)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, "w") as f:
            f.write(yaml_content)

        # Add, commit, push
        for cmd in [
            ["git", "-C", tmp_dir, "add", file_path],
            ["git", "-C", tmp_dir, "commit", "-m", commit_msg],
            ["git", "-C", tmp_dir, "push"],
        ]:
            p = await asyncio.create_subprocess_exec(*cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
            _, err = await p.communicate()
            if p.returncode != 0:
                return {"status": "failed", "error": err.decode()}

        return {"status": "success", "message": f"Pushed to {repo_url} ({branch}:{file_path})"}
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
