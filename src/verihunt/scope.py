"""First-layer URL scope validation for local lab targets.

This module performs deterministic origin checks. It does not send requests
and does not replace network-level isolation or DNS/redirect checks inside
the future HTTP tool.
"""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlsplit, urlunsplit


class ScopeViolation(ValueError):
    """Raised when a URL or configured origin is outside the exact allowlist."""


@dataclass(frozen=True)
class Origin:
    scheme: str
    hostname: str
    port: int

    def render(self) -> str:
        host = f"[{self.hostname}]" if ":" in self.hostname else self.hostname
        return f"{self.scheme}://{host}:{self.port}"


@dataclass(frozen=True)
class ScopePolicy:
    """Exact-origin allowlist for a local lab run.

    Only configured (scheme, hostname, port) tuples are accepted. No wildcard
    matching, suffix matching or automatic localhost aliases are applied.
    """

    allowed_origins: tuple[Origin, ...]

    @classmethod
    def from_origins(cls, origins: list[str] | tuple[str, ...]) -> "ScopePolicy":
        if not origins:
            raise ScopeViolation("At least one allowed origin is required.")
        parsed = tuple(cls._parse_origin(value) for value in origins)
        return cls(allowed_origins=tuple(dict.fromkeys(parsed)))

    @staticmethod
    def _split(value: str):
        if not isinstance(value, str):
            raise ScopeViolation("URL must be a string.")
        if not value or value != value.strip():
            raise ScopeViolation("URL is empty or has surrounding whitespace.")
        if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value):
            raise ScopeViolation("URL contains control characters.")
        if "\\" in value:
            raise ScopeViolation("Backslashes are not accepted in scoped URLs.")
        try:
            parts = urlsplit(value)
            port = parts.port
        except ValueError as exc:
            raise ScopeViolation("URL has an invalid port or authority.") from exc
        if parts.scheme.lower() not in {"http", "https"}:
            raise ScopeViolation("Only http and https schemes are accepted.")
        if not parts.hostname:
            raise ScopeViolation("URL must include a hostname.")
        if parts.username is not None or parts.password is not None:
            raise ScopeViolation("User information is not allowed in scoped URLs.")
        if port is None:
            port = 443 if parts.scheme.lower() == "https" else 80
        return parts, port

    @classmethod
    def _parse_origin(cls, value: str) -> Origin:
        parts, port = cls._split(value)
        if parts.path not in {"", "/"} or parts.query or parts.fragment:
            raise ScopeViolation("Allowed origins must not include a path, query or fragment.")
        return Origin(parts.scheme.lower(), parts.hostname.lower(), port)

    def check_url(self, url: str) -> str:
        """Return a normalized URL or raise ScopeViolation before any request."""

        parts, port = self._split(url)
        origin = Origin(parts.scheme.lower(), parts.hostname.lower(), port)
        if origin not in self.allowed_origins:
            raise ScopeViolation(f"Origin {origin.render()} is outside the allowlist.")

        # Rebuild from validated components so downstream tools receive a
        # stable representation without user information or odd authority.
        host = f"[{origin.hostname}]" if ":" in origin.hostname else origin.hostname
        netloc = f"{host}:{origin.port}"
        path = parts.path or "/"
        return urlunsplit((origin.scheme, netloc, path, parts.query, ""))
