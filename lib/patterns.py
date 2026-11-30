from __future__ import annotations

import re
from dataclasses import dataclass

# High-precision format detectors (prefix-anchored where possible)
PATTERNS: dict[str, re.Pattern[str]] = {
    "Google API Key": re.compile(r"AIza[0-9A-Za-z\-_]{35}"),
    "Google OAuth": re.compile(r"ya29\.[0-9A-Za-z\-_]{20,}"),
    "AWS Access Key": re.compile(r"AKIA[0-9A-Z]{16}"),
    "Stripe Key": re.compile(r"(?:sk|pk)_(?:test|live)_[0-9a-zA-Z]{16,}"),
    "Slack Token": re.compile(r"xox[bprs]-[0-9A-Za-z\-]{10,48}"),
    "GitHub Token": re.compile(r"gh[pousr]_[A-Za-z0-9_]{36,255}"),
    "Bearer Token": re.compile(r"Bearer\s+[A-Za-z0-9\-_\.=]{24,}"),
    "Firebase URL": re.compile(r"https?://[a-z0-9\-]+\.firebaseio\.com", re.I),
    "Private Key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "Generic Credential": re.compile(
        r"(?i)(?:api[_-]?key|apikey|client[_-]?secret|password|passwd|pwd)\s*[:=]\s*['\"]([^'\"]{12,128})['\"]"
    ),
    "JWT Shape": re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
}

# AWS secret material: only with assignment context (reduces minified noise)
AWS_SECRET_CONTEXT = re.compile(
    r"(?i)(?:aws[_-]?secret|secret[_-]?access|secretAccessKey)\s*[:=]\s*['\"]([0-9a-zA-Z/+=]{40})['\"]"
)

CATEGORY_MAP: dict[str, str] = {
    "Google API Key": "apikeys",
    "AWS Access Key": "apikeys",
    "Stripe Key": "apikeys",
    "Generic Credential": "apikeys",
    "Google OAuth": "tokens",
    "Slack Token": "tokens",
    "GitHub Token": "tokens",
    "Bearer Token": "tokens",
    "JWT Shape": "tokens",
    "Private Key": "secrets",
    "Firebase URL": "interesting",
}

PLACEHOLDER_MARKERS = (
    "example",
    "your_",
    "your-",
    "changeme",
    "dummy",
    "test_",
    "xxx",
    "000000",
    "placeholder",
    "insert",
    "sample",
    "redacted",
    "undefined",
    "null",
    "process.env",
)


@dataclass(frozen=True)
class RawMatch:
    kind: str
    value: str
    span: tuple[int, int]
    context: str