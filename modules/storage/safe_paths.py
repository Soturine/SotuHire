"""Explicit filesystem trust boundaries for server-managed local stores."""

from __future__ import annotations

import re
from pathlib import Path, PurePosixPath

_EXTENDED_DRIVE = re.compile(r"^\\\\\?\\(?=[A-Za-z]:\\)")
_EXTENDED_SHARE = "\\\\?\\UNC\\"
_COMPONENT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


class UnsafeStorePath(ValueError):
    """Raised when a path escapes its declared local store root."""


def safe_component(value: str, *, label: str = "identificador") -> str:
    """Validate one portable filename component without separators or options."""
    if not _COMPONENT.fullmatch(value) or value in {".", ".."}:
        raise UnsafeStorePath(f"{label.capitalize()} de armazenamento inválido.")
    return value


def safe_relative(value: str) -> Path:
    """Parse a portable relative archive path and reject alternate separators."""
    if not value or "\\" in value or ":" in value or "\x00" in value:
        raise UnsafeStorePath("Caminho relativo de armazenamento inválido.")
    pure = PurePosixPath(value)
    if pure.is_absolute() or not pure.parts or any(part in {"", ".", ".."} for part in pure.parts):
        raise UnsafeStorePath("Caminho relativo de armazenamento inválido.")
    return Path(*pure.parts)


def resolved(path: str | Path) -> Path:
    """`Path.resolve()` that spells the same file the same way every time.

    On Windows, a file created or replaced while it is being resolved can come back with the
    `\\\\?\\` prefix. It is the same file, but it no longer compares equal to its own folder.
    """
    text = str(Path(path).resolve())
    if text.startswith(_EXTENDED_SHARE):
        return Path("\\\\" + text[len(_EXTENDED_SHARE) :])
    return Path(_EXTENDED_DRIVE.sub("", text))


def resolve_within(root: str | Path, relative: str | Path, *, allow_root: bool = False) -> Path:
    """Resolve a relative path under root, including symlink/junction escape checks."""
    trusted_root = resolved(root)
    raw = Path(relative)
    if raw.is_absolute():
        raise UnsafeStorePath("Caminho absoluto externo não é permitido.")
    portable = safe_relative(raw.as_posix())
    candidate = resolved(trusted_root / portable)
    try:
        candidate.relative_to(trusted_root)
    except ValueError as exc:
        raise UnsafeStorePath("Caminho fora do armazenamento permitido.") from exc
    if candidate == trusted_root and not allow_root:
        raise UnsafeStorePath("O diretório raiz não pode ser usado como arquivo.")
    return candidate


def ensure_within(root: str | Path, candidate: str | Path) -> Path:
    """Validate an existing or prospective path against a trusted root."""
    trusted_root = resolved(root)
    target = resolved(candidate)
    try:
        target.relative_to(trusted_root)
    except ValueError as exc:
        raise UnsafeStorePath("Caminho fora do armazenamento permitido.") from exc
    return target


__all__ = [
    "UnsafeStorePath",
    "ensure_within",
    "resolve_within",
    "resolved",
    "safe_component",
    "safe_relative",
]
