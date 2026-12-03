import hashlib
from pathlib import Path
from app.config import settings


def is_binary_bytes(sample: bytes) -> bool:
    if not sample:
        return False
    if b"\x00" in sample:
        return True
    # Check ratio of non-text bytes
    text_chars = bytearray({7, 8, 9, 10, 12, 13, 27} | set(range(0x20, 0x100)) - {0x7F})
    non_text = sample.translate(None, text_chars)
    return len(non_text) / len(sample) > 0.30


def compute_file_metrics(file_path: Path) -> tuple[str, int, int, bool]:
    """
    Reads a file safely within size limits.
    Returns (sha256_hash, size_bytes, line_count, is_binary).
    """
    size_bytes = file_path.stat().st_size
    hasher = hashlib.sha256()
    line_count = 0
    is_binary = False

    with open(file_path, "rb") as f:
        first_chunk = f.read(8192)
        if is_binary_bytes(first_chunk):
            is_binary = True
        hasher.update(first_chunk)
        if not is_binary:
            line_count += first_chunk.count(b"\n")

        bytes_read = len(first_chunk)
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            hasher.update(chunk)
            bytes_read += len(chunk)
            if not is_binary and bytes_read <= settings.max_file_read_bytes:
                line_count += chunk.count(b"\n")

    if not is_binary and size_bytes > 0 and line_count == 0:
        line_count = 1

    return hasher.hexdigest(), size_bytes, line_count, is_binary
