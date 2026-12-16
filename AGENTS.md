# CDG LAE Workshop Hub V2 — Low-Token Maintenance Guide

## Dual-Mode V2 Architecture (`src/` + `tools/`)
One data engine drives both **Explore View** (`#ch0`–`#ch5`, open portal + Reading Pack Appendix) and **2-Rail Guided Present Mode** (`16` Core beats + `8` Deep-Dive detours `D1–D8`), compiled into a single offline-safe HTML (`<= 2.5 MB`, `<meta name="robots" content="noindex, nofollow">`):

| Target | File | Contents |
|---|---|---|
| Overview, KPIs, 3-Tier Ladder, SZ vs. HK | [`src/data/meta_kpis.json`](src/data/meta_kpis.json) | 6 chapter tabs, Fast-Track, Hero KPIs, Batch 1 vs. X, Public-Works anchors |
| Ecosystem, AOPs, Sandbox X (Ch 01) | [`src/data/ecosystem.json`](src/data/ecosystem.json) | Direct `5+1`, 6 Archetypes quadrant coords, 34 AOP serials, 38 Sandbox X & SUP 30/26 |
| CAD Circulars, Statutes & Insurance (Ch 02) | [`src/data/regulatory.json`](src/data/regulatory.json) | 11 mirrored CAD/AIS PDF links, Cap. 448G/41 floors & gaps, 12 milestones, 3 UTM scenarios |
| Objective Docks, CITF & Pricing (Ch 03) | [`src/data/docks_citf_pricing.json`](src/data/docks_citf_pricing.json) | 100% objective rate ladder, 5 dock topologies, 2026 CITF rules & PA26-041/132/085/159 PDFs |
| CDG × Innology Plan & Lean AOP (Ch 04) | [`src/data/innology_plan.json`](src/data/innology_plan.json) | 3-entity model (`ATL`, `Innology`, `Sparky` `[TBC]`), 3 pillars incl. Q1–Q2 2027 lean Cat. A2 AOP, Gates 0–4 |
| Case Studies A–D+E, Docks & Room Calls (Ch 05) | [`src/data/cases_decisions.json`](src/data/cases_decisions.json) | Decoupled red lines, 8-model scorecard, Case A Open Docks & 5-pt HQ DD, Mode 1 No-Go, Cashflow, Decisions |
| Inline Dictionary (`91` terms) | [`src/data/tips.json`](src/data/tips.json) | 1:1 DOM parity across `.tip` popovers and printable Auto-Glossary |
| Dual-View Template Compiler | [`tools/render_v2.py`](tools/render_v2.py) | Compiles JSONs + CSS + JS with nested-button safety and neutral slot IDs |
| Styling & Interactivity | [`src/styles.css`](src/styles.css), [`src/app.js`](src/app.js) | Editorial palette (`#F7F5F0`, `#0F4C81`), `Core`/`Full` Dual Print-to-PDF, 2-Rail Present HUD, checklist sync |

## Hard Strategy, Neutrality & QA Rules
- **Ch 01–03 Neutrality:** Chapters `01–03` (including `03 Docks, CITF & Pricing`) remain 100% objective market/regulatory/CITF baseline. All CDG dock strategy & 5-point Nanjing HQ DD live in Chapter `05` (Case Study A).
- **Full Railway Decoupling:** Zero `Railway ISR` or `AAHK` framing anywhere. Replace with corporate ring-fencing & Day-1 independent-checking COI screening across clients AND vendors, migrating to Gate 3 SPV with a standing Pre-SPV Ground-Advisory-Only Fallback. Third-party `MTR` / `EMSD` names appear strictly inside `data-official-roster="true"` official HKSAR register rows.
- **Mode 1 & Phase 1 Honesty:** Case Study B Mode 1 is explicitly **No-Go for Day-1 own fleet** (zero buying or leasing commercial fleets in Phase 1), strictly separated from the HK$0-CapEx Q1–Q2 2027 lean Cat. A2 (`<7 kg`) CAD AOP listing trial (`AC-002`/`005`/`006`). Hold Innology/Aerovision logos out of `assets/logos/` until written sign-off.
- **Public Web Safety:** Keep `<meta name="robots" content="noindex, nofollow">` in `<head>`, do NOT add `robots.txt` `Disallow`, and do NOT publish plaintext `/review/*.md` files to GitHub Pages.

## Build & Deploy Loop
```bash
rm -rf site && mkdir -p site
python3 tools/build_hub.py --assets assets --out site/index.html
touch site/.nojekyll
```
Push minor edits to `main`; run `tools/verify_hub.py` + `tools/export_review.py` + Google Drive Folder 01 sync only on milestone freezes.
