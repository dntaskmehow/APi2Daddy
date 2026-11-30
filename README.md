<div align="center">
  <img src="assets/api2daddy-banner.svg" alt="API2Daddy v2.0.0 — JS Secret Hunter — Authorized Targets Only" width="100%">
  <h1> APi2Daddy 👨‍🍼</h1>
  <h3>JavaScript asset discovery and secret-pattern review</h3>
  <p><strong>A Python CLI and Rich terminal dashboard for authorized security reviews.</strong></p>

  [Quick start](#-quick-start) · [How it works](#-how-it-works) · [CLI reference](#-cli-reference) · [Troubleshooting](#-troubleshooting) · [Safety](#-authorization-and-safe-use)

  [![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat&logo=python&logoColor=white)](https://www.python.org/)
  [![License: MIT](https://img.shields.io/badge/License-MIT-green.svg?style=flat)](LICENSE)
  [![GitHub issues](https://img.shields.io/github/issues/dntaskmehow/APi2Daddy?style=flat)](https://github.com/dntaskmehow/APi2Daddy/issues)
</div>

---

> **🆕 v2.0.0 update:** API2Daddy now has a modular scanner, probability-based finding scoring, categorized workspace output, TXT/JSON/JSONL exports, and a Rich live dashboard. See [What’s new in v2](#-whats-new-in-v2) for details.

> **MIT License:** API2Daddy is distributed under the [MIT License](LICENSE), without warranty. Use it only on targets you own or are explicitly authorized to assess; read [Authorization and safe use](#-authorization-and-safe-use).

## What is API2Daddy?

API2Daddy is a Python command-line tool that can fetch an authorized web page, discover JavaScript assets referenced by that page, and scan page/JavaScript source for recognizable credential and secret patterns. Findings are scored heuristically, shown with truncated values in the console, and organized into a workspace for review. A direct JavaScript URL can also be scanned on its own.

⭐ If API2Daddy is useful, please **star and fork the repository**. Use GitHub’s **Watch** control to follow project updates.

> **Important:** A pattern match is not proof that a credential is valid, active, or exploitable. Treat findings as sensitive, verify them only within your authorization, and arrange revocation/rotation through the credential owner if exposure is confirmed.

## Contents

- [What’s new in v2](#-whats-new-in-v2)
- [Highlights](#-highlights)
- [Preview](#-preview)
- [Requirements and installation](#-requirements-and-installation)
- [Quick start](#-quick-start)
- [How it works](#-how-it-works)
- [Detection coverage](#-detection-coverage)
- [CLI reference](#-cli-reference)
- [Workspace and exports](#-workspace-and-exports)
- [Troubleshooting](#-troubleshooting)
- [Authorization and safe use](#-authorization-and-safe-use)
- [Bug reports and contributions](#-bug-reports-and-contributions)
- [Project layout](#-project-layout)
- [License and disclaimer](#-license-and-disclaimer)

## 🆕 What’s new in v2

| Update | What it provides |
|---|---|
| Modular scanner | Page/JavaScript retrieval, pattern matching, scoring, storage, and TUI are organized in separate modules under `lib/`. |
| JavaScript asset discovery | Parses page HTML for `.js` references and resolves relative asset URLs. The number of discovered assets is bounded by `--limit`. |
| Direct JS mode | `--js-only` treats the supplied URL as the JavaScript source to scan. |
| Heuristic scoring | Pattern matches are scored using format priors, entropy, context, repetition, and placeholder checks. Current acceptance threshold: `0.86`. |
| Rich dashboard | `--tui` displays scan progress, asset count, accepted findings, and disregarded-match counts. |
| Categorized workspace | Writes per-finding records under categorized `secrets/` folders and `disregarded/`, along with export files. |
| Multiple export formats | Supports text, JSON, and JSON Lines output, with timestamped workspace exports by default. |

The repository also includes CLI and TUI screenshots, shown below. v2 is under active development; details and defaults can change. Run `python3 api2daddy.py --help` against your checkout for the current CLI.

## ✨ Highlights

- Scans the supplied page HTML and discovered JavaScript files, or a single JS URL with `--js-only`.
- Detects recognizable API-key, token, credential, private-key-marker, JWT-shape, and Firebase URL patterns.
- Scores matches to help separate likely findings from lower-confidence noise.
- Truncates values in console tables and exports, while per-finding workspace records contain the matched value; protect the workspace accordingly.
- Works in standard CLI mode or an interactive Rich live dashboard.
- Supports explicit export paths and a workspace root of your choice.

## 🖥️ Preview

The screenshots are included in the repository. Review them before the installation steps below.

<table>
  <tr>
    <td align="center"><strong>CLI output</strong></td>
    <td align="center"><strong>Rich TUI dashboard</strong></td>
  </tr>
  <tr>
    <td width="50%"><img src="cli.png" alt="API2Daddy command-line scan output with accepted findings displayed in a table" width="100%"></td>
    <td width="50%"><img src="tui.png" alt="API2Daddy Rich terminal dashboard showing JavaScript assets, accepted findings, and scan log" width="100%"></td>
  </tr>
</table>

## 📋 Requirements and installation

### Requirements

- Python 3.9 or newer.
- `pip` for installing dependencies.
- Network access to the authorized page and any JavaScript assets you intend to review.
- Runtime dependencies in [`requirements.txt`](requirements.txt): `requests` and `rich`.

### Install from GitHub

```bash
git clone https://github.com/dntaskmehow/APi2Daddy.git
cd APi2Daddy
python3 -m venv .venv
```

Activate the virtual environment and install dependencies:

```bash
# Linux / macOS
source .venv/bin/activate

# Windows PowerShell
# .venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Verify the CLI is available:

```bash
python3 api2daddy.py --help
```

On Windows, use the Python entry point (`python api2daddy.py ...`) if `python3` is not available in your shell.

## 🚀 Quick start

Only use a URL that belongs to a system you own or are explicitly authorized to assess. Replace the examples below with an in-scope URL.

```bash
# Scan a page and discover its referenced JavaScript assets
python3 api2daddy.py -u 'https://AUTHORIZED_HOST/'

# Scan a direct JavaScript URL only
python3 api2daddy.py -u 'https://AUTHORIZED_HOST/app.js' --js-only

# Save a text export and choose a workspace
python3 api2daddy.py -u 'https://AUTHORIZED_HOST/' \
  -o ./review/findings.txt -d ./review/workspace

# Write JSON or JSON Lines to a named output file
python3 api2daddy.py -u 'https://AUTHORIZED_HOST/' \
  -o ./review/findings.json
python3 api2daddy.py -u 'https://AUTHORIZED_HOST/' \
  -o ./review/findings.jsonl --json

# Open the Rich live dashboard
python3 api2daddy.py -u 'https://AUTHORIZED_HOST/' --tui -d ./review/workspace
```

**Keep scans in scope.** By default, page mode fetches the page and then requests discovered JavaScript assets. The `--limit` option bounds the number of discovered JS URLs to scan (default `50`).

## 🧭 How it works

### Scan flow

```mermaid
flowchart TD
    A[Operator supplies an authorized page or JS URL] --> B{--js-only?}
    B -- Yes --> C[Fetch the supplied JavaScript URL]
    B -- No --> D[Fetch page HTML]
    D --> E[Scan page source for supported patterns]
    E --> F[Discover referenced .js URLs]
    F --> G[Apply --limit]
    G --> H[Fetch and scan each discovered JS asset]
    C --> I[Extract candidate matches]
    H --> I
    I --> J[Deduplicate within the scan]
    J --> K[Score pattern, entropy, context, repetition, placeholders]
    K --> L{Score >= current threshold?}
    L -- Yes --> M[Accepted finding]
    L -- No --> N[Disregarded finding]
    M --> O[Write categorized workspace record]
    N --> O
    O --> P[Display truncated findings / update TUI]
    P --> Q[Export TXT, JSON, or JSONL]
```

### Finding lifecycle

| Step | Behavior |
|---|---|
| Fetch | Uses `requests` with a configured timeout. In page mode it fetches the target HTML; `--js-only` fetches the supplied JS URL. |
| Discover | Looks for `.js` references in `src` and `href` attributes and resolves relative links against the page URL. |
| Match | Checks source text against the built-in pattern set and a contextual AWS-secret assignment pattern. |
| Score | Applies format priors and heuristic adjustments; placeholders and short values are rejected early. |
| Categorize | Accepted matches are put in a type-related bucket; below-threshold matches go to `disregarded/`. |
| Store/export | Writes per-finding records and produces the requested or default export artifacts. |

Scoring is a heuristic for prioritization, **not** credential validation. False positives and false negatives are possible. Never attempt to authenticate with or otherwise use a discovered credential unless the owner has explicitly authorized that validation.

## 🔎 Detection coverage

The current pattern registry includes the following recognizable formats. Detection coverage is not exhaustive and patterns may match inactive, revoked, restricted, or placeholder values.

| Detector | Recognition approach | Default category / handling |
|---|---|---|
| Google API Key | `AIza`-prefixed format | `apikeys` |
| Google OAuth | `ya29.`-prefixed token format | `tokens` |
| AWS Access Key | `AKIA`-prefixed access-key ID format | `apikeys` |
| AWS Secret | 40-character value in a matching AWS-secret assignment context | `apikeys` |
| Stripe Key | `sk_` / `pk_` test or live-style format | `apikeys` |
| Slack Token | `xox*`-style token format | `tokens` |
| GitHub Token | `gh*`-prefixed token format | `tokens` |
| Bearer Token | `Bearer` followed by a sufficiently long token-like value | `tokens` |
| Generic Credential | Named API-key, client-secret, or password assignment | `apikeys` or `pwds`, based on context |
| JWT Shape | Three token-like segments separated by periods | `tokens` |
| Private Key marker | PEM private-key header marker | `secrets` |
| Firebase URL | `*.firebaseio.com` URL | `interesting` |
| Other below-threshold matches | Any recognized match below the scoring threshold | `disregarded/` |

Review [`lib/patterns.py`](lib/patterns.py) and [`lib/scorer.py`](lib/scorer.py) for the current implementation. Do not treat detector names or probability values as evidence that a secret is active or belongs to the target.

## 🧰 CLI reference

Run `python3 api2daddy.py --help` for the live help text.

| Option | Current behavior |
|---|---|
| `-u`, `--url URL` | Required page URL or JavaScript URL. Supply only an authorized target. |
| `-o`, `--output FILE` | Optional export file. `.txt` produces text; `.json` produces JSON; `.jsonl` produces JSON Lines. |
| `-d`, `--directory DIR` | Workspace root; default is `directory/`. |
| `--json` | Select JSON Lines export for the supplied `-o` path; use a `.jsonl` extension for clarity. |
| `--js-only` | Treat `-u` as a single JavaScript URL instead of fetching a page and discovering assets. |
| `--timeout SECONDS` | Per-request timeout in seconds; default `10.0`. |
| `--limit COUNT` | Maximum discovered JavaScript assets to scan in page mode; default `50`. |
| `--tui` | Open the Rich live terminal dashboard. |
| `--same-file` | Reuse recorded export paths from the workspace manifest where available. Existing export paths may be overwritten; back up files you need to keep. |
| `--no-banner` | Suppress the startup banner. |
| `-q`, `--quiet` | Reduce console output to accepted/disregarded counts. |
| `-h`, `--help` | Show help and examples. |

### Usage patterns

```bash
# Standard scan
python3 api2daddy.py -u 'https://AUTHORIZED_HOST/'

# Direct JS source
python3 api2daddy.py -u 'https://AUTHORIZED_HOST/assets/app.js' --js-only

# Tune request timeout and JS asset limit
python3 api2daddy.py -u 'https://AUTHORIZED_HOST/' --timeout 15 --limit 20

# Quiet scan with explicit workspace and JSONL export
python3 api2daddy.py -u 'https://AUTHORIZED_HOST/' \
  --quiet -d ./review/workspace -o ./review/findings.jsonl --json
```

These options are not authorization controls or guarantees of safe operation. Keep the requested page and discovered asset scope within the permission you have.

## 📁 Workspace and exports

The default workspace root is `directory/`. Use `-d` to select another location. A run creates a structure similar to:

```text
workspace/
├── secrets/
│   ├── apikeys/
│   ├── tokens/
│   ├── pwds/
│   ├── secrets/
│   └── interesting/
├── disregarded/
├── exports/
│   ├── findings_<timestamp>.txt
│   ├── findings_<timestamp>.jsonl
│   └── findings_<timestamp>.json
└── .last_export.json
```

| Output | Contents |
|---|---|
| `secrets/<category>/...` | Per-finding records, including the full matched value, source URL, score, and reasons. Treat as sensitive. |
| `disregarded/...` | Lower-scoring matches retained for review; may also contain sensitive strings. |
| `exports/*.txt` | Accepted findings in text form with truncated values and source URLs. |
| `exports/*.jsonl` | One JSON record per finding, with truncated match values and score/category metadata. |
| `exports/*.json` | Structured JSON report with timestamp, accepted/disregarded counts, and finding metadata. |
| `.last_export.json` | Manifest of the most recently recorded export paths, used by `--same-file`. |

Without `-o`, non-TUI CLI runs write default TXT, JSONL, and JSON exports into the workspace. TUI runs write the workspace export set. Export records use truncated values, but individual finding files retain the full match. Protect the entire workspace with appropriate access controls, retention, and secure deletion practices.

## 🛠️ Troubleshooting

| Symptom | Likely cause | What to check |
|---|---|---|
| `the following arguments are required: -u/--url` | No URL was supplied. | Provide `-u` with a page or JS URL within your authorized scope. |
| `No module named requests` or `rich` | Dependencies are missing from the active interpreter. | Activate `.venv` and run `python -m pip install -r requirements.txt` using the same Python executable that runs the scanner. |
| Page fetch error / connection timeout | Network issue, inaccessible host, TLS/DNS problem, or timeout too short. | Check the URL and local connectivity; increase `--timeout` only when appropriate and authorized. |
| No JavaScript assets discovered | Page has no static `.js` `src`/`href` references, uses runtime-loaded assets, or markup differs from the supported patterns. | Review the page source and use `--js-only` for a known in-scope JS URL. The current discovery is pattern-based and is not a full browser. |
| Some JS assets are skipped | An asset request failed or returned an error. | Check the URL manually within scope and review scan progress; inaccessible assets are skipped. |
| No accepted findings | No matching values, all matches were below threshold, or source was unavailable. | Review counts and `disregarded/`; absence of findings is not proof that the source contains no secrets. |
| Findings appear to be false positives | Pattern-shaped strings may be placeholders, examples, or inactive credentials. | Check the source context and scorer reasons; verify only through an explicitly authorized process. |
| Export file contains unexpected format | The extension and `--json` option determine the export serializer. | Use `.txt`, `.json`, or `.jsonl` extensions as intended; `.jsonl` selects JSON Lines. |
| `--same-file` overwrote an export | The option reuses the saved path from `.last_export.json`. | Omit `--same-file` for timestamped exports or choose a fresh workspace. Back up needed exports first. |
| TUI is not rendering correctly | Terminal does not support Rich live updates or has limited dimensions. | Resize/use a compatible terminal or run without `--tui`. |

When opening an issue, include the command with secrets redacted, OS and Python version, expected and actual behavior, and sanitized error output. **Never paste full credentials, private keys, tokens, or sensitive target/source code into a public issue.**

## 🔐 Authorization and safe use

API2Daddy can retrieve and persist secret-like material. Use it only where you have explicit permission, and ensure the permission covers the page and any linked JavaScript assets requested by the scanner.

1. Scan only systems you own or targets explicitly covered by written authorization.
2. Respect scope, rate limits, terms, and testing windows. Stop if the scope is uncertain or service impact occurs.
3. Do not use discovered credentials to log in, access data, or test other services unless that activity is separately and explicitly authorized.
4. Restrict access to the workspace; finding files can contain complete credential values even though console tables and exports truncate them.
5. If you confirm exposure, follow the owner’s approved reporting process and arrange revocation/rotation. Do not publish real secrets.
6. Use conservative request settings and avoid scanning broad or unrelated URL lists.

**Disclaimer:** This project is provided for lawful security review and educational purposes only. The author and contributors are not responsible for use against targets without authorization, or for any resulting loss, damage, disclosure, or legal consequences. You are responsible for obtaining permission, staying within scope, protecting collected data, and complying with applicable laws and agreements. Nothing here grants authorization to access any system or use any discovered credential.

## 🤝 Bug reports and contributions

- **Maintenance & bug reports:** Some things are being updated/upgraded regularly. Please report bugs or problems by [opening a GitHub issue](https://github.com/dntaskmehow/APi2Daddy/issues/new). Include a descriptive title, reproduction steps, expected vs. actual behavior, Python/OS versions, and sanitized logs. Redact secrets and sensitive target details.
- **Updates:** Use GitHub’s **Watch** control on this repository to follow updates, and revisit this README for current behavior.
- **Support:** If this project helps you, please leave a ⭐ and consider forking it.
- **Contributions:** Focused bug fixes, documentation, and safe tests are welcome. Open a pull request with a concise summary and validation notes. Do not commit credentials, private target data, or unsanitized findings.

## 🗂️ Project layout

```text
APi2Daddy/
├── README.md             # Project landing page and user guide
├── LICENSE               # MIT License
├── api2daddy.py          # CLI entry point
├── requirements.txt      # Runtime dependencies
├── cli.png               # CLI screenshot
├── tui.png               # TUI screenshot
├── assets/
│   └── api2daddy-banner.svg
└── lib/
    ├── banner.py         # Terminal banner
    ├── cli.py            # Argument parsing and command dispatch
    ├── patterns.py       # Secret-pattern registry
    ├── scanner.py        # URL retrieval, JS discovery, and scanning
    ├── scorer.py         # Heuristic probability scoring
    ├── storage.py        # Workspace records and export formats
    └── tui.py            # Rich live dashboard
```

## 📄 License and disclaimer

Copyright © 2026 dntaskmehow. API2Daddy is distributed under the [MIT License](LICENSE). The license permits use, copying, modification, merging, publication, distribution, sublicensing, and sale subject to its terms, including preservation of the copyright and permission notice. The software is provided **“as is,” without warranty of any kind**; see the full license text for details.

Run API2Daddy only on targets you own or are explicitly authorized to assess. The maintainer is not responsible for use against unauthorized targets or consequences arising from use of the software. You are responsible for your actions, permissions, and compliance with applicable laws and agreements.
