from urllib.parse import urlencode
import httpx
from fastapi import APIRouter, Cookie, HTTPException, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

from app.config import settings

router = APIRouter(prefix="/api/auth/github", tags=["github-auth"])

COOKIE_NAME = "atlas_gh_token"


class FirebaseGithubSessionRequest(BaseModel):
    access_token: str


@router.post("/session")
def create_github_session(payload: FirebaseGithubSessionRequest, response: Response):
    if not payload.access_token.strip():
        raise HTTPException(status_code=400, detail="Missing GitHub access token.")
    response.set_cookie(
        key=COOKIE_NAME,
        value=payload.access_token.strip(),
        httponly=True,
        samesite="lax",
        max_age=60 * 60 * 24 * 7,
    )
    return {"status": "authenticated"}


@router.get("/login")
def github_login():
    if not settings.github_client_id or not settings.github_client_secret:
        raise HTTPException(
            status_code=400,
            detail="GitHub OAuth is not configured. Set GITHUB_CLIENT_ID and GITHUB_CLIENT_SECRET in backend/.env.",
        )

    params = urlencode(
        {
            "client_id": settings.github_client_id,
            "redirect_uri": settings.github_redirect_uri,
            "scope": "repo read:user",
        }
    )
    return RedirectResponse(url=f"https://github.com/login/oauth/authorize?{params}")


@router.get("/callback")
async def github_callback(code: str | None = None, error: str | None = None):
    if error or not code:
        return RedirectResponse(url=f"{settings.frontend_url}/app?auth_error={error or 'missing_code'}")

    if not settings.github_client_id or not settings.github_client_secret:
        return RedirectResponse(url=f"{settings.frontend_url}/app?auth_error=oauth_not_configured")

    async with httpx.AsyncClient(timeout=15.0) as client:
        token_resp = await client.post(
            "https://github.com/login/oauth/access_token",
            headers={"Accept": "application/json"},
            data={
                "client_id": settings.github_client_id,
                "client_secret": settings.github_client_secret,
                "code": code,
                "redirect_uri": settings.github_redirect_uri,
            },
        )
        token_data = token_resp.json()
        access_token = token_data.get("access_token")
        if not access_token:
            return RedirectResponse(url=f"{settings.frontend_url}/app?auth_error=token_exchange_failed")

    redirect = RedirectResponse(url=f"{settings.frontend_url}/app")
    redirect.set_cookie(
        key=COOKIE_NAME,
        value=access_token,
        httponly=True,
        samesite="lax",
        max_age=60 * 60 * 24 * 7,
    )
    return redirect


@router.get("/me")
async def github_me(atlas_gh_token: str | None = Cookie(default=None)):
    if not atlas_gh_token:
        return {"authenticated": False, "user": None}

    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            "https://api.github.com/user",
            headers={
                "Authorization": f"Bearer {atlas_gh_token}",
                "Accept": "application/vnd.github+json",
                "User-Agent": "ATLAS-Platform",
            },
        )
        if resp.status_code != 200:
            return {"authenticated": False, "user": None}
        data = resp.json()
        return {
            "authenticated": True,
            "user": {
                "login": data.get("login"),
                "name": data.get("name"),
                "avatar_url": data.get("avatar_url"),
            },
        }


@router.get("/repos")
async def github_user_repos(atlas_gh_token: str | None = Cookie(default=None)):
    if not atlas_gh_token:
        raise HTTPException(status_code=401, detail="Not authenticated with GitHub.")

    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(
            "https://api.github.com/user/repos?sort=updated&per_page=100&affiliation=owner,collaborator,organization_member",
            headers={
                "Authorization": f"Bearer {atlas_gh_token}",
                "Accept": "application/vnd.github+json",
                "User-Agent": "ATLAS-Platform",
            },
        )
        if resp.status_code != 200:
            raise HTTPException(status_code=resp.status_code, detail="Failed to fetch GitHub repositories.")

        repos = resp.json()
        return {
            "repositories": [
                {
                    "id": r["id"],
                    "name": r["name"],
                    "full_name": r["full_name"],
                    "html_url": r["html_url"],
                    "default_branch": r.get("default_branch") or "main",
                    "language": r.get("language") or "Mixed",
                    "private": r.get("private", False),
                }
                for r in repos
            ]
        }


@router.post("/logout")
def github_logout(response: Response):
    response.delete_cookie(key=COOKIE_NAME)
    return {"status": "logged_out"}
