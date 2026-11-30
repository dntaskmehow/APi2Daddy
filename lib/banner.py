from __future__ import annotations

from rich.align import Align
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

ATTRIBUTION = "@dntaskmehow"
VERSION = "2.0.0"
PROJECT = "https://github.com"

API2DADDY_ART = r"""
@dntaskmehow_______  ___    _______  ________  ________  ________  ________      ___    ___ 
|\   __  \|\   __  \|\  \  /  ___  \|\   ___ \|\   __  \|\   ___ \|\   ___ \    |\  \  /  /|
\ \  \|\  \ \  \|\  \ \  \/__/|_/  /\ \  \_|\ \ \  \|\  \ \  \_|\ \ \  \_|\ \   \ \  \/  / /
 \ \   __  \ \   ____\ \  \__|//  / /\ \  \ \\ \ \   __  \ \  \ \\ \ \  \ \\ \   \ \    / / 
  \ \  \ \  \ \  \___|\ \  \  /  /_/__\ \  \_\\ \ \  \ \  \ \  \_\\ \ \  \_\\ \   \/   / /  
   \ \__\ \__\ \__\    \ \__\|\________\ \_______\ \__\ \__\ \_______\ \_______\__/   / /   
    \|__|\|__|\|__|     \|__| \|_______|\|_______|\|__|\|__|\|_______|\|_______|\____/ /    
                                                                         v2.0.0\|____|/     
""".strip("\n")

API2DADDY_COMPACT_ART = r"""
    ___    _______________    ____  ___   @dntaskmehow __  __
   /   |  / __ \/  _/__  /   / __ \/   |  / __ \/ __ \/ / / /
  / /| | / /_/ // /  / _/   / / / / /| | / / / / / / / /_/ / 
 / ___ |/ ____// /  / /__  / /_/ / ___ |/ /_/ / /_/ /\__, /  
/_/  |_/_/   /___/ /____/ /_____/_/  |_/_____/_____//____/ v2.0.0
""".strip("\n")


def print_banner(console: Console | None = None, *, compact: bool = False) -> None:
    c = console or Console()

    if compact:
        c.print(
            Panel(
                f"[bold #FF1744]API2DADDY[/] [bold #00B0FF]v{VERSION}[/] [dim]•[/] [bold #00E676]{ATTRIBUTION}[/]",
                border_style="#FF1744",
                style="on #0A0A0A",
            )
        )
        return

    raw_art = API2DADDY_ART if c.width >= 98 else API2DADDY_COMPACT_ART

    art = Text(raw_art, style="bold #FF1744", no_wrap=True, overflow="crop")
    art.highlight_words([ATTRIBUTION], style="bold #00E676")
    art.highlight_words([f"v{VERSION}"], style="bold #00B0FF")

    footer = Text.assemble(
        (" ◈ API2DADDY ", "bold #00E676 on #1A0005"),
        (" • ", "bold #8E0000"),
        ("JS Secret Hunter", "bold #00B0FF"),
        (" • ", "bold #8E0000"),
        ("[INFO] Authorized Targets Only", "bold #FF1744"),
    )

    body = Text.assemble(art, "\n\n", footer)

    c.print(
        Panel(
            Align.center(body),
            border_style="bold #FF1744",
            style="on #0A0A0A",
            padding=(1, 2),
        )
    )
