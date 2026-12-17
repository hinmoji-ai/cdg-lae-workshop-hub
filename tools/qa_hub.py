#!/usr/bin/env python3
"""
CDG LAE Workshop Hub — V2 Outcome-Based Fidelity, Zero-Leakage & Railway-Decoupling Gate.

  python qa_hub.py ../CDG_LAE_Workshop_Hub_16Dec2026.html

Checks (any failure exits non-zero and blocks publishing):
  1. Size <= 2.5 MB; zero external scripts/styles/fonts; every static <img> uses embedded data URI.
  2. Dual-View & Single-Data-Source integrity (#explore-view Ch00-05, #present-view 16+8, 1:1 tips.json).
  3. Zero internal/process/Section-4 regression leakage (AI names, filenames, draft rules, banned phrasing).
  4. Full Railway Decoupling: 0 Railway ISR / AAHK anywhere; 0 MTR / EMSD outside data-official-roster="true".
  5. Verified anchor facts & mirrored PDF URLs preserved faithfully.
"""
from __future__ import annotations

import argparse
import html as htmlmod
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC_DIR = HERE / "src" if (HERE / "src").is_dir() else HERE.parent / "src"
DATA_DIR = SRC_DIR / "data"
SIZE_BUDGET = int(2.5 * 1024 * 1024)

LEAK_PATTERNS = [
    (r"HTML Build Hint", "build hint"),
    (r"Sideline Drawer", "raw drawer syntax"),
    (r"\[HTML", "raw [HTML …] syntax"),
    (r"\[S\d+\]", "raw slide bracket ID"),
    (r"\[Pending Photo Slot\]", "legacy placeholder tag"),
    (r"open CITF PDF", "author to-do note"),
    (r"non-commercial hobby", "Cap. 448G misstatement"),
    (r"Mode 1 bare dry rental", "banned V1 Mode 1 phrasing"),
    (r"12-department", "Esri collaborator count regression"),
    (r"sister entit", "CARS/KDL sister-entity regression"),
    (r"CB\(2\)927/2026\(04\)", "unverified LegCo paper ref"),
    (r"edev20260707cb2-927-4-e\.pdf", "unverified LegCo paper URL"),
    (r"\b\d{2}_[A-Za-z0-9_]+\.(?:jpe?g|png|webp|svg)\b", "working image filename"),
    (r"\b(?:gov|pub|co)_[a-z_]+\b", "logo file stem"),
    (r"\b0[0-5]_(?:logo|concept|real)_", "asset file stem"),
    (r"(?i)\b(?:gemini|grok|antigravity|copilot|chatgpt|claude)\b", "AI tool name"),
    (r"\{\{(?:logo|photo|hero|has|disclaimer|group):", "unresolved template token"),
    (r"Content Bank|Asset Manifest|Folder Guide|Playbook", "internal document name"),
    (r"build_hub|qa_hub|verify_hub|render_v2|\.drive_cache|hub_template", "build tooling name"),
    (r"Source 0[123]|Patch Brief|REVIEW_AND_PATCH|_?PATCH_WAVE\d+(?:_\d+)?", "internal working brief/source name"),
    (r"Phantom 4 RTK", "fabricated PA20-066 product"),
    (r"Cap\. C\b", "statutory typo (Cat. C)"),
    (r"after 14 Dec", "stale logo quarantine date"),
    (r"~3–5 min", "invented Sparky runtime claim"),
    (r"HK\$30k–\$80k", "invented Gate 2 budget band"),
    (r"HK\$25k–\$45k", "invented Case A clearance fee"),
    (r"HK\$35k–\$75k", "invented Case C dossier fee"),
    (r"(?:≥\s*HK\$500k|HK\$500k\s+gross)", "invented commercial HK$500k hurdle/vignette"),
]

