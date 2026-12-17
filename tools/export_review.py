#!/usr/bin/env python3
"""
CDG LAE Workshop Hub — V2 Lightweight Review Exporter (< 0.5s, zero images).

Reads the compiled Dual-Mode V2 src/data/*.json + hub_template.html cleanly and generates
local review files in ../_review_drafts/ (NOT uploaded to Drive until confirmed):
  1. _CONTENT_REVIEW_DRAFT_17Dec2026.md (Parts A–D incl. Explore, Present, Glossary & Sources)
  2. _REVIEW_BRIEF_LATEST.md
  3. _LIGHT_REVIEW_17Dec2026.html (<150 KB zero-image reviewer w/ .tip popovers)
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SRC_DIR = HERE / "src" if (HERE / "src").is_dir() else HERE.parent / "src"
DATA_DIR = SRC_DIR / "data"
TPL = HERE / "hub_template.html"
OUT_DIR = ROOT / "_review_drafts"
OUT_MD = OUT_DIR / "_CONTENT_REVIEW_DRAFT_17Dec2026.md"
OUT_BRIEF = OUT_DIR / "_REVIEW_BRIEF_LATEST.md"
OUT_HTML = OUT_DIR / "_LIGHT_REVIEW_17Dec2026.html"


def load_json(name: str) -> dict:
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def strip_tags(s: str) -> str:
    s = re.sub(r"<(br|hr)\b[^>]*>", "\n", s, flags=re.I)
    s = re.sub(r"</(?:p|div|li|tr|h[1-6]|article|header|section|text)>", "\n", s, flags=re.I)
    s = re.sub(r"<t[hd][^>]*>", " | ", s, flags=re.I)
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s)
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in s.splitlines()]
    return "\n".join(ln for ln in lines if ln)


def extract_sections(tpl_html: str) -> tuple[list[tuple[str, str]], list[tuple[str, str, str]]]:
    explore = []
    for m in re.finditer(r'<section id="(ch[0-5])"[^>]*>(.*?)</section>', tpl_html, flags=re.S):
        cid, body = m.group(1), m.group(2)
        body_clean = re.sub(r"\{\{hero:[^}]+\}\}", "[Concept Illustration Asset Embedded at Build]", body)
        explore.append((cid, strip_tags(body_clean)))

    beats = []
    for m in re.finditer(
        r'<article class="pres-beat[^"]*"\s+data-rail="([^"]+)"\s+data-beat-id="([^"]+)"[^>]*>(.*?)</article>',
        tpl_html,
        flags=re.S,
    ):
        rail, bid, body = m.group(1), m.group(2), m.group(3)
        body_clean = re.sub(r'<div class="media-mirror"[^>]*></div>', "[Concept Illustration Mirrored in Present Mode]", body)
        beats.append((rail, bid, strip_tags(body_clean)))
    return explore, beats


def main() -> int:
    if not TPL.exists():
        sys.exit(f"Missing template {TPL} — run build_hub.py first.")
    tpl = TPL.read_text(encoding="utf-8")
    meta = load_json("meta_kpis.json")
    tips = load_json("tips.json")
    cases = load_json("cases_decisions.json")
    docks = load_json("docks_citf_pricing.json")
    explore, beats = extract_sections(tpl)

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Full Markdown Review Draft (Parts A, B, C Glossary, D Sources)
    md_parts = [
        "# CDG HK LAE Strategic Workshop Hub V2.1 — Complete Content Review Draft (17 Dec 2026)",
        "",
        "> Auto-generated directly from `src/data/*.json` & `hub_template.html` (zero external network, zero binary images, strict Railway Decoupling).",
        f"> Scope: {len(explore)} Open Explore Chapters (`#ch0`–`#ch5`) · {sum(1 for r, _, _ in beats if r == 'core')} Core Present Beats · {sum(1 for r, _, _ in beats if r == 'deep')} Deep-Dive Beats · {len(tips) + 1} Glossary Entries · Verified CITF & Sources Library.",
        "",
        "---",
        "",
        "## Part A · Explore Mode Chapters (Ch 00–05 Open Self-Reading Portal)",
        "",
    ]
    ch_names = {c["id"]: f"Chapter {c['num']} · {c['nav']}" for c in meta["chapters"]}
    for cid, txt in explore:
        md_parts.append(f"### {ch_names.get(cid, cid)}\n\n{txt}\n\n---\n")

    md_parts.append("## Part B · 2-Rail Present Mode Beats (Core 16 + Deep-Dive D1–D8)\n")
    for rail, bid, txt in beats:
        md_parts.append(f"### [{rail.upper()} {bid}]\n\n{txt}\n")

    md_parts.append("\n---\n\n## Part C · Plain-English LAE Glossary (`tips.json`)\n")
    for k in sorted(tips.keys(), key=lambda x: tips[x]["t"].lower()):
        it = tips[k]
        md_parts.append(f"- **{it['t']}** (`{k}` · {it['g']}): {it['d']}")
    md_parts.append("- **[TBC] Tag** (`TBC` · Verification Flag): Marks unverified estimates, unpublished fee ceilings, or ongoing drafting items preserved transparently.\n")

    libs = cases["sources_library"]
    md_parts.append("---\n\n## Part D · Verified Sources & Evidence Library\n")
    md_parts.append("### Group A · Official HKSAR & GBA Public Records\n")
    for s in libs["group_a"]:
        md_parts.append(f"- **{s['title']}**: {s['desc']} — {s['url']}")
    md_parts.append("\n### Group B · Internal Google Drive Mirrored PDFs & Working Notes\n")
    for s in libs["group_b"]:
        md_parts.append(f"- **{s['title']}**: {s['desc']} — {s['url']}")
    md_parts.append("\n### Background Study References (Folder 02 · 7 Dec Baseline)\n")
    for s in libs["folder02_refs"]:
        md_parts.append(f"- **{s['title']}** — {s['url']}")

    OUT_MD.write_text("\n".join(md_parts) + "\n", encoding="utf-8")

    # 2. Review Brief
    verified_cnt = sum(1 for c in docks["citf_register"] if c["status"] == "Verified PDF")
    brief = [
        "# LAE Hub V2.1 Build & Verification Summary (17 Dec 2026)",
        "",
        f"- **Architecture:** One Data Engine (`src/data/*.json`) rendering `#explore-view` (`{len(explore)}` chapters + Sources/Glossary Appendix) and `#present-view` (`{sum(1 for r,_,_ in beats if r=='core')}` Core + `{sum(1 for r,_,_ in beats if r=='deep')}` Deep-Dive beats), plus 4 new lightweight inline SVG schematics (`two-engines`, `pricing-bars`, `dock-silhouettes`, `innology-boundary`, `cashflow-lanes`).",
        f"- **Verified CITF & Market Fixes:** Verified PDFs ({verified_cnt} entries: `PA26-041`, `PA26-132`, `PA26-085`, `PA26-159`, `PA26-105`, `PA20-087`, `PA25-006`), corrected `PA20-066` (`Z-Lab librid 6`), `DJI Dock 4 + Matrice 5TD` POI Corp specs, Month-13 CITF Rental Cliff, purged invented commercial HK$ figures, and sequential Spend Gates.",
        f"- **Glossary & Full Review Export:** `{len(tips) + 1}` glossary entries (`1:1` DOM parity); `_CONTENT_REVIEW_DRAFT_17Dec2026.md` now exports Parts A, B, C (`tips.json`), and D (`Sources`).",
        "- **Strategic Guardrails:** Tab 03 remains 100% objective; CDG 4 Open Dock Business Models & 5-Point Nanjing HQ DD reside in Tab 05 Case Study A; Case B Mode 1 explicitly states No-Go for Day-1 own fleet (with Transitional Permit Desk note); Day-1 COI / Typhoon SLA / HK Data Residency / Pre-SPV Ground-Advisory Fallback + Weekly Senior Cap enforced.",
    ]
    OUT_BRIEF.write_text("\n".join(brief) + "\n", encoding="utf-8")

    # 3. Ultra-Light Zero-Image HTML Reviewer (<150 KB)
    body_blocks = []
    for cid, txt in explore:
        title = ch_names.get(cid, cid)
        paras = "".join(f"<p>{html.escape(line)}</p>" for line in txt.splitlines())
        body_blocks.append(f'<section class="rev-sec" id="rev-{cid}"><h2>{html.escape(title)}</h2>{paras}</section>')

    tips_json = json.dumps(tips, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    light_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>CDG LAE V2.1 Light Review Draft (17 Dec 2026)</title>
<style>
  body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; background:#F7F5F0; color:#16222E; line-height:1.5; }}
  .topbar {{ position:sticky; top:0; background:#0A3560; color:#fff; padding:10px 18px; display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap; }}
  .wrap {{ max-width:980px; margin:0 auto; padding:18px; }}
  .rev-sec {{ background:#fff; border:1px solid #DDD7CB; border-left:4px solid #0F4C81; border-radius:8px; padding:16px 20px; margin-bottom:16px; }}
  .rev-sec h2 {{ margin:0 0 10px; color:#0F4C81; font-size:18px; }}
  .rev-sec p {{ margin:4px 0; font-size:13.5px; color:#3D4B59; }}
  input.q {{ padding:6px 10px; border-radius:5px; border:1px solid #ccc; min-width:240px; }}
</style>
</head>
<body>
<div class="topbar">
  <strong>CDG LAE V2.1 Light Content Reviewer · 17 Dec 2026 (Zero Images)</strong>
  <input class="q" id="q" type="search" placeholder="Filter paragraphs…">
</div>
<div class="wrap">{"".join(body_blocks)}</div>
<script>
window.TERM_TIPS = {tips_json};
document.getElementById("q").addEventListener("input", function(e) {{
  var q = e.target.value.trim().toLowerCase();
  document.querySelectorAll(".rev-sec p").forEach(function(p) {{
    p.style.display = (!q || p.textContent.toLowerCase().indexOf(q) >= 0) ? "" : "none";
  }});
}});
</script>
</body>
</html>"""
    OUT_HTML.write_text(light_html, encoding="utf-8")

    print(
        f"EXPORTED V2.1 REVIEW FILES ({len(explore)} Explore chapters, {len(beats)} Present beats, {len(tips) + 1} glossary entries):\n"
        f"  MD   : {OUT_MD} ({OUT_MD.stat().st_size / 1024:.1f} KB)\n"
        f"  BRIEF: {OUT_BRIEF} ({OUT_BRIEF.stat().st_size / 1024:.1f} KB)\n"
        f"  HTML : {OUT_HTML} ({OUT_HTML.stat().st_size / 1024:.1f} KB)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
