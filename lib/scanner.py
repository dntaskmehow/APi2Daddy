from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable
from urllib.parse import urljoin, urlparse

import requests

from .patterns import AWS_SECRET_CONTEXT, PATTERNS, RawMatch
from .scorer import score_match

ProgressFn = Callable[[str], None]


@dataclass
class Finding:
    kind: str
    match: str
    display: str
    source: str
    probability: float
    accepted: bool
    category: str
    reasons: list[str] = field(default_factory=list)


@dataclass
class ScanState:
    js_urls: list[str] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)
    seen: set[str] = field(default_factory=set)


def discover_js_urls(page_url: str, html: str) -> list[str]:
    found: set[str] = set()
    for pat in (
        r'src=["\']([^"\']+\.js[^"\']*)["\']',
        r'href=["\']([^"\']+\.js[^"\']*)["\']',
    ):
        for rel in re.findall(pat, html, re.I):
            found.add(urljoin(page_url, rel))
    return sorted(found)


def fetch_text(url: str, *, timeout: float, session: requests.Session) -> str:
    r = session.get(url, timeout=timeout)
    r.raise_for_status()
    return r.text


def extract_matches(content: str, source: str) -> list[RawMatch]:
    out: list[RawMatch] = []
    for kind, rx in PATTERNS.items():
        for m in rx.finditer(content):
            val = m.group(1) if kind == "Generic Credential" and m.lastindex else m.group(0)
            if kind == "Bearer Token" and val.startswith("Bearer"):
                val = val.split(None, 1)[-1] if " " in val else val
            start = max(0, m.start() - 80)
            end = min(len(content), m.end() + 80)
            out.append(RawMatch(kind, val, (m.start(), m.end()), content[start:end]))
    for m in AWS_SECRET_CONTEXT.finditer(content):
        val = m.group(1)
        start = max(0, m.start() - 80)
        end = min(len(content), m.end() + 80)
        out.append(RawMatch("AWS Secret", val, (m.start(), m.end()), content[start:end]))
    return out


def scan_content(
    content: str,
    source: str,
    state: ScanState,
    *,
    on_hit: Callable[[Finding], None] | None = None,
) -> None:
    from .patterns import CATEGORY_MAP

    for raw in extract_matches(content, source):
        key = f"{raw.kind}|{raw.value}|{source}"
        if key in state.seen:
            continue
        state.seen.add(key)
        scored = score_match(raw.kind, raw.value, context=raw.context)
        cat = CATEGORY_MAP.get(raw.kind, "interesting")
        if raw.kind == "AWS Secret":
            cat = "apikeys"
        ctx_l = raw.context.lower()
        if raw.kind == "Generic Credential" and any(x in ctx_l for x in ("password", "passwd", "pwd")):
            cat = "pwds"
        finding = Finding(
            kind=raw.kind,
            match=raw.value,
            display=raw.value[:200],
            source=source,
            probability=scored.probability,
            accepted=scored.accepted,
            category=cat if scored.accepted else "disregarded",
            reasons=scored.reasons,
        )
        state.findings.append(finding)
        if on_hit:
            on_hit(finding)


def run_scan(
    url: str,
    *,
    timeout: float = 10.0,
    js_limit: int = 50,
    js_only: bool = False,
    on_progress: ProgressFn | None = None,
    on_hit: Callable[[Finding], None] | None = None,
) -> ScanState:
    state = ScanState()
    session = requests.Session()
    session.headers.update({"User-Agent": "API2Daddy/2.0 (@dntaskmehow)"})

    def prog(msg: str) -> None:
        if on_progress:
            on_progress(msg)

    js_to_scan: list[str] = []
    if js_only:
        prog("js-only mode")
        js_to_scan = [url]
    else:
        prog(f"Fetching page {url}")
        try:
            html = fetch_text(url, timeout=timeout, session=session)
            scan_content(html, url, state, on_hit=on_hit)
            js_list = discover_js_urls(url, html)[:js_limit]
            state.js_urls = js_list
            prog(f"Discovered {len(js_list)} JavaScript assets")
            js_to_scan = js_list
        except requests.RequestException as exc:
            prog(f"Page fetch error: {exc}")

    for i, js_url in enumerate(js_to_scan, start=1):
        prog(f"[{i}/{len(js_to_scan)}] {js_url}")
        try:
            body = fetch_text(js_url, timeout=timeout, session=session)
            scan_content(body, js_url, state, on_hit=on_hit)
        except requests.RequestException:
            continue
    return state