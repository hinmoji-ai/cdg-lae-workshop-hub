#!/usr/bin/env python3
"""
CDG LAE Workshop Hub — content fidelity, zero-leakage and offline-safety gate.

  python qa_hub.py ../CDG_LAE_Workshop_Hub_12Dec2026.html [--content-bank content_bank.md]

Checks (any failure exits non-zero and blocks publishing):
  1. Size ≤ 2.5 MB; no external scripts/styles/fonts; every <img> is an embedded data URI.
  2. Zero leakage: build hints, raw drawer syntax, working filenames, internal doc names,
     AI tool names, unresolved template tokens.
  3. Fidelity vs. the Content Bank export (when supplied): every source URL present,
     [TBC]-type markers per module ≥ the Content Bank count, key verified figures present.
"""
from __future__ import annotations

import argparse
import html as htmlmod
import re
import sys
from pathlib import Path

SIZE_BUDGET = int(2.5 * 1024 * 1024)

LEAK_PATTERNS = [
    (r"HTML Build Hint", "build hint"),
    (r"Sideline Drawer", "raw drawer syntax"),
    (r"\[HTML", "raw [HTML …] syntax"),
    (r"\[S\d+\]", "raw slide bracket ID"),
    (r"open CITF PDF", "author to-do note"),
    (r"non-commercial hobby", "Cap. 448G misstatement"),
    (r"edev20260707cb2-927-4-e\.pdf", "unverified LegCo paper URL"),
    (r"\b\d{2}_[A-Za-z0-9_]+\.(?:jpe?g|png|webp|svg)\b", "working image filename"),
    (r"\b(?:gov|pub|co)_[a-z_]+\b", "logo file stem"),
    (r"\b0[0-5]_(?:logo|concept|real)_", "asset file stem"),
    (r"(?i)\b(?:gemini|grok|antigravity|copilot|chatgpt|claude)\b", "AI tool name"),
    (r"\{\{(?:logo|photo|hero|has|disclaimer|group):", "unresolved template token"),
    (r"Content Bank|Asset Manifest|Folder Guide|Playbook", "internal document name"),
    (r"build_hub|qa_hub|verify_hub|\.drive_cache|hub_template", "build tooling name"),
    (r"Source 0[123]|Patch Brief|REVIEW_AND_PATCH|_?PATCH_WAVE\d+(?:_\d+)?", "internal working brief/source name"),
]

# Verified anchor facts that must survive into the hub verbatim.
KEY_FIGURES = [
    "HK$22,098,000.00", "HK$22.1M", "over 180", "33 Batch 1", "38 Sandbox X", "29+", "165",
    "HK$7,800+", "HK$10,800+", "HK$1,500/day", "HK$10M", "HK$6M", "HK$1.5M", "HK$2.5M", "HK$7.5M",
    "70% standard", "80% for SMEs", "12 cumulative months", "HK$1M per company", "661 Products",
    "HK$500k", "HK$700k", "HK$100k", "HK$15M", "HK$20M", "HK$39M", "65 kg", "6 km", "07:00–19:00",
    "PA26-132", "PA26-041", "PA26-085", "PA26-159", "PA25-014", "PA23-019", "PA26-005", "PA21-018",
    "AC-002", "AC-003", "AC-004", "AC-005", "AC-007", "AC-013", "AC-014", "AC-015", "AC-016", "AC-017",
    "L.N. 82 of 2025", "L.N. 83 of 2025", "Cap. 448G", "Cap. 448C", "1430–1444 MHz",
    "SUP 30/26", "SUP 23/26", "CB(2)927/2026(03)", "CE 18/2026",
    "20 Mar 2025", "18 Jul 2025", "27 Oct 2025", "23 Oct 2026", "11 Dec 2026", "17 Nov 2026",
    "29 Oct 2026 – 28 Oct 2028", "24 Apr 2026", "26 Jan 2026", "31 Jul 2026", "1 May 2026",
    "#58", "#88", "#113", "#165", "#95", "#49", "粵府办〔2024〕6号", "RMB 300B", "低空經濟出海示範合規基地",
    "一飛多用", "華設低空科技集團", "Mannings–SMEDI", "HK$10B", "≥15", "15 UTM", "6 shared-platform",
    "13 other", "4 unconventional aircraft", "HK$1B",
    "1 June 2022", "HK$100,000", "HK$5 million", "Cap. 41", "Cap. 486",
    "Part IXA", "LCQ19", "LCQ21", "PCPD", "bodily injury",
    "Scenario A", "Scenario B", "Scenario C", "2029", "Airspace Software",
    "55%+", "Low Crowding",
]

MARKER_RE = re.compile(r"\[[^\[\]\n]*TBC[^\[\]\n]*\]")


