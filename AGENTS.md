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

## Writing Taste & HK Civil Engineer Readability
- **Audience & Flow:** Written for CEO Ivy Kong and experienced HK civil/built-environment leads (smart commercial/technical readers, not aviation specialists). Maintain strict objective neutrality across **Chapters 01–03** (market & statutory facts only, no early Case Study A–D or Innology plugs); introduce CDG's fit, guardrails, worked **Case Studies A–D**, and **Opportunity E** only in **Chapters 04–05**.
- **Plain-English HK Analogies (explain on first mention):**
  - **CAD AOP** ≈ *Buildings Dept Registered Specialist Contractor (RSC) company licence*
  - **CAD Advisory Circulars (`AC-002`–`AC-017`)** ≈ *BD Practice Notes (PNAPs)*
  - **Sky-Only Scope** → *CAD clears only the sky; BD, FSD, LandsD, DMC, and PDPO clearances remain separate*
  - **Wet-Charter Operator** → *all-in licensed subcontractor (insured drone + crew)*
  - **Virtual Drone Airline (Case Study B)** → *Design-and-Build / Turnkey Main Contractor*
  - **Dynamic CAD SRDs (2027)** ≈ *operating Practice Notes updatable without re-passing primary law*
- **Unified Terms & Anti-Jargon:** Always use `Case Study A–D`, `Gate 1–3`, `ISR = Independent Safety Review`, `open engineering & compliance gap`, `chartered civil defect review / RSS-ready inspection records`, `6–8 structured discovery conversations`, and Direct `5+1` categories. Never re-introduce retired slang (`seam`, `smell-test`, `MOU Museums`, `consultancy gravity`, `Resident-Engineer`). Follow the **Single Home Slide Rule** (cross-reference instead of duplicating heavy proof blocks).

## Strategic & Evidence Red Lines
- **Core Boundaries:** Standalone asset-light LAE business line (not hourly consultancy extension); HK-first execution (never Shenzhen price wars); build strictly on HK non-subsidy levers (Sandboxes, 2028 SLATMS, HK$1B CITF, ≥15 Cap. 41 insurers, I&T co-investment, HKECIC/BUD); gate across **Gate 1 (HK$0 CapEx)** → **Gate 2 (client-funded non-railway pilot)** → **Gate 3 (ring-fenced SPV)**.
- **Firewalls & Partners:** Enforce Day-1 **Railway ISR COI firewall** & **Pre-SPV Pilot #1 liability gate**; keep clean separation from E&M/DC work; CSCEC is competitor only; CARS/KDL/Pypun remain external rail/civil partners; parent `華設低空科技集團` is strictly optional; **Innology / ATL / ring-fenced third-entity `"Sparky"` `[TBC]`** teaming is **in motion** (note early V1 non-construction gaps, written third-entity IP boundary `[TBC]`, optional **mid-to-late Feb 2027** seminar path, keep `00_logo_innology_aerovision` out of `assets/logos/` until mutual written sign-off).
- **Verified Statutory Hygiene:** `≤150 kg` under **L.N. 82 of 2025 (Cap. 448G)** is risk-based (never "non-commercial hobby") with bodily-injury-only mandatory insurance (zero property/glass/hull cover); `>150 kg` under **L.N. 83 (Cap. 448C)**; separate `AC-016` pre-install **RF interference survey** from Sandbox **OFCA 1.4 GHz C2 licence**; Esri shared platform = **12 collaborators (9 HKSAR govt depts + 3 partners)**; **NEVER cite unverified `CB(2)927/2026(04)` / `edev20260707cb2-927-4-e.pdf`**. Never invent HK TAMs, rates, or margins; keep `[TBC]` markers verbatim.

## Ultra-Low-Token Update Loop (Default)
1. **Read & edit only the 1–2 `src/` files** matching `[S#]` / `[D-*]`. Whenever standing rules change, update `AGENTS.md`, `REVIEW_BRIEF.md`, and `lae-hub-maintainer` together.
2. **Verify locally (~1.5 sec):**
   ```bash
   python3 - <<'PY'
   import json, pathlib, re
   src = pathlib.Path("src")
   tips = set(json.loads((src / "tips.json").read_text(encoding="utf-8")))
   used = set()
   for p in sorted(src.glob("ch0*.html")):
       used.update(re.findall(r'data-tip="([A-Z0-9_]+)"', p.read_text(encoding="utf-8")))
   assert not (used - tips) and not (tips - used), f"Mismatch: missing={sorted(used - tips)}, unused={sorted(tips - used)}"
   print(f"TIPS PARITY OK: {len(tips)}/{len(used)}")
   PY
   python3 tools/build_hub.py --assets assets --out site/CDG_LAE_Workshop_Hub.html --web-dir site
   ```
3. **Commit & push:** `git add -A && git commit -m "..." && git push origin main` (Pages auto-deploys `/`, `/CDG_LAE_Workshop_Hub.html`, `/review/`, `/review/draft.md`, `/review/brief.md` in ~30 sec).
4. **Skip Playwright PDF (`tools/verify_hub.py`) and Google Drive uploads** unless the user explicitly asks for `"final workshop freeze"` or Drive sync. Maintain `0` `qa_hub.py` leakage failures and `1:1` `tips.json` parity (`89/89`).

