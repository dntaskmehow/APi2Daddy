from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from typing import Any

from .scanner import Finding

BUCKETS = ("apikeys", "tokens", "pwds", "secrets", "interesting", "disregarded")


class ExportStore:
    def __init__(self, base: Path, *, same_file: bool = False) -> None:
        self.base = base
        self.same_file = same_file
        self.manifest_path = base / ".last_export.json"
        self._ensure_dirs()

    def _ensure_dirs(self) -> None:
        self.base.mkdir(parents=True, exist_ok=True)
        (self.base / "secrets").mkdir(exist_ok=True)
        for b in BUCKETS:
            (self.base / "secrets" / b).mkdir(exist_ok=True)
        (self.base / "disregarded").mkdir(exist_ok=True)
        (self.base / "exports").mkdir(exist_ok=True)

    def _slug(self, kind: str) -> str:
        return re.sub(r"[^\w\-]+", "_", kind.lower()).strip("_")[:48] or "finding"

    def _unique_name(self, finding: Finding) -> str:
        digest = sha256(f"{finding.kind}:{finding.match}".encode()).hexdigest()[:8]
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
        return f"{self._slug(finding.kind)}_{digest}_{ts}.txt"

    def write_finding_file(self, finding: Finding) -> Path:
        if finding.accepted:
            folder = self.base / "secrets" / finding.category
            if finding.category not in BUCKETS:
                folder = self.base / "secrets" / "interesting"
        else:
            folder = self.base / "disregarded"
        folder.mkdir(parents=True, exist_ok=True)
        name = self._unique_name(finding)
        path = folder / name
        body = (
            f"type={finding.kind}\n"
            f"probability={finding.probability:.4f}\n"
            f"source={finding.source}\n"
            f"match={finding.match}\n"
            f"reasons={','.join(finding.reasons)}\n"
        )
        path.write_text(body, encoding="utf-8")
        return path

    def export_txt(self, findings: list[Finding], path: Path | None = None) -> Path:
        path = path or self._exports_path("txt")
        lines = []
        for f in findings:
            if not f.accepted:
                continue
            from .scorer import truncate_display

            lines.append(f"{f.kind} | {truncate_display(f.match)} | {f.source}")
        path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
        self._record_export(path)
        return path

    def export_jsonl(self, findings: list[Finding], path: Path | None = None) -> Path:
        path = path or self._exports_path("jsonl")
        from .scorer import truncate_display

        rows = []
        for f in findings:
            rows.append(
                json.dumps(
                    {
                        "type": f.kind,
                        "match_truncated": truncate_display(f.match, 48),
                        "probability": round(f.probability, 4),
                        "accepted": f.accepted,
                        "source": f.source,
                        "category": f.category,
                    },
                    ensure_ascii=False,
                )
            )
        path.write_text("\n".join(rows) + ("\n" if rows else ""), encoding="utf-8")
        self._record_export(path)
        return path

    def export_json(self, findings: list[Finding], path: Path | None = None) -> Path:
        path = path or self._exports_path("json")
        from .scorer import truncate_display

        data: dict[str, Any] = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "count_accepted": sum(1 for f in findings if f.accepted),
            "count_disregarded": sum(1 for f in findings if not f.accepted),
            "findings": [
                {
                    "type": f.kind,
                    "match_truncated": truncate_display(f.match, 48),
                    "probability": round(f.probability, 4),
                    "accepted": f.accepted,
                    "source": f.source,
                    "category": f.category,
                }
                for f in findings
            ],
        }
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        self._record_export(path)
        return path

    def _exports_path(self, ext: str) -> Path:
        if self.same_file and self.manifest_path.is_file():
            data = json.loads(self.manifest_path.read_text(encoding="utf-8"))
            for key in ("txt", "jsonl", "json"):
                if data.get(key) and Path(data[key]).suffix.lstrip(".") == ext:
                    return Path(data[key])
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
        return self.base / "exports" / f"findings_{ts}.{ext}"

    def _record_export(self, path: Path) -> None:
        manifest: dict[str, str] = {}
        if self.manifest_path.is_file():
            try:
                manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                manifest = {}
        ext = path.suffix.lstrip(".")
        manifest[ext] = str(path)
        self.manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")