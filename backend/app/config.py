from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "ATLAS AI Intelligence Engine"
    database_url: str = "sqlite:///./atlas_ingestion.db"
    storage_dir: Path = Path("./storage/repositories")
    temp_dir: Path = Path("./storage/tmp")
    vector_dir: Path = Path("./storage/vectors")
    fts_db_path: Path = Path("./storage/fts_index.db")

    # Security limits
    max_zip_size_bytes: int = 250 * 1024 * 1024  # 250 MB
    max_extracted_size_bytes: int = 1024 * 1024 * 1024  # 1 GB
    max_extracted_files: int = 50000
    max_file_read_bytes: int = 2 * 1024 * 1024  # 2 MB per source file
    git_clone_timeout_seconds: int = 180

    # Optional GitHub token
    github_default_token: str | None = None

    # GitHub OAuth
    github_client_id: str | None = None
    github_client_secret: str | None = None
    github_redirect_uri: str = "http://localhost:8000/api/auth/github/callback"
    frontend_url: str = "http://localhost:5173"

    # OpenRouter AI Infrastructure
    openrouter_api_key: str | None = None
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    nemotron_lightning_model: str = "nvidia/nemotron-3.5-lightning:free"
    nemotron_ultra_model: str = "nvidia/nemotron-3.5-super-vl:free"
    ai_request_timeout_seconds: int = 60

    # Ollama Local Embeddings
    ollama_base_url: str = "http://localhost:11434"
    ollama_embed_model: str = "nomic-embed-text"
    embedding_version: str = "v1"

    # CORS
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]


settings = Settings()
settings.storage_dir.mkdir(parents=True, exist_ok=True)
settings.temp_dir.mkdir(parents=True, exist_ok=True)
settings.vector_dir.mkdir(parents=True, exist_ok=True)
