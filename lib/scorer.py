from __future__ import annotations

import math
import re
from dataclasses import dataclass

from .patterns import PLACEHOLDER_MARKERS

# Accept at or above this score; store below in disregarded/
ACCEPT_THRESHOLD = 0.86


def shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    freq: dict[str, int] = {}
    for ch in s:
        freq[ch] = freq.get(ch, 0) + 1
    n = len(s)
    ent = 0.0
    for c in freq.values():
        p = c / n
        ent -= p * math.log2(p)
    return ent


def repetition_ratio(s: str) -> float:
    if not s:
        return 1.0
    return max(s.count(c) for c in set(s)) / len(s)


@dataclass
class ScoreResult:
    probability: float
    accepted: bool
    reasons: list[str]


def score_match(kind: str, value: str, *, context: str = "") -> ScoreResult:
    """Bayes-style heuristic: format prior × entropy × context, minus placeholder penalties."""
    reasons: list[str] = []
    low = value.lower()
    ctx = context.lower()

    if any(p in low for p in PLACEHOLDER_MARKERS):
        return ScoreResult(0.02, False, ["placeholder_token"])

    if len(value) < 8:
        return ScoreResult(0.05, False, ["too_short"])

    # Format priors (strong signals)
    priors: dict[str, float] = {
        "Google API Key": 0.97 if re.fullmatch(r"AIza[0-9A-Za-z\-_]{35}", value) else 0.4,
        "Google OAuth": 0.92 if value.startswith("ya29.") else 0.35,
        "AWS Access Key": 0.96 if re.fullmatch(r"AKIA[0-9A-Z]{16}", value) else 0.35,
        "Stripe Key": 0.94 if re.match(r"(sk|pk)_(test|live)_", value) else 0.3,
        "Slack Token": 0.93 if value.startswith("xox") else 0.3,
        "GitHub Token": 0.94 if value.startswith("gh") else 0.3,
        "Private Key": 0.99 if "BEGIN" in value and "PRIVATE KEY" in value else 0.2,
        "Firebase URL": 0.88 if "firebaseio.com" in low else 0.2,
        "JWT Shape": 0.82 if value.count(".") == 2 else 0.2,
        "Bearer Token": 0.75,
        "Generic Credential": 0.55,
    }
    prior = priors.get(kind, 0.45)
    reasons.append(f"prior={prior:.2f}")

    ent = shannon_entropy(value)
    ent_factor = min(1.0, ent / 4.5)  # secrets often 3.5–5.0 bits/char
    reasons.append(f"entropy={ent:.2f}")

    rep = repetition_ratio(value)
    rep_penalty = 1.0 - min(0.9, rep * 1.2)
    reasons.append(f"rep_factor={rep_penalty:.2f}")

    context_boost = 1.0
    if any(k in ctx for k in ("apikey", "api_key", "secret", "token", "password", "authorization")):
        context_boost = 1.08
        reasons.append("context_keywords")
    if "localhost" in low or "127.0.0.1" in low:
        context_boost *= 0.5
        reasons.append("local_host_penalty")

    # Physics-inspired stability: penalize chaotic but low-structure strings
    structure = 1.0
    if kind == "Generic Credential" and ent < 2.8:
        structure = 0.4
        reasons.append("low_entropy_generic")

    prob = prior * (0.55 + 0.45 * ent_factor) * rep_penalty * context_boost * structure
    prob = max(0.0, min(0.999, prob))

    accepted = prob >= ACCEPT_THRESHOLD
    return ScoreResult(probability=prob, accepted=accepted, reasons=reasons)


def truncate_display(value: str, max_len: int = 24) -> str:
    if len(value) <= max_len:
        return value
    show = max(8, max_len // 2)
    return value[:show] + "…" + value[-(max_len - show - 1) :]