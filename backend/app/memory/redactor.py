from __future__ import annotations

import re
from typing import Tuple


_REDACTION_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    # Bearer / JWT tokens
    (re.compile(r"Bearer\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE), "Bearer [REDACTED_TOKEN]"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"), "[REDACTED_JWT]"),
    # API Keys (Groq, Hindsight, Stripe, generic sk/pk)
    (re.compile(r"\b(?:gsk|hsk|hs|sk_live|sk_test|pk_live|ghp|xoxb|xoxp)_[A-Za-z0-9_\-]{12,}\b"), "[REDACTED_API_KEY]"),
    # Database connection strings with credentials
    (re.compile(r"(postgres(?:ql)?|mysql|redis|amqps?)://[^:\s]+:[^@\s]+@", re.IGNORECASE), r"\1://[REDACTED_USER]:[REDACTED_PASS]@"),
    # Key-value password / secret / token assignments
    (re.compile(r"(?i)\b(password|passwd|secret|api_key|token|auth_secret)\s*([:=])\s*['\"]?[^\s'\",;]{4,}['\"]?"), r"\1\2[REDACTED]"),
    # Emails (PII)
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[REDACTED_EMAIL]"),
    # Credit card / PAN-like 16-digit sequences
    (re.compile(r"\b(?:\d{4}[-\s]?){3}\d{4}\b"), "[REDACTED_CARD]"),
)


def redact_sensitive_text(text: str) -> Tuple[str, int]:
    """Scrub secrets, credentials, JWTs, API keys, and PII before retaining text in Hindsight.

    Returns the redacted string and total count of substitutions performed.
    """
    if not text:
        return text, 0

    redacted = text
    total_replacements = 0
    for pattern, replacement in _REDACTION_PATTERNS:
        redacted, count = pattern.subn(replacement, redacted)
        total_replacements += count
    return redacted, total_replacements
