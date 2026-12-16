# CDG LAE Workshop Hub — Low-Token Agent Maintenance Guide

## Repo Structure & Section Map (`src/`)
Edit **only** the targeted file below (~12–52 KB each) instead of reading the whole codebase or compiled HTML:

| Target | File | Contents |
|---|---|---|
| Top shell / nav / footer | [`src/shell_head.html`](src/shell_head.html), [`src/shell_foot.html`](src/shell_foot.html) | Persistent header, date stamp, overlay shells |
| Front Door & 2-Min Fast-Track | [`src/ch00_cover.html`](src/ch00_cover.html) | `[S1]` Cover, altitude ladder, Contents Map, `[D-fasttrack]` |
| Chapter 01 · Snapshot | [`src/ch01_today.html`](src/ch01_today.html) | `[S2]` Weight tiers & Sandbox, `[S3]` ROI vs. GBA |
| Chapter 02 · Market & Demand | [`src/ch02_market.html`](src/ch02_market.html) | `[S4]` Sandbox X bars, `[S5]` Direct 5+1 quadrants, `[S6]` Pricing, `[D-1A, roster, 2M, 2S, 2A]` |
| Chapter 03 · Rules & 2027–2029 | [`src/ch03_rules.html`](src/ch03_rules.html) | `[S7]` AC-016 dock, `[S8]` Insurance & SLATMS, `[S9]` 3 horizons, `[D-1T, 2L, 1B, 3U]` |
| Chapter 04 · CDG Fit & Triage | [`src/ch04_fit.html`](src/ch04_fit.html) | `[S10]` Starting hand vs. edge, `[S11]` Innology/ATL/Sparky, `[S12]` Guardrails, `[S13]` 8-model scorecard, `[D-3A]` |
| Chapter 05 · Case Studies & Calls | [`src/ch05_cases.html`](src/ch05_cases.html) | `[S14–S17]` Case Studies A–D, `[S18]` Cashflow/Gates, `[S19]` Live Decisions |
| Chapter 05 · Reference Drawers | [`src/ch05_drawers.html`](src/ch05_drawers.html) | `[D-5A]` Non-CSCEC bench, `[D-5G]` Q1 radar/Q&A, `[D-5D]` Deal anatomy, `[D-SRC]` Bibliography |
| Inline Dictionary (89 terms) | [`src/tips.json`](src/tips.json) | Single source for `.tip` popovers and auto-Glossary |
| Interactivity & Checklist State | [`src/app.js`](src/app.js) | Navigation, Present mode, chart inspectors, localStorage |
| Theme & Dual A4 Print CSS | [`src/styles.css`](src/styles.css) | Editorial palette (`#F7F5F0`, `#0F4C81`), responsive & `@media print` |

## Ultra-Low-Token Update Loop (Default)
1. **Read & edit only the 1–2 `src/` files** matching the requested `[S#]` / `[D-*]` section.
2. **Verify locally (~1.5 sec):**
   ```bash
   python3 tools/build_hub.py --assets assets --out site/CDG_LAE_Workshop_Hub.html --web-dir site
   ```
3. **Commit & push:** `git commit -am "..." && git push origin main` (GitHub Actions auto-builds and deploys live Pages in ~25 sec).

## Cost-Saving Rules
- **Skip Playwright PDF (`tools/verify_hub.py`) and Google Drive uploads** on normal content-revision rounds unless the user explicitly asks for final PDF verification or Drive sync.
- **Maintain 1:1 `tips.json` parity:** Every key in `src/tips.json` must appear in `data-tip="..."` across `src/ch0*.html` (and vice versa).
- **Mandatory guardrails:** Preserve `[TBC]` tags verbatim; uphold the Day-1 Railway ISR firewall; never expose internal doc names, bracket IDs (`[S#]`), asset filenames, or AI names (`qa_hub.py` blocks them); keep `00_logo_innology_aerovision` out of `assets/logos/` until mutual written sign-off.
