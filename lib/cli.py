from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from rich.console import Console
from rich.table import Table

from .banner import print_banner
from .scanner import run_scan
from .scorer import truncate_display
from .storage import ExportStore
from .tui import run_tui

console = Console()

HELP_EPILOG = """
Examples (authorized targets only):
  python3 api2daddy.py -u https://yourtarget.com/
  python3 api2daddy.py -u https://api.yourtarget.com/ -o findings.txt
  python3 api2daddy.py -u https://yourtarget.com/app.js --js-only
  python3 api2daddy.py -u https://yourtarget.com/ --tui -d ./directory
  python3 api2daddy.py -u https://yourtarget.com/ --json -o findings.jsonl --same-file
"""


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="api2daddy",
        description="API2Daddy — JS secret hunter with probability scoring (@dntaskmehow)",
        epilog=HELP_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("-u", "--url", required=True, help="Target page or JS URL (https://yourtarget.com/)")
    p.add_argument("-o", "--output", default="", help="Optional export file (.txt / .json / .jsonl)")
    p.add_argument(
        "-d",
        "--directory",
        default="directory",
        help="Workspace root (secrets/*, disregarded/, exports/)",
    )
    p.add_argument("--json", action="store_true", help="JSON Lines on -o or exports/")
    p.add_argument("--js-only", action="store_true", help="Treat -u as JavaScript URL only")
    p.add_argument("--timeout", type=float, default=10.0, help="HTTP timeout seconds")
    p.add_argument("--limit", type=int, default=50, help="Max JS files to scan")
    p.add_argument("--tui", action="store_true", help="Rich live dashboard")
    p.add_argument("--no-banner", action="store_true")
    p.add_argument("--same-file", action="store_true", help="Append exports to last files in workspace")
    p.add_argument("-q", "--quiet", action="store_true")
    return p


def _print_findings(findings: list, *, quiet: bool) -> None:
    accepted = [f for f in findings if f.accepted]
    if quiet:
        console.print(f"accepted={len(accepted)} disregarded={len(findings)-len(accepted)}")
        return
    tbl = Table(title="Accepted secrets", header_style="bold #FF4081", border_style="#00E5FF")
    tbl.add_column("Prob", style="#00C853", width=7)
    tbl.add_column("Type", width=20)
    tbl.add_column("Match (truncated)", width=28)
    tbl.add_column("Source")
    for f in accepted:
        tbl.add_row(f"{f.probability:.3f}", f.kind, truncate_display(f.match, 26), f.source[:70])
    console.print(tbl)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not args.no_banner:
        print_banner(console, compact=args.quiet)

    out_dir = Path(args.directory).expanduser()
    store = ExportStore(out_dir, same_file=args.same_file)

    state = None
    if args.tui:
        state = run_tui(
            args.url,
            out_dir=out_dir,
            timeout=args.timeout,
            js_limit=args.limit,
            js_only=args.js_only,
            same_file=args.same_file,
            console=console,
        )
    else:
        state = run_scan(
            args.url,
            timeout=args.timeout,
            js_limit=args.limit,
            js_only=args.js_only,
            on_progress=lambda m: (None if args.quiet else console.print(f"[dim]{m}[/dim]")),
            on_hit=lambda f: store.write_finding_file(f),
        )
        _print_findings(state.findings, quiet=args.quiet)

    accepted = [f for f in state.findings if f.accepted]
    if args.output:
        outp = Path(args.output)
        if args.json or outp.suffix.lower() == ".jsonl":
            store.export_jsonl(state.findings, outp)
        elif outp.suffix.lower() == ".json":
            store.export_json(state.findings, outp)
        else:
            store.export_txt(accepted, outp)
    elif not args.tui:
        store.export_txt(accepted)
        store.export_jsonl(state.findings)
        store.export_json(state.findings)

    if not args.quiet:
        console.print(
            f"[green]Done[/green] · accepted={len(accepted)} · workspace → [cyan]{out_dir.resolve()}[/cyan]"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())