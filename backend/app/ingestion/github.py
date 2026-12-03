from dataclasses import dataclass
import httpx
from app.config import settings


class GitHubAPIError(RuntimeError):
    pass


@dataclass
class GitHubRepoMetadata:
    name: str
    owner: str
    full_name: str
    description: str | None
    default_branch: str
    branches: list[str]


async def fetch_github_metadata(
    owner: str,
    repo: str,
    token: str | None = None,
) -> GitHubRepoMetadata:
    effective_token = token or settings.github_default_token
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "ATLAS-Ingestion-Engine",
    }
    if effective_token:
        headers["Authorization"] = f"Bearer {effective_token}"

    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(f"https://api.github.com/repos/{owner}/{repo}", headers=headers)
        if resp.status_code == 404:
            raise GitHubAPIError("Repository not found or is private without valid credentials.")
        if resp.status_code in (401, 403):
            raise GitHubAPIError("GitHub authentication failed or rate limit exceeded.")
        if resp.status_code >= 400:
            raise GitHubAPIError(f"GitHub API error ({resp.status_code}).")

        data = resp.json()
        default_branch = data.get("default_branch") or "main"

        branches_resp = await client.get(
            f"https://api.github.com/repos/{owner}/{repo}/branches?per_page=30",
            headers=headers,
        )
        branches: list[str] = [default_branch]
        if branches_resp.status_code == 200:
            branches = [b["name"] for b in branches_resp.json() if "name" in b] or [default_branch]

        return GitHubRepoMetadata(
            name=data.get("name", repo),
            owner=data.get("owner", {}).get("login", owner),
            full_name=data.get("full_name", f"{owner}/{repo}"),
            description=data.get("description"),
            default_branch=default_branch,
            branches=branches,
        )
