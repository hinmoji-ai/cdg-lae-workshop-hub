# CDG Hong Kong Low-Altitude Economy (LAE) Strategic Workshop Hub

Modular source, automated zero-leakage QA, and automatic **GitHub Pages** deployment (`$0/mo`) for rapid multi-round workshop iteration.

## Live URLs (Auto-Deployed on Every `main` Push)

| Endpoint | Purpose |
|---|---|
| **[Live Workshop Hub](https://hinmoji-ai.github.io/cdg-lae-workshop-hub/)** (`/`) | Fast web edition with external WebP assets — bookmark and refresh in Chrome/Edge |
| **[Offline Boardroom HTML](https://hinmoji-ai.github.io/cdg-lae-workshop-hub/CDG_LAE_Workshop_Hub.html)** (`/CDG_LAE_Workshop_Hub.html`) | Self-contained `<= 1.4 MB` single-file HTML (Base64 images, 100% offline/email ready) |
| **[Lightweight Review View](https://hinmoji-ai.github.io/cdg-lae-workshop-hub/review/)** (`/review/`) | Zero-image HTML outline with `[S#]` / `[D-*]` copy badges & `[TBC]` highlighter |
| **[Plain Markdown Draft](https://hinmoji-ai.github.io/cdg-lae-workshop-hub/review/draft.md)** (`/review/draft.md`) | Flat text script for fast redlines |
| **[Reviewer Guardrail Brief](https://hinmoji-ai.github.io/cdg-lae-workshop-hub/review/brief.md)** (`/review/brief.md`) | Standing rules, readability rubric & redline format for Gemini / reviewer chats |

## Zero-Token Typo Edits & Local Build

- **0-token quick edits:** Open any file in `src/` directly on GitHub, click the pencil icon, commit to `main`, and refresh the live URL in ~25 seconds.
- **AI-assisted edits:** Start a fresh short session, edit only the relevant file in `src/` (see [`AGENTS.md`](AGENTS.md)), verify locally, and `git push`:
  ```bash
  pip install -r requirements.txt
  python3 tools/build_hub.py --assets assets --out site/CDG_LAE_Workshop_Hub.html --web-dir site
  python3 tools/export_review.py --out-dir site/review --web-names
  ```
- **Adding photos or logos:** Drop compressed images into `assets/` or `assets/logos/` (keep `00_logo_innology_aerovision.png` out until written sign-off) and push to `main`.
- **Full A4 PDF & headless Chromium QA (optional milestone check):**
  ```bash
  python3 tools/verify_hub.py --hub site/CDG_LAE_Workshop_Hub.html
  ```
