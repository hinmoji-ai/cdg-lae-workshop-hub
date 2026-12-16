# CDG Hong Kong Low-Altitude Economy (LAE) Strategic Workshop Hub (V2)

Single-source JSON data engine (`src/data/*.json`), deterministic Dual-Mode V2 renderer (`tools/render_v2.py`), automated zero-leakage QA (`tools/qa_hub.py`), and HTML-only **GitHub Pages** preview deployment for fast workshop iterations.

## Live Preview URL (Auto-Deployed on Every `main` Push)

| Endpoint | Purpose |
|---|---|
| **[Live V2 Workshop Hub](https://hinmoji-ai.github.io/cdg-lae-workshop-hub/)** (`/`) | Self-contained `<= 1.4 MB` Dual-Mode V2 single-file HTML (`index.html`, `<meta name="robots" content="noindex, nofollow">`, zero external CDNs, offline-safe when saved) |

> Legacy `/review/*.md` plaintext draft endpoints are intentionally deleted from the public web preview. Local review exports (`_CONTENT_REVIEW_DRAFT_16Dec2026.md`, `_REVIEW_BRIEF_LATEST.md`, `_LIGHT_REVIEW_16Dec2026.html`) live strictly inside Google Drive `_review_drafts/` upon milestone sync.

## Low-Token Iteration Workflow

1. Edit only the targeted data/style/UI file (`src/data/*.json`, `src/styles.css`, `src/app.js`, or `tools/render_v2.py` — see [`AGENTS.md`](AGENTS.md)).
2. Rebuild & run QA locally (~1.5 sec):
   ```bash
   pip install -r requirements.txt
   python3 tools/build_hub.py --assets assets --out site/index.html
   ```
3. Push minor iterations to `main` for live browser preview; sync compiled builds and `_review_drafts/` back to Google Drive Folder 01 only on explicit milestone freezes (`full deploy`).
4. Full Chromium Playwright & Dual A4 PDF verification (milestone freeze gate):
   ```bash
   python3 tools/verify_hub.py
   ```
