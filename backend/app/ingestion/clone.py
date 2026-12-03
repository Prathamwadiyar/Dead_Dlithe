import os
import subprocess
from pathlib import Path
from app.config import settings


class GitCloneError(RuntimeError):
    pass


def clone_github_repository(
    canonical_url: str,
    dest_dir: Path,
    branch: str | None = None,
    token: str | None = None,
) -> tuple[str | None, str | None, str | None]:
    """
    Clones a GitHub repository without shell interpolation.
    Returns (latest_commit_hash, commit_author, commit_message).
    """
    clone_url = canonical_url
    effective_token = token or settings.github_default_token
    if effective_token:
        clone_url = canonical_url.replace("https://", f"https://x-access-token:{effective_token}@", 1)

    cmd = ["git", "clone", "--depth", "1"]
    if branch:
        cmd.extend(["--branch", branch])
    cmd.extend([clone_url, str(dest_dir)])

    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=settings.git_clone_timeout_seconds,
            env=env,
            shell=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise GitCloneError("Git clone timed out.") from exc

    if result.returncode != 0:
        # Sanitize any token from stderr before raising
        err = result.stderr.replace(effective_token, "***") if effective_token else result.stderr
        raise GitCloneError(f"Failed to clone repository: {err.strip() or 'Unknown git error'}")

    # Extract latest commit metadata
    log_res = subprocess.run(
        ["git", "-C", str(dest_dir), "log", "-1", "--pretty=format:%H%n%an%n%s"],
        capture_output=True,
        text=True,
        timeout=15,
        shell=False,
    )
    if log_res.returncode == 0 and log_res.stdout:
        lines = log_res.stdout.splitlines()
        commit_hash = lines[0] if len(lines) > 0 else None
        author = lines[1] if len(lines) > 1 else None
        message = lines[2] if len(lines) > 2 else None
        return commit_hash, author, message

    return None, None, None
