# ATLAS Security Architecture

- **Untrusted Input Boundary**: Repository code is never executed during ingestion, static analysis, AI reasoning, or learning.
- **ZIP Security**: `archive_security.py` enforces Zip Slip path-traversal protection, symlink rejection, corrupted archive detection, and file-count / uncompressed-size limits.
- **GitHub & SSRF Protection**: `repository_validation.py` enforces HTTPS `github.com` URLs, blocks private/loopback IP resolution, and sanitizes branch names. Git commands run with `shell=False` and token redaction.
- **AI & Prompt Injection Defense**: Repository code is isolated per `repository_id`, treated as untrusted data in system prompts, and all file/line citations are validated against indexed repository files.
- **Credentials**: `OPENROUTER_API_KEY` and `GITHUB_DEFAULT_TOKEN` remain strictly server-side.
