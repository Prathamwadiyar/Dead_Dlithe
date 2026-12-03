from app.config import settings

DEEP_REASONING_KEYWORDS = {
    "architecture",
    "flow",
    "end-to-end",
    "cross-layer",
    "bug",
    "investigate",
    "why",
    "dependency",
    "dependencies",
    "circular",
    "database",
    "authentication",
    "security",
    "refactor",
}


def select_model(query: str, requested_mode: str = "auto", context_chunks_count: int = 0) -> tuple[str, str]:
    """
    Routes between NVIDIA Nemotron 3.5 Lightning and Nemotron 3 Ultra.
    Returns (model_id, routing_reason).
    """
    if requested_mode == "lightning":
        return settings.nemotron_lightning_model, "manual_lightning"
    if requested_mode == "ultra":
        return settings.nemotron_ultra_model, "manual_ultra"

    lower_q = query.lower()
    is_complex = (
        len(query) > 140
        or context_chunks_count >= 6
        or any(kw in lower_q for kw in DEEP_REASONING_KEYWORDS)
    )
    if is_complex:
        return settings.nemotron_ultra_model, "auto_ultra_complex_reasoning"
    return settings.nemotron_lightning_model, "auto_lightning_fast"
