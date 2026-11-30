from __future__ import annotations

from pathlib import Path

from rich.console import Console
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from .banner import print_banner
from .scanner import Finding, ScanState, run_scan
from .scorer import truncate_display
from .storage import ExportStore


class ScanDashboard:
    def __init__(self) -> None:
        self.log: list[str] = []
        self.hits: list[Finding] = []
        self.disregarded = 0
        self.js_count = 0
        self.status = "Initializing"

    def on_progress(self, msg: str) -> None:
        self.status = msg
        self.log.append(msg)
        if len(self.log) > 16:
            self.log.pop(0)

    def on_hit(self, f: Finding) -> None:
        if f.accepted:
            self.hits.append(f)
        else:
            self.disregarded += 1

    def render(self) -> Layout:
        layout = Layout()
        layout.split_column(Layout(name="head", size=3), Layout(name="main"), Layout(name="foot", size=3))
        layout["main"].split_row(Layout(name="log", ratio=1), Layout(name="hits", ratio=2))

        layout["head"].update(
            Panel(
                Text.assemble(
                    (" JS ASSETS ", "bold white on #FF4081"),
                    (f" {self.js_count} ", "bold #00E5FF"),
                    ("  ACCEPTED ", "bold #00C853"),
                    (str(len(self.hits)), "bold white"),
                    ("  DISREGARDED ", "bold grey50"),
                    (str(self.disregarded), "bold grey50"),
                ),
                border_style="#FF4081",
            )
        )

        log_tbl = Table(show_header=False, box=None, expand=True)
        for ln in self.log[-12:]:
            log_tbl.add_row(ln[:90])
        layout["log"].update(Panel(log_tbl, title="Scan log", border_style="#00E5FF"))

        hit_tbl = Table(box=None, expand=True, header_style="bold #FF4081")
        hit_tbl.add_column("P", width=6)
        hit_tbl.add_column("TYPE", width=18)
        hit_tbl.add_column("MATCH", width=26)
        hit_tbl.add_column("SOURCE")
        for f in self.hits[-15:]:
            hit_tbl.add_row(
                f"{f.probability:.2f}",
                f.kind[:18],
                truncate_display(f.match, 24),
                f.source[:60],
            )
        if not self.hits:
            hit_tbl.add_row("-", "-", "No accepted secrets yet", self.status[:60])
        layout["hits"].update(Panel(hit_tbl, title="Accepted secrets", border_style="#00C853"))

        layout["foot"].update(Panel(Text(self.status, style="bold #FFB000"), border_style="grey50"))
        return layout


def run_tui(
    url: str,
    *,
    out_dir: Path,
    timeout: float,
    js_limit: int,
    js_only: bool,
    same_file: bool,
    console: Console | None = None,
) -> ScanState:
    c = console or Console()
    print_banner(c, compact=True)
    dash = ScanDashboard()
    store = ExportStore(out_dir, same_file=same_file)
    state_holder: list[ScanState] = []

    def crawl() -> None:
        st = run_scan(
            url,
            timeout=timeout,
            js_limit=js_limit,
            js_only=js_only,
            on_progress=dash.on_progress,
            on_hit=lambda f: (dash.on_hit(f), store.write_finding_file(f)),
        )
        dash.js_count = len(st.js_urls)
        state_holder.append(st)

    import threading

    t = threading.Thread(target=crawl, daemon=True)
    with Live(dash.render(), console=c, refresh_per_second=8) as live:
        t.start()
        while t.is_alive():
            live.update(dash.render())
            t.join(timeout=0.12)
        live.update(dash.render())

    state = state_holder[0] if state_holder else ScanState()
    store.export_txt([f for f in state.findings if f.accepted])
    store.export_jsonl(state.findings)
    store.export_json(state.findings)
    return state