def visible_source(page: str) -> str:
    """Whole document minus embedded data URIs (scripts/styles stay in: stricter)."""
    return re.sub(r"data:[a-z+/.-]+;base64,[A-Za-z0-9+/=]+", "data:…", page)


def bank_sections(md: str) -> dict[int, str]:
    md = md.replace("\\[", "[").replace("\\]", "]")
    parts = re.split(r"(?m)^# \*\*", md)
    out: dict[int, str] = {}
    for p in parts:
        m = re.match(r"Module (\d)", p)
        if m:
            out[int(m.group(1))] = p
        elif p.startswith("Front Door"):
            out[0] = p
    return out


def hub_sections(page: str) -> dict[int, str]:
    out: dict[int, str] = {}
    idx = [(m.start(), int(m.group(1))) for m in re.finditer(r'data-module="(\d)"', page)]
    for i, (start, n) in enumerate(idx):
        end = idx[i + 1][0] if i + 1 < len(idx) else len(page)
        out[n] = out.get(n, "") + page[start:end]
    return out


def run(path: Path, bank: Path | None, allow_local_img: bool = False) -> bool:
    page = path.read_text(encoding="utf-8")
    size = len(page.encode("utf-8"))
    fails: list[str] = []
    warns: list[str] = []

    # 1. size + offline safety
    if size > SIZE_BUDGET:
        fails.append(f"file is {size / 1048576:.2f} MB (> 2.5 MB)")
    media_pat = (
        r"<(?:img|source|iframe|video|audio)[^>]+src=\"(?!(?:data:|img/fig-[0-9a-f]{8}\.(?:webp|png|svg)\"))"
        if allow_local_img
        else r"<(?:img|source|iframe|video|audio)[^>]+src=\"(?!data:)"
    )
    for pat, what in [
        (r"<script[^>]+src=", "external <script src>"),
        (r"<link[^>]+rel=\"?stylesheet", "external stylesheet"),
        (r"@import", "CSS @import"),
        (r"url\(\s*['\"]?https?:", "remote CSS url()"),
        (media_pat, "non-embedded media src"),
    ]:
        if re.search(pat, page, flags=re.I):
            fails.append(f"offline: {what} found")
    for m in re.finditer(r"<img\b[^>]*>", page):
        tag = m.group(0)
        ok_src = ('src="data:' in tag) or (
            allow_local_img and bool(re.search(r'src="img/fig-[0-9a-f]{8}\.(?:webp|png|svg)"', tag))
        )
        if not ok_src:
            fails.append("an <img> without an embedded data URI" if not allow_local_img else "an <img> with invalid src")
            break

    # 2. leakage
    src = visible_source(page)
    for pat, what in LEAK_PATTERNS:
        hit = re.search(pat, src)
        if hit:
            ctx = src[max(0, hit.start() - 40): hit.end() + 40].replace("\n", " ")
            fails.append(f"leakage ({what}): …{ctx}…")

    # 3. fidelity
    text = htmlmod.unescape(page)
    for fig in KEY_FIGURES:
        if fig not in text:
            fails.append(f"fidelity: key figure missing: {fig!r}")
    if bank and bank.exists():
        md = bank.read_text(encoding="utf-8")
        excluded_urls = {
            "https://www.legco.gov.hk/yr2026/english/panels/edev/papers/edev20260707cb2-927-4-e.pdf",
        }
        urls = [u for u in sorted(set(re.findall(r"\]\((https?://[^)\s]+)\)", md))) if u not in excluded_urls]
        for u in urls:
            if u not in text:
                fails.append(f"fidelity: source link missing: {u}")
        b, h = bank_sections(md), hub_sections(page)
        for n in range(6):
            nb = len(MARKER_RE.findall(b.get(n, "")))
            nh = len(re.findall(r'class="tbc', h.get(n, "")))
            label = "Front Door" if n == 0 else f"Module {n}"
            line = f"  {label:<10} markers: bank {nb:>2}  hub {nh:>2}"
            print(line)
            if nh < nb:
                fails.append(f"fidelity: {label} shows {nh} TBC-type markers, Content Bank has {nb}")
        print(f"  source links: {len(urls)} checked")
    else:
        warns.append("Content Bank export not supplied — URL and [TBC] count checks skipped")

    print(f"\nQA  size {size / 1048576:.2f} MB  ·  {len(KEY_FIGURES)} key figures  ·  {len(LEAK_PATTERNS)} leakage rules")
    for w in warns:
        print("  WARN", w)
    for f in fails:
        print("  FAIL", f)
    print("QA PASSED" if not fails else f"QA FAILED ({len(fails)})")
    return not fails


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("html", type=Path)
    ap.add_argument("--content-bank", type=Path)
    a = ap.parse_args()
    sys.exit(0 if run(a.html, a.content_bank) else 1)
