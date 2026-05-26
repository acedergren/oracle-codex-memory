from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass


class RawToolOutputRejected(ValueError):
    """Raised when a caller asks to store raw logs without runtime enablement."""


SECRET_PATTERNS = [
    re.compile(r"(?i)\b([A-Z0-9_]*(?:KEY|TOKEN|SECRET|PASSWORD)[A-Z0-9_]*\s*=\s*)([^\s]+)"),
    re.compile(r"(?i)\b(password\s*[:=]\s*)([^\s]+)"),
    re.compile(r"(?i)(Authorization:\s*Bearer\s+)([A-Za-z0-9._-]+)"),
]


@dataclass(frozen=True)
class ToolOutputSnapshot:
    text: str
    original_sha256: str
    truncated: bool


def redact_text(text: str) -> str:
    redacted = text
    for pattern in SECRET_PATTERNS:
        redacted = pattern.sub(lambda match: f"{match.group(1)}[REDACTED]", redacted)
    return redacted


def compact_tool_output(
    output: str,
    *,
    max_chars: int = 4000,
    raw_log_opt_in: bool = False,
    allow_raw: bool = False,
) -> ToolOutputSnapshot:
    if raw_log_opt_in and not allow_raw:
        raise RawToolOutputRejected("Raw tool output storage is disabled by runtime configuration")

    original_hash = hashlib.sha256(output.encode("utf-8")).hexdigest()
    text = output if raw_log_opt_in and allow_raw else redact_text(output)
    truncated = len(text) > max_chars
    if truncated:
        text = text[: max(0, max_chars - 16)].rstrip() + "\n[TRUNCATED]"
    return ToolOutputSnapshot(text=text, original_sha256=original_hash, truncated=truncated)
