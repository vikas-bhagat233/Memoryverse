"""Redact secrets / PII before anything is persisted or embedded."""
import re
from typing import Any

_PATTERNS = [
    (re.compile(r"(?i)(postgres(?:ql)?|mysql|mongodb|redis|amqp)://([^:/\s@]+):([^@\s]+)@"), r"\1://\2:***@"),
    (re.compile(r"(?i)\b(password|passwd|pwd|secret|api[_-]?key|token)\b(\s*[=:]\s*)([^\s,;\"']+)"), r"\1\2***"),
    (re.compile(r"\bsk-[A-Za-z0-9_\-]{16,}"), "sk-***"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "AKIA***"),
    (re.compile(r"(?i)bearer\s+[A-Za-z0-9\-._~+/]{16,}=*"), "Bearer ***"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.S), "[REDACTED PRIVATE KEY]"),
    (re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"), "[email]"),
]


def sanitize_text(s: str) -> str:
    for pat, rep in _PATTERNS:
        s = pat.sub(rep, s)
    return s


def sanitize_obj(o: Any) -> Any:
    if isinstance(o, str):
        return sanitize_text(o)
    if isinstance(o, list):
        return [sanitize_obj(x) for x in o]
    if isinstance(o, dict):
        return {k: sanitize_obj(v) for k, v in o.items()}
    return o
