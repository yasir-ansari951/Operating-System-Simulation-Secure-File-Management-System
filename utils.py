"""Shared safety, filesystem, and formatting utilities."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Iterable, Iterator, Optional, Sequence, Set

from config import (
    ACTIVITY_LOG_PATH,
    DEFAULT_SANDBOX_DIR,
    ENCRYPTED_EXTENSION,
    LOG_DIR,
    RANSOM_NOTE_NAME,
    REPORTS_DIR,
    SANDBOX_CONFIG_PATH,
    SUPPORTED_EXTENSIONS,
    VAULT_DIR,
)


class SandboxViolation(ValueError):
    """Raised when an operation attempts to leave the sandbox."""


def ensure_app_directories() -> None:
    """Create expected application directories inside the project folder."""
    for directory in (LOG_DIR, VAULT_DIR, REPORTS_DIR, DEFAULT_SANDBOX_DIR):
        directory.mkdir(parents=True, exist_ok=True)
    ACTIVITY_LOG_PATH.touch(exist_ok=True)


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def human_timestamp() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def normalize_sandbox(path: str | Path) -> Path:
    """Return a resolved sandbox path and create it if it does not exist."""
    sandbox = Path(path).expanduser().resolve()
    sandbox.mkdir(parents=True, exist_ok=True)
    if sandbox.is_file():
        raise SandboxViolation("Sandbox path must be a directory")
    return sandbox


def is_relative_to(child: Path, parent: Path) -> bool:
    """Compatibility helper for Path.is_relative_to."""
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def validate_sandbox_path(sandbox: str | Path, candidate: str | Path, *, must_exist: bool = False) -> Path:
    """Validate that *candidate* is inside *sandbox* after resolving symlinks.

    All file-modifying code must call this function before reading, writing,
    renaming, or deleting files. Symlinked files are intentionally skipped by
    the iterator below; this function is an additional defense against path
    traversal and accidental operations outside the sandbox.
    """
    sandbox_path = Path(sandbox).expanduser().resolve()
    candidate_path = Path(candidate).expanduser()
    if must_exist:
        candidate_resolved = candidate_path.resolve(strict=True)
    else:
        # Resolve the parent strictly where possible, while allowing a new file
        # name that does not exist yet.
        parent = candidate_path.parent.resolve(strict=True)
        candidate_resolved = parent / candidate_path.name

    if not is_relative_to(candidate_resolved, sandbox_path):
        raise SandboxViolation(f"Blocked path outside sandbox: {candidate_path}")
    return candidate_resolved


def save_sandbox_path(path: str | Path) -> Path:
    sandbox = normalize_sandbox(path)
    atomic_write_text(SANDBOX_CONFIG_PATH, json.dumps({"sandbox": str(sandbox)}, indent=2))
    return sandbox


def load_sandbox_path() -> Path:
    if SANDBOX_CONFIG_PATH.exists():
        try:
            data = json.loads(SANDBOX_CONFIG_PATH.read_text(encoding="utf-8"))
            sandbox = data.get("sandbox")
            if sandbox:
                return normalize_sandbox(sandbox)
        except Exception:
            pass
    return normalize_sandbox(DEFAULT_SANDBOX_DIR)


def atomic_write_bytes(path: str | Path, data: bytes) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(delete=False, dir=str(path.parent)) as tmp:
        tmp.write(data)
        tmp_name = tmp.name
    os.replace(tmp_name, path)


def atomic_write_text(path: str | Path, text: str, encoding: str = "utf-8") -> None:
    atomic_write_bytes(path, text.encode(encoding))


def sha256_file(path: str | Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def normalize_extensions(extensions: Optional[Iterable[str]]) -> Set[str]:
    normalized: Set[str] = set()
    if not extensions:
        return normalized
    for ext in extensions:
        if not ext:
            continue
        ext = ext.strip().lower()
        if not ext:
            continue
        if not ext.startswith("."):
            ext = "." + ext
        normalized.add(ext)
    return normalized


def is_supported_plain_file(path: Path) -> bool:
    name = path.name
    if name == RANSOM_NOTE_NAME:
        return False
    if name.endswith(ENCRYPTED_EXTENSION):
        return False
    return path.suffix.lower() in SUPPORTED_EXTENSIONS


def iter_sandbox_files(
    sandbox: str | Path,
    *,
    filter_mode: str = "all",
    selected_extensions: Optional[Sequence[str]] = None,
    exclude_extensions: Optional[Sequence[str]] = None,
) -> Iterator[Path]:
    """Yield supported files inside the sandbox only.

    Safety properties:
    - os.walk(..., followlinks=False) avoids following symlink directories.
    - symlink files are skipped.
    - every yielded path is resolved and validated against the sandbox root.
    - only supported safe demonstration extensions are yielded.
    """
    sandbox_path = normalize_sandbox(sandbox)
    selected = normalize_extensions(selected_extensions)
    excluded = normalize_extensions(exclude_extensions)
    filter_mode = (filter_mode or "all").lower()

    for root, dirs, files in os.walk(sandbox_path, topdown=True, followlinks=False):
        root_path = Path(root)
        # Drop symlink dirs and common hidden/cache folders from traversal.
        dirs[:] = [d for d in dirs if not (root_path / d).is_symlink() and not d.startswith(".")]

        for filename in files:
            file_path = root_path / filename
            try:
                if file_path.is_symlink() or not file_path.is_file():
                    continue
                resolved = validate_sandbox_path(sandbox_path, file_path, must_exist=True)
            except Exception:
                continue

            if not is_supported_plain_file(resolved):
                continue

            ext = resolved.suffix.lower()
            if filter_mode == "include" and selected and ext not in selected:
                continue
            if filter_mode == "exclude" and excluded and ext in excluded:
                continue
            yield resolved


def iter_encrypted_files(sandbox: str | Path) -> Iterator[Path]:
    sandbox_path = normalize_sandbox(sandbox)
    for root, dirs, files in os.walk(sandbox_path, topdown=True, followlinks=False):
        root_path = Path(root)
        dirs[:] = [d for d in dirs if not (root_path / d).is_symlink() and not d.startswith(".")]
        for filename in files:
            if not filename.endswith(ENCRYPTED_EXTENSION):
                continue
            file_path = root_path / filename
            try:
                if file_path.is_symlink() or not file_path.is_file():
                    continue
                yield validate_sandbox_path(sandbox_path, file_path, must_exist=True)
            except Exception:
                continue


def sandbox_relative(sandbox: str | Path, path: str | Path) -> str:
    return str(validate_sandbox_path(sandbox, path, must_exist=True).relative_to(Path(sandbox).resolve()))


def get_total_supported_files(sandbox: str | Path) -> int:
    return sum(1 for _ in iter_sandbox_files(sandbox))


def get_total_encrypted_files(sandbox: str | Path) -> int:
    return sum(1 for _ in iter_encrypted_files(sandbox))


def readable_size(num_bytes: int) -> str:
    units = ["B", "KB", "MB", "GB", "TB"]
    size = float(num_bytes)
    for unit in units:
        if size < 1024 or unit == units[-1]:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{num_bytes} B"


def format_duration(seconds: float | int | None) -> str:
    if seconds is None:
        return "0.00s"
    return f"{float(seconds):.2f}s"


def unique_path(path: Path) -> Path:
    """Return a non-existing path by appending a numeric suffix if needed."""
    if not path.exists():
        return path
    stem = path.stem
    suffix = path.suffix
    parent = path.parent
    counter = 1
    while True:
        candidate = parent / f"{stem}_{counter}{suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


def copy_file(src: str | Path, dest: str | Path) -> Path:
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    return Path(shutil.copy2(src, dest))