# Verified V2.1 anchor facts (including extracted CITF PDF prices, 30 Nov 2026 169 AOP counts, and V2.1 guards)
KEY_FIGURES = [
    "HK$22,098,000.00", "HK$22.1M", "169", "#114", "#166", "#96", "#49", "#58", "#88", "#4", "#13", "#167",
    "Over 180", "38", "29+", "HK$7,800+", "HK$10,800+", "HK$900/day", "HK$1,500/day",
    "HK$10M", "HK$6M", "HK$1.5M", "HK$2.5M", "70% standard", "80% for SMEs",
    "12 cumulative months", "HK$1M", "661",
    "PA26-041", "PA26-132", "PA26-085", "PA26-159", "PA25-014", "PA23-019", "PA26-005", "PA21-018",
    "PA20-066", "PA20-087", "PA26-105", "PA25-006", "Z-Lab librid 6", "SP1-MKIV", "HK$6,400/set", "HK$2,000/mo",
    "HK$38,000", "HK$18,590/mo", "HK$6,900", "HK$500k", "HK$700k", "HK$100k/mo",
    "HK$607,988", "HK$681,588", "HK$146,250", "HK$280k", "HK$750k", "HK$1.15M",
    "Month-13", "DJI Dock 4", "Matrice 5TD", "25-second", "~6–10 wks",
    "Black-Box Scoring", "Staged Reciprocal Sharing", "Weekly Senior Engineering", "No-Claims Bonus",
    "AC-002", "AC-005", "AC-006", "AC-013", "AC-014", "AC-015", "AC-016", "AC-017",
    "L.N. 82 of 2025", "L.N. 83 of 2025", "Cap. 448G", "Cap. 448C", "Cap. 41", "Cap. 486", "1430–1444 MHz",
    "SUP 30/26", "SUP 23/26", "CB(2)927/2026(03)", "CE 18/2026",
    "1N4PO9FhcrBc7AdQ96M66aJdutKwWk6mZ", "1PFKgfvc0PZP4Fq4SOPX9V5U_nvqqef2c", "1iivMaQYeGL7zZPa0JfxmCQoE9JPudgn4",
    "深交规〔2025〕10号", "280k sorties", "一飛多用", "華設低空科技集團",
    "Mannings–SMEDI", "HK$5 million", "HK$15M", "HK$20M", "HK$39M", "HK$100,000",
    "SORA 2.5", "RSS", "6–8", "Cat. A2", "No-Go for Day-1 own fleet", "Scenario A", "Scenario B", "Scenario C",
]


def visible_source(page: str) -> str:
    return re.sub(r"data:[a-z+/.-]+;base64,[A-Za-z0-9+/=]+", "data:…", page)


def strip_official_rosters(page: str) -> str:
    """Remove DOM blocks explicitly marked data-official-roster='true' for strict Railway Decoupling checks."""
    out = page
    out = re.sub(r'<tr\b[^>]*data-official-roster="true"[^>]*>.*?</tr>', "", out, flags=re.S)
    out = re.sub(r'<div\b[^>]*data-official-roster="true"[^>]*>.*?</div>(?=\s*</template>)', "", out, flags=re.S)
    return out


