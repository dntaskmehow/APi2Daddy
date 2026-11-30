# API2Daddy

**Light, fast JS secret hunter** — discovers script assets, scans page + JS, scores matches with a probability model, and files accepted secrets into a structured workspace. @dntaskmehow

Canonical: [vault1x10111/master/api2daddy](https://github.com/dntaskmehow/vault1x10111/tree/main/master/api2daddy)

> Clone reference (upstream name): `https://github.com/dntaskmehow/APi2Daddy` — this tree is maintained in **vault1x10111**.

## Requirements

- Python 3.9+
- `pip install -r requirements.txt`
- Network access to the **authorized** target

## Installation

```bash
cd master/api2daddy
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt
```

## Quick start

```bash
python3 api2daddy.py -u https://yourtarget.com/
python3 api2daddy.py -u https://yourtarget.com/ -o findings.txt
python3 api2daddy.py -u https://yourtarget.com/ -o findings.jsonl --json
python3 api2daddy.py -u https://api.yourtarget.com/app.js --js-only
python3 api2daddy.py -u https://yourtarget.com/ --tui -d ./directory
```

## Command reference

```
-u, --url          Target page or JS URL (https://yourtarget.com/ or https://api.yourtarget.com/)
-o, --output       Save findings (.txt, .json, .jsonl)
-d, --directory    Workspace root (default: directory/)
--json             JSON Lines when used with -o
--js-only          Scan single JS URL only
--timeout SECONDS  Per request (default 10)
--limit COUNT      Max JS files (default 50)
--tui              Rich live dashboard
--same-file        Reuse last export paths in workspace (see .last_export.json)
--no-banner        Skip ASCII banner
```

## Workspace layout

```
directory/
  secrets/
    apikeys/
    tokens/
    pwds/
    secrets/
    interesting/
  disregarded/          # low-probability strings (still stored for review)
  exports/
    findings_*.txt
    findings_*.jsonl
    findings_*.json
  .last_export.json
```

Each accepted match gets its own file (never overwrites). Use `--same-file` to append export bundles to the last export files.

## Scoring (noise reduction)

Matches run through a **probability scorer** (format prior × entropy × context, minus placeholder penalties). Below threshold → `disregarded/`; above → typed bucket under `secrets/`.

Console and exports use **truncated** values so full credentials are not printed.

## Detection coverage

| Detector | Pattern |
|----------|---------|
| Google API Key | `AIza` + 35 chars |
| Google OAuth | `ya29.` |
| AWS Access Key | `AKIA` + 16 |
| AWS Secret | contextual assignment only |
| Stripe | `sk_` / `pk_` test/live |
| Slack | `xox*` tokens |
| GitHub | `ghp_` / `gho_` / etc. |
| Generic Credential | named key/secret/password assignments |
| Bearer | `Bearer …` |
| Firebase URL | `*.firebaseio.com` |
| Private Key | PEM headers |
| JWT Shape | three-segment JWT |

## Output examples

**Text:**

```
Google API Key | AIzaSyC…xYz | https://yourtarget.com/app.js
```

**JSON Lines:**

```json
{"type":"Google API Key","match_truncated":"AIza…","probability":0.97,"accepted":true,"source":"https://yourtarget.com/app.js","category":"apikeys"}
```

## Responsible use

Authorized testing only. No tool eliminates all false positives; tune threshold in `lib/scorer.py` if needed.