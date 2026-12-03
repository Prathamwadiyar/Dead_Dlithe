import ipaddress
import re
import socket
from urllib.parse import urlparse


GITHUB_URL_PATTERN = re.compile(
    r"^https://github\.com/(?P<owner>[A-Za-z0-9_.-]+)/(?P<repo>[A-Za-z0-9_.-]+?)(?:\.git)?/?$"
)
SHORTHAND_PATTERN = re.compile(r"^(?P<owner>[A-Za-z0-9_.-]+)/(?P<repo>[A-Za-z0-9_.-]+)$")
BRANCH_PATTERN = re.compile(r"^[A-Za-z0-9._/\-]+$")


class RepositoryValidationError(ValueError):
    pass


def validate_and_parse_github_url(raw_url: str) -> tuple[str, str, str]:
    """
    Validates a GitHub repository URL or owner/repo shorthand.
    Enforces HTTPS GitHub host to prevent SSRF against internal/private networks.
    Returns (owner, repo, canonical_https_url).
    """
    value = raw_url.strip()
    if not value:
        raise RepositoryValidationError("Repository URL cannot be empty.")

    shorthand = SHORTHAND_PATTERN.match(value)
    if shorthand:
        owner = shorthand.group("owner")
        repo = shorthand.group("repo")
        return owner, repo, f"https://github.com/{owner}/{repo}"

    parsed = urlparse(value)
    if parsed.scheme != "https":
        raise RepositoryValidationError("Only HTTPS GitHub URLs are permitted.")

    hostname = (parsed.hostname or "").lower()
    if hostname not in {"github.com", "www.github.com"}:
        raise RepositoryValidationError("Only github.com repositories are supported.")

    # SSRF defense: ensure github.com does not resolve to private/loopback IP
    try:
        resolved_ip = socket.gethostbyname(hostname)
        ip_obj = ipaddress.ip_address(resolved_ip)
        if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local or ip_obj.is_reserved:
            raise RepositoryValidationError("Target host resolves to a restricted network address.")
    except socket.gaierror:
        # Offline/sandboxed test environments may not have DNS; URL host allowlist still holds
        pass

    match = GITHUB_URL_PATTERN.match(f"https://github.com{parsed.path}")
    if not match:
        raise RepositoryValidationError(
            "Invalid GitHub repository URL. Expected format: https://github.com/owner/repo"
        )

    owner = match.group("owner")
    repo = match.group("repo")
    return owner, repo, f"https://github.com/{owner}/{repo}"


def validate_branch_name(branch: str | None) -> str | None:
    if branch is None:
        return None
    cleaned = branch.strip()
    if not cleaned:
        return None
    if ".." in cleaned or cleaned.startswith("-") or not BRANCH_PATTERN.match(cleaned):
        raise RepositoryValidationError("Invalid branch name.")
    return cleaned