def run(path: Path, bank: Path | None = None) -> bool:
    page = path.read_text(encoding="utf-8")
    size = len(page.encode("utf-8"))
    fails: list[str] = []

    # 1. Offline & Asset Safety
    if size > SIZE_BUDGET:
        fails.append(f"file is {size / 1048576:.2f} MB (> 2.50 MB)")
    for pat, what in [
        (r"<script[^>]+src=", "external <script src>"),
        (r"<link[^>]+rel=\"?stylesheet", "external stylesheet"),
        (r"@import", "CSS @import"),
        (r"url\(\s*['\"]?https?:", "remote CSS url()"),
        (r"<(?:img|source|iframe|video|audio)[^>]+src=\"(?!data:)", "non-embedded media src"),
        (r'decoding="async"', "async decoding on base64 image"),
    ]:
        if re.search(pat, page, flags=re.I):
            fails.append(f"offline/media: {what} found")
    for m in re.finditer(r"<img\b[^>]*>", page):
        if 'src="data:' not in m.group(0):
            fails.append("an <img> without an embedded data URI")
            break

    # 2. Structural Dual-View, noindex & 1:1 tips.json Integrity
    if '<meta name="robots" content="noindex, nofollow">' not in page:
        fails.append("missing <meta name=\"robots\" content=\"noindex, nofollow\"> in <head>")
    if 'id="explore-view"' not in page or 'id="present-view"' not in page:
        fails.append("missing Dual-Mode #explore-view or #present-view container")
    ch_cnt = len(re.findall(r'<section id="ch[0-5]"', page))
    if ch_cnt != 6:
        fails.append(f"expected 6 Explore chapters (#ch0..#ch5), found {ch_cnt}")
    core_beats = len(re.findall(r'class="pres-beat[^"]*"\s+data-rail="core"', page))
    deep_beats = len(re.findall(r'class="pres-beat[^"]*"\s+data-rail="deep"', page))
    if core_beats != 16 or deep_beats != 8:
        fails.append(f"expected 16 Core + 8 Deep-Dive beats, found {core_beats} core / {deep_beats} deep")
    hero_imgs = len(re.findall(r'<img class="hero-img"', page))
    if hero_imgs != 6:
        fails.append(f"expected 6 embedded .hero-img figures, found {hero_imgs}")

    # Verify V2.1 inline SVG upgrades & Deep-Dive D2/D3 completeness
    for svg_id in ("two-engines", "pricing-bars", "dock-silhouettes", "innology-boundary", "cashflow-lanes"):
        if f'data-svg="{svg_id}"' not in page:
            fails.append(f"missing inline SVG schematic: {svg_id}")
    d2_m = re.search(r'<article[^>]*data-beat-id="D2"[^>]*>(.*?)</article>', page, flags=re.S)
    if not d2_m:
        fails.append("missing [DEEP D2] beat")
    else:
        d2_txt = htmlmod.unescape(d2_m.group(1))
        for tok in ("#114", "#166", "#49", "#4", "#13", "#167", "#29", "#67", "#21", "Northern Metropolis"):
            if tok not in d2_txt:
                fails.append(f"[DEEP D2] missing AOP/SUP30 token: {tok}")
    d3_m = re.search(r'<article[^>]*data-beat-id="D3"[^>]*>(.*?)</article>', page, flags=re.S)
    if not d3_m:
        fails.append("missing [DEEP D3] beat")
    else:
        d3_txt = htmlmod.unescape(d3_m.group(1))
        for ref in ("AOP List", "AC-002", "AC-005", "AC-006", "AC-013", "AC-014", "AC-015", "AC-016", "AC-017", "CAD SRD", "SUP 30/26"):
            if ref not in d3_txt:
                fails.append(f"[DEEP D3] missing CAD/AIS document: {ref}")

    tips_path = DATA_DIR / "tips.json"
    if tips_path.exists():
        tip_keys = set(json.loads(tips_path.read_text(encoding="utf-8")).keys())
        used_tips = set(re.findall(r'data-tip="([^"]+)"', page))
        missing = sorted(tip_keys - used_tips)
        extra = sorted(used_tips - tip_keys)
        if missing:
            fails.append(f"1:1 tips parity: {len(missing)} keys unused in DOM ({missing[:5]})")
        if extra:
            fails.append(f"1:1 tips parity: {len(extra)} broken data-tip keys ({extra[:5]})")

    # 3. Leakage Patterns & Commercial Section HK$500k Guard
    src = visible_source(page)
    for pat, what in LEAK_PATTERNS:
        hit = re.search(pat, src)
        if hit:
            ctx = src[max(0, hit.start() - 35): hit.end() + 35].replace("\n", " ")
            fails.append(f"leakage ({what}): …{ctx}…")
    for sec_pat, label in [
        (r'<section id="ch4".*?</section>', "Ch 04"),
        (r'<section id="ch5".*?</section>', "Ch 05"),
    ]:
        sec_m = re.search(sec_pat, src, flags=re.S)
        if sec_m and re.search(r"HK\$500k", sec_m.group(0)):
            fails.append(f"invented commercial HK$500k leaked into {label}")
    for bid in ("C09", "C10", "C11", "C12", "C13", "C14", "C15", "C16", "D6", "D7", "D8"):
        bm = re.search(rf'<article[^>]*data-beat-id="{bid}"[^>]*>.*?</article>', src, flags=re.S)
        if bm and re.search(r"HK\$500k", bm.group(0)):
            fails.append(f"invented commercial HK$500k leaked into Present beat {bid}")

    # 4. Full Railway Decoupling Guard
    for global_ban in (r"Railway ISR", r"\bAAHK\b"):
        hit = re.search(global_ban, src)
        if hit:
            ctx = src[max(0, hit.start() - 35): hit.end() + 35].replace("\n", " ")
            fails.append(f"railway decoupling ({global_ban}): …{ctx}…")
    decoupled = strip_official_rosters(src)
    for official_only in (r"\bMTR\b", r"\bEMSD\b"):
        hit = re.search(official_only, decoupled)
        if hit:
            ctx = decoupled[max(0, hit.start() - 35): hit.end() + 35].replace("\n", " ")
            fails.append(f"non-roster railway ref ({official_only}): …{ctx}…")

    # 5. Anchor Figures Fidelity
    text = htmlmod.unescape(page)
    for fig in KEY_FIGURES:
        if fig not in text:
            fails.append(f"fidelity: key figure missing: {fig!r}")

    # Verify Objective Ch03 does NOT contain CDG dock strategy (belongs cleanly in Ch05)
    ch3_m = re.search(r'<section id="ch3".*?</section>', page, flags=re.S)
    if ch3_m and "5-Point Nanjing HQ" in ch3_m.group(0):
        fails.append("placement error: 5-Point Nanjing HQ DD found in objective Ch 03 instead of Ch 05")

    print(
        f"\nQA V2.1  size {size / 1048576:.2f} MB  ·  6 Chapters  ·  {core_beats}+{deep_beats} Present Beats  ·  "
        f"{hero_imgs} Hero WebPs  ·  {len(KEY_FIGURES)} anchor figures  ·  {len(LEAK_PATTERNS)} leak rules"
    )
    for f in fails:
        print("  FAIL", f)
    print("QA PASSED" if not fails else f"QA FAILED ({len(fails)})")
    return not fails


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("html", type=Path)
    ap.add_argument("--content-bank", type=Path, default=None)
    a = ap.parse_args()
    sys.exit(0 if run(a.html, a.content_bank) else 1)
