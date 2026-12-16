#!/usr/bin/env python3
"""
CDG Hong Kong LAE Strategic Workshop Hub — V2 "One Data Engine, Two Views" Renderer.

Reads all 7 canonical JSON files under src/data/ alongside src/styles.css and src/app.js
and deterministically compiles both:
  1. #explore-view  — Default open self-reading executive portal (Ch 00–05 + Explorers A–D + Appendix)
  2. #present-view  — 2-Rail Guided Present Mode (16 Core Track beats + 8 Deep-Dive beats D1–D8)

Zero drifted prose, zero external CDNs, 1:1 tips.json parity, and strict Railway Decoupling.
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC_DIR = HERE / "src" if (HERE / "src").is_dir() else HERE.parent / "src"
DATA_DIR = SRC_DIR / "data"

# Phrases -> tips.json keys annotated once per visible block where natural (plus complete coverage pass)
AUTO_TIPS = [
    ("Cap. 448G", "CAP448G"),
    ("Cap. 448C", "CAP448C"),
    ("L.N. 82 of 2025", "LN82"),
    ("L.N. 83 of 2025", "LN83"),
    ("Cap. 41", "CAP41"),
    ("Cap. 486", "CAP486"),
    ("Cap. 106", "CAP106"),
    ("CAR/EAR", "CAR_EAR"),
    ("AC-002", "AC002"),
    ("AC-005", "AC005"),
    ("AC-006", "AC006"),
    ("AC-014", "AC014"),
    ("AC-016", "AC016"),
    ("AC-017", "AC017"),
    ("SUP 30/26", "SUP30"),
    ("SLATMS", "SLATMS"),
    ("SORA 2.5", "SORA"),
    ("SORA", "SORA"),
    ("BVLOS", "BVLOS"),
    ("EVLOS", "EVLOS"),
    ("Remote ID", "REMOTE_ID"),
    ("RF survey", "RF"),
    ("AP / RSE", "AP_RSE"),
    ("BD / FSD", "BD_FSD"),
    ("Dry Equipment Rental", "DRY_RENT"),
    ("All-In Wet-Charter", "WET_CHARTER"),
    ("GNSS", "GNSS"),
    ("PCPD", "PCPD"),
    ("OFCA", "OFCA"),
    ("CITF", "CITF"),
    ("CEDD", "CED"),
    ("TLB", "TLB"),
    ("CAD SRD", "SRD"),
    ("CAD AOP", "AOP"),
    ("Windwalker", "WINDWALKER"),
    ("POI Corp", "POI"),
    ("Dronesurvey Asia", "DRONESURVEY"),
    ("Flightpro", "FLIGHTPRO"),
    ("Jadason", "JADASON"),
    ("LAE Drone", "LAE_DRONE"),
    ("Geosys", "GEOSYS"),
    ("Transcendence", "TRANSCENDENCE"),
    ("CSCEC", "CSCEC"),
    ("Innology", "INNOLOGY"),
    ("Mannings–SMEDI", "MANNINGS"),
    ("AECOM", "AECOM"),
    ("Esri HK", "ESRI"),
    ("Chinney", "CHINNEY"),
    ("CMHK", "CMHK"),
    ("HKT/PCCW", "HKT"),
    ("Thales", "THALES"),
    ("SUTPC", "SUTPC"),
    ("LSCM", "LSCM"),
    ("RaSpect", "RASPECT"),
    ("Swift Cruise", "SWIFT_CRUISE"),
    ("ODEN-Drone", "ODEN"),
    ("Meituan", "MEITUAN"),
    ("AutoFlight", "AUTOFLIGHT"),
    ("EHang", "EHANG"),
    ("Flyability", "FLYABILITY"),
    ("Elios 3", "FLYABILITY"),
    ("JOUAV", "JOUAV"),
    ("DAMODA", "DAMODA"),
    ("HighGreat", "HIGHGREAT"),
    ("Sunray", "SUNRAY"),
    ("HKPC", "HKPC"),
    ("Cyberport", "CYBERPORT"),
    ("GBA LAEA", "GBA_LAEA"),
    ("HKECIC", "HKECIC_BUD"),
    ("Legend 14", "FOUR_S"),
    ("RSS", "RSS"),
    ("DMC", "DMC"),
    ("UCA", "UCA"),
    ("SUA", "SUA"),
    ("UTM", "UTM"),
    ("UOM", "UOM"),
    ("OEM", "OEM"),
    ("MRO", "MRO"),
    ("C2", "C2"),
    ("SPV", "SPV"),
    ("CAD", "CAD"),
]


def load_all_data() -> dict:
    files = {
        "meta": "meta_kpis.json",
        "ecosystem": "ecosystem.json",
        "regulatory": "regulatory.json",
        "docks": "docks_citf_pricing.json",
        "innology": "innology_plan.json",
        "cases": "cases_decisions.json",
        "tips": "tips.json",
    }
    return {k: json.loads((DATA_DIR / fn).read_text(encoding="utf-8")) for k, fn in files.items()}


def esc(txt: str) -> str:
    return html.escape(str(txt or ""), quote=True)


def tbc_badge(txt: str) -> str:
    """Highlight literal [TBC] / [Illustrative / TBC] markers cleanly without escaping spans."""
    s = esc(txt)
    s = re.sub(r"(\[[^\]]*TBC[^\]]*\])", r'<span class="tbc">\1</span>', s)
    return s


def rich(txt: str, tips: dict, used_tips: set[str]) -> str:
    """Escape text, convert [TBC] pills, and mark first match of notable dictionary keys."""
    s = tbc_badge(txt)
    # Apply longest-first non-overlapping tip matches carefully outside existing tags
    for phrase, key in AUTO_TIPS:
        if key not in tips:
            continue
        pat = re.compile(r"(?<![A-Za-z0-9_>\"'/])" + re.escape(esc(phrase)) + r"(?![A-Za-z0-9_<])")
        parts = re.split(r"(<button\b.*?</button>|<[^>]+>)", s, flags=re.S)
        replaced = False
        for i in range(0, len(parts), 2):
            if not replaced and pat.search(parts[i]):
                parts[i] = pat.sub(f'<button type="button" class="tip" data-tip="{key}">\\g<0></button>', parts[i], count=1)
                used_tips.add(key)
                replaced = True
        s = "".join(parts)
    return s


def tip_btn(key: str, label: str, tips: dict, used_tips: set[str]) -> str:
    if key in tips:
        used_tips.add(key)
        return f'<button type="button" class="tip" data-tip="{key}">{esc(label)}</button>'
    return esc(label)


def ext_link(url: str, label: str = "↗ Source") -> str:
    if not url:
        return ""
    return f'<a class="src-link" href="{esc(url)}" target="_blank" rel="noopener noreferrer">{esc(label)}</a>'


def chapter_banner(ch: dict, extra_cls: str = "") -> str:
    return f"""
    <header class="chapter-banner {extra_cls}">
      <div class="ch-kicker">{esc(ch['kicker'])}</div>
      <h2 class="ch-title">{esc(ch['num'])} · {esc(ch['nav'])}</h2>
      <p class="ch-hook"><strong>Key Question:</strong> {esc(ch['question'])}</p>
      <div class="ch-verdict"><strong>Executive Takeaway:</strong> {tbc_badge(ch['verdict'])}</div>
    </header>"""


def render_svg_ladder() -> str:
    return """
    <div class="svg-frame" aria-label="Hong Kong 3-Tier LAE Aircraft and Regulatory Ladder">
      <svg viewBox="0 0 920 205" role="img" aria-label="Three-tier aircraft regulatory ladder from up to 25 kg to over 150 kg">
        <rect x="0" y="0" width="920" height="205" fill="#FAF9F5"/>
        <rect x="24" y="128" width="272" height="58" rx="8" fill="#FDF5E6" stroke="#C98A2B" stroke-width="2"/>
        <text x="40" y="150" font-size="13" font-weight="700" fill="#7A4C0B">Tier 1 · ≤25 kg SUA (Cat. A1 / A2 / B)</text>
        <text x="40" y="170" font-size="11" fill="#3D4B59">LIVE Workhorse · Cap. 448G · HK$5M–$10M TPL</text>

        <path d="M 296 155 L 324 110" stroke="#0F4C81" stroke-width="2" stroke-dasharray="4 3" fill="none"/>
        <rect x="324" y="74" width="272" height="58" rx="8" fill="#ECF5F4" stroke="#215B58" stroke-width="2"/>
        <text x="340" y="96" font-size="13" font-weight="700" fill="#215B58">Tier 2 · >25–150 kg Cat. C Heavy-Lift</text>
        <text x="340" y="116" font-size="11" fill="#3D4B59">L.N. 82 + AC-014 · HK$15M–$20M · 0 CITF Items</text>

        <path d="M 596 102 L 624 56" stroke="#0F4C81" stroke-width="2" stroke-dasharray="4 3" fill="none"/>
        <rect x="624" y="20" width="272" height="58" rx="8" fill="#EEF4FA" stroke="#0F4C81" stroke-width="2"/>
        <text x="640" y="42" font-size="13" font-weight="700" fill="#0F4C81">Tier 3 · >150 kg UCA (eVTOL / Cargo)</text>
        <text x="640" y="62" font-size="11" fill="#3D4B59">Cap. 448C Sandbox X Only · 2027+ Primary Law</text>

        <text x="340" y="170" font-size="11.5" font-weight="600" fill="#0F4C81">Scale Progression: Lower weight tiers deliver fast HK site ROI today; heavier eVTOLs sit in pre-legislative sandboxes.</text>
      </svg>
    </div>"""


def render_svg_ecosystem_quadrant(archetypes: list[dict]) -> str:
    short_arch = {
        "A1": "Telco/UTM", "A2": "OEMs", "A3": "Consults",
        "A4": "Contractors", "A5": "AOP Crew", "A6": "AI / Risk",
    }
    circles = []
    fills = {"red": "#FCEEEE", "amber": "#FDF5E6", "teal": "#ECF5F4"}
    strokes = {"red": "#B5473A", "amber": "#C98A2B", "teal": "#215B58"}
    for idx, a in enumerate(archetypes):
        cx = 70 + round(a["x"] * 4.5)
        cy = 315 - round(a["y"] * 2.45)
        r = max(26, round(a["r"] * 0.92))
        tone = a["tone"]
        lbl = short_arch.get(a["id"], a["name"].split()[0])
        selected = " is-selected" if a["id"] == "A6" else ""
        circles.append(
            f'<g class="eco-bubble{selected}" data-arch="{a["id"]}" tabindex="0" role="button" aria-label="Inspect archetype {esc(a["name"])}">'
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fills.get(tone, "#EEF4FA")}" stroke="{strokes.get(tone, "#0F4C81")}" stroke-width="2.2"/>'
            f'<text x="{cx}" y="{cy - 2}" text-anchor="middle" font-size="12" font-weight="700" fill="#16222E">#{a["num"]}</text>'
            f'<text x="{cx}" y="{cy + 11}" text-anchor="middle" font-size="9" font-weight="600" fill="#3D4B59">{esc(lbl)}</text>'
            f'</g>'
        )
    return f"""
    <div class="svg-frame">
      <svg viewBox="0 0 560 330" role="img" aria-label="Hong Kong LAE Ecosystem Bubble Quadrant">
        <rect x="0" y="0" width="560" height="330" fill="#FAF9F5"/>
        <line x1="60" y1="20" x2="60" y2="295" stroke="#C6BEB0" stroke-width="1.5"/>
        <line x1="60" y1="295" x2="535" y2="295" stroke="#C6BEB0" stroke-width="1.5"/>
        <line x1="295" y1="20" x2="295" y2="295" stroke="#DDD7CB" stroke-dasharray="4 4"/>
        <line x1="60" y1="158" x2="535" y2="158" stroke="#DDD7CB" stroke-dasharray="4 4"/>
        <text x="68" y="34" font-size="10.5" font-weight="700" fill="#B5473A">HIGH CROWDING / HEAVY CAPEX</text>
        <text x="315" y="34" font-size="10.5" font-weight="700" fill="#215B58">BUILT-ENVIRONMENT &amp; PARTNER SEAM</text>
        <text x="68" y="286" font-size="10" fill="#5F6D7A">Commoditised Flight / Hardware</text>
        <text x="360" y="286" font-size="10" font-weight="700" fill="#215B58">Active Neutral Operators (Partner Bench)</text>
        <text x="295" y="318" text-anchor="middle" font-size="11" font-weight="700" fill="#0F4C81">HK Ground Engineering &amp; Orchestration Opportunity →</text>
        {"".join(circles)}
      </svg>
    </div>"""


def render_svg_seam() -> str:
    return """
    <div class="svg-frame" style="margin-bottom:16px">
      <svg viewBox="0 0 920 155" role="img" aria-label="CDG 3-Box Seam Positioning Diagram">
        <rect x="0" y="0" width="920" height="155" fill="#FAF9F5"/>
        <rect x="20" y="24" width="250" height="106" rx="8" fill="#EFECE4" stroke="#8E877B" stroke-width="1.5"/>
        <text x="36" y="50" font-size="13" font-weight="700" fill="#16222E">1. Upstream Supply &amp; Ops Bench</text>
        <text x="36" y="72" font-size="11.5" fill="#3D4B59">• Mainland / DJI / CITF Hardware OEMs</text>
        <text x="36" y="90" font-size="11.5" fill="#3D4B59">• Neutral Open AOP Crew Bench</text>
        <text x="36" y="108" font-size="11.5" fill="#3D4B59">• Innology / Sparky Risk Engine (SORA 2.5)</text>

        <line x1="274" y1="77" x2="310" y2="77" stroke="#0F4C81" stroke-width="2.5"/><polygon points="318,77 307,71 307,83" fill="#0F4C81"/>
        <rect x="320" y="16" width="280" height="122" rx="10" fill="#ECF5F4" stroke="#215B58" stroke-width="2.5"/>
        <text x="460" y="42" text-anchor="middle" font-size="13.5" font-weight="700" fill="#215B58">2. CDG Compliance &amp; Site Seam</text>
        <text x="336" y="64" font-size="11.5" fill="#16222E">• BD / AP / RSE Structural &amp; Wind Sign-Off</text>
        <text x="336" y="82" font-size="11.5" fill="#16222E">• FSD Setback, LandsD/DMC &amp; PDPO Masking</text>
        <text x="336" y="100" font-size="11.5" fill="#16222E">• Cap. 41 Wrap + RSS Chartered Deliverables</text>
        <text x="336" y="118" font-size="11.5" font-weight="700" fill="#0F4C81">• Ring-Fenced COI + Lean Cat. A2 AOP Trial</text>

        <line x1="604" y1="77" x2="640" y2="77" stroke="#0F4C81" stroke-width="2.5"/><polygon points="648,77 637,71 637,83" fill="#0F4C81"/>
        <rect x="650" y="24" width="250" height="106" rx="8" fill="#EEF4FA" stroke="#0F4C81" stroke-width="1.5"/>
        <text x="666" y="50" font-size="13" font-weight="700" fill="#0F4C81">3. Demand Wallets &amp; Horizons</text>
        <text x="666" y="72" font-size="11.5" fill="#3D4B59">• Non-CSCEC Mid-Tier HK Contractors</text>
        <text x="666" y="90" font-size="11.5" fill="#3D4B59">• Developers, Utilities &amp; Slope Owners</text>
        <text x="666" y="108" font-size="11.5" fill="#3D4B59">• Year 2–3 ASEAN / Gulf Export Wraps</text>
      </svg>
    </div>"""


STEM_SLOT = {
    "03_concept_s7_ac16_sky_ground": "sky-ground",
    "03_concept_s8_insurance_gap": "insurance-gap",
    "05_concept_optA_smartsite": "opt-a",
    "05_concept_optB_virtual_airline": "opt-b",
    "05_concept_optC_last50m": "opt-c",
    "05_concept_optD_export_bridge": "opt-d",
}


def render_hero_stage(stem: str, alt: str, caption: str, badges: list[str]) -> str:
    pins_cls = ["pin-tl", "pin-tr", "pin-br"]
    pins_html = "".join(
        f'<div class="pin {pins_cls[i]}">{esc(b)}</div>'
        for i, b in enumerate(badges[:3])
    )
    slot = STEM_SLOT.get(stem, stem)
    return f"""
    <figure style="margin:0 0 14px">
      <div class="hero-stage" data-hero-slot="{esc(slot)}">
        {{{{hero:{stem}|{alt}}}}}
        {pins_html}
      </div>
      <figcaption class="fig-cap">{tbc_badge(caption)}</figcaption>
    </figure>"""


def render_present_media(stem: str, alt: str, badges: list[str]) -> str:
    pins_cls = ["pin-tl", "pin-tr", "pin-br"]
    pins_html = "".join(
        f'<div class="pin {pins_cls[i]}">{esc(b)}</div>'
        for i, b in enumerate(badges[:3])
    )
    slot = STEM_SLOT.get(stem, stem)
    return f"""
    <div class="hero-stage">
      <div class="media-mirror" data-mirror-slot="{esc(slot)}" data-mirror-alt="{esc(alt)}"></div>
      {pins_html}
    </div>"""


def render_checklist_block(cases: dict, prefix: str, tips: dict, used_tips: set[str]) -> str:
    decs_html = []
    for i, d in enumerate(cases["decisions_3"], start=1):
        decs_html.append(f"""
        <div class="dec-card">
          <div class="card-h"><h4>{esc(d['title'])}</h4><span class="tag tone-teal">Gate 1 Call</span></div>
          <p>{rich(d['detail'], tips, used_tips)}</p>
          <div class="dec-btns">
            <button type="button" class="dec-opt" data-dec-id="{i}" data-val="Agreed">Agreed</button>
            <button type="button" class="dec-opt" data-dec-id="{i}" data-val="Revise">Revise</button>
            <button type="button" class="dec-opt" data-dec-id="{i}" data-val="Hold">Hold</button>
          </div>
        </div>""")

    picks = ["A", "B", "C", "D", "E"]
    pick_labels = {"A": "Case Study A", "B": "Case Study B", "C": "Case Study C", "D": "Case Study D", "E": "Opportunity E"}
    picks_html = "".join(
        f'<button type="button" class="dec-opt" data-pick="{c}">{pick_labels[c]}</button>'
        for c in picks
    )
    sum_id_attr = ' id="live-summary-wrap"' if prefix == "exp" else ""
    p2_id_attr = ' id="sum-p2"' if prefix == "exp" else ""
    n1_id = ' id="note-1"' if prefix == "exp" else ""
    wa_id = ' id="warm-accounts"' if prefix == "exp" else ""
    mr_id = ' id="mine-rooms"' if prefix == "exp" else ""
    me_id = ' id="mine-oppe"' if prefix == "exp" else ""
    exp_id = ' id="btn-export-notes"' if prefix == "exp" else ""

    return f"""
    <div class="card tone-teal-tint">
      <div class="card-h">
        <h3>Three Decisions for Today&rsquo;s Room</h3>
        <button type="button" class="util-btn is-primary btn-export-notes"{exp_id}>Export Decisions (.txt)</button>
      </div>
      {"".join(decs_html)}
      <div class="grid-2" style="margin-top:10px">
        <div class="card">
          <h4>Priority Case Study &amp; Opportunity Selection</h4>
          <div class="dec-btns">{picks_html}</div>
          <label class="muted-note" for="{prefix}-n1">Decision &amp; COI Guardrail Notes</label>
          <textarea{n1_id} class="note-box" data-field="note-1" placeholder="Record room sign-off conditions, COI checks, or budget tweaks…"></textarea>
        </div>
        <div class="card">
          <h4>Warm Accounts &amp; Opportunity E Nominations (6–8 Q1 Cap)</h4>
          <label class="muted-note">Target Warm Contractor / Landlord Accounts</label>
          <input{wa_id} type="text" class="search-inp" style="width:100%;margin-bottom:8px" data-field="warm-accounts" placeholder="e.g. Non-CSCEC contractors, landlords…">
          <label class="muted-note">Priority Engineering / Industry Rooms</label>
          <input{mr_id} type="text" class="search-inp" style="width:100%;margin-bottom:8px" data-field="mine-rooms" placeholder="e.g. HKIE Civil, Slope works…">
          <label class="muted-note">Opportunity E Idea</label>
          <input{me_id} type="text" class="search-inp" style="width:100%" data-field="mine-oppe" placeholder="New workshop angle to test…">
        </div>
      </div>
      <div{sum_id_attr} class="card live-summary-wrap is-empty-summary" style="margin-top:12px">
        <h4>Live Decision Summary &amp; Next Actions</h4>
        <p><strong>Status:</strong> <span class="sum-decs">Pending</span></p>
        <p><strong>Selected Focus:</strong> <span{p2_id_attr} class="sum-p2">None yet</span></p>
      </div>
    </div>"""


def render_explore_view(data: dict, used_tips: set[str]) -> str:
    meta = data["meta"]
    eco = data["ecosystem"]
    reg = data["regulatory"]
    docks = data["docks"]
    inno = data["innology"]
    cases = data["cases"]
    tips = data["tips"]
    r = lambda s: rich(s, tips, used_tips)

    chs = meta["chapters"]

    # ---- CHAPTER 00: Overview ----
    kpis_html = "".join(
        f'<div class="kpi-card tone-{k["tone"]}"><div class="kpi-val">{esc(k["val"])}</div><div class="kpi-lbl">{r(k["lbl"])}</div></div>'
        for k in meta["hero_kpis"]
    )
    chmap_html = "".join(
        f'<div class="card" style="cursor:pointer" onclick="document.getElementById(\'{c["id"]}\').scrollIntoView({{behavior:\'smooth\'}})">'
        f'<div class="card-h"><h4>{esc(c["num"])} · {esc(c["nav"])}</h4><span class="tag tone-navy">{ "Objective" if int(c["num"]) <= 3 else "CDG Strategy" }</span></div>'
        f'<p style="font-size:12.5px"><strong>Q:</strong> {esc(c["question"])}</p>'
        f'<p style="font-size:12px;color:var(--teal)"><strong>Answer:</strong> {tbc_badge(c["verdict"])}</p></div>'
        for c in chs if c["num"] != "00"
    )
    ladder_cards = "".join(
        f'<div class="card tone-{l["tone"]}-tint"><div class="card-h"><h4>{esc(l["tier"])}</h4><span class="tag">{r(l["law"])}</span></div>'
        f'<p><strong>Status:</strong> {r(l["status"])}</p><p>{r(l["note"])}</p></div>'
        for l in meta["aircraft_ladder"]
    )

    ch0_html = f"""
    <section id="ch0" class="chapter-sec" data-chapter="0">
      <div class="hero-masthead">
        <div class="eyebrow">{esc(meta['audience_note'])}</div>
        <h1>{esc(meta['doc_title'])}</h1>
        <p>{esc(meta['subtitle'])}</p>
        <div class="pill-row">
          <span class="badge-pill">Chapters 01–03: 100% Objective Baseline</span>
          <span class="badge-pill">Chapters 04–05: CDG Fit &amp; Live Decisions</span>
          <span class="badge-pill">Zero External Network · Offline Safe</span>
          <button type="button" class="badge-pill" style="cursor:pointer;background:#C98A2B;color:#16222E;border-color:#C98A2B" data-drawer="fasttrack">Open 2-Min Fast-Track (F)</button>
        </div>
      </div>
      <div class="kpi-grid">{kpis_html}</div>
      <div class="card tone-tint">
        <div class="card-h"><h3>Interactive Front-Door Map · What Today&rsquo;s 60-Minute Room Answers</h3></div>
        <div class="grid-5">{chmap_html}</div>
      </div>
      <div class="card">
        <div class="card-h"><h3>Hong Kong 3-Tier LAE Aircraft &amp; Regulatory Ladder</h3><span class="tag tone-navy">Cap. 448G &amp; Cap. 448C</span></div>
        {render_svg_ladder()}
        <div class="grid-3" style="margin-top:12px">{ladder_cards}</div>
      </div>
    </section>"""

    # ---- CHAPTER 01: Market & Players + Explorer A ----
    sz = meta["shenzhen_vs_hk"]
    sz_rows = "".join(
        f'<li><strong>{esc(i["article"])}:</strong> {r(i["grant"])}</li>'
        for i in sz["sz_incentives"]
    )
    hk_rows = "".join(
        f'<li><strong>{esc(i["lever"])}:</strong> {r(i["detail"])}</li>'
        for i in sz["hk_levers"]
    )
    sb_rows = "".join(
        f'<tr><td><strong>{esc(s["item"])}</strong></td><td>{r(s["batch1"])}</td><td>{r(s["sandbox_x"])}</td></tr>'
        for s in meta["sandbox_comparison"]
    )
    pw_cards = "".join(
        f'<div class="card"><div class="card-h"><h4>{esc(p["title"])}</h4><span class="tag tone-navy">{esc(p["date"])}</span></div>'
        f'<p>{r(p["fact"])} {ext_link(p["url"])}</p></div>'
        for p in meta["public_works_anchors"]
    )
    layers_rows = "".join(
        f'<tr><td><strong>{esc(l["num"])}. {esc(l["name"])}</strong></td>'
        f'<td><span class="tag tone-{l["tone"]}">{esc(l["heat"])}</span></td>'
        f'<td>{r(l["players"])}</td><td>{r(l["scope"])}</td><td>{r(l["objective_takeaway"])}</td></tr>'
        for l in eco["direct_5plus1"]
    )
    dna_cards = "".join(
        f'<div class="card"><div class="card-h"><h4>{esc(d["step"])}</h4></div><p><strong>Who:</strong> {r(d["who"])}</p><p><strong>Adds:</strong> {r(d["adds"])}</p></div>'
        for d in eco["teaming_dna"]
    )
    aop = eco["aop_summary"]
    aop_groups_pills = ['<button type="button" class="f-pill is-active" data-aop-grp="all">All (34 Highlighted)</button>'] + [
        f'<button type="button" class="f-pill" data-aop-grp="{esc(g)}">{esc(g)}</button>'
        for g in ["Open Commercial & Dealers", "Diagnostics & Consultancies", "Captive & Competitor", "Utilities & Public Bodies"]
    ]
    aop_rows = []
    for h in aop["holders"]:
        # Official HKSAR roster tag required for MTR Corporation row (#102)
        off_attr = ' data-official-roster="true"' if h["serial"] == 102 else ""
        aop_rows.append(
            f'<tr{off_attr} data-group="{esc(h["group"])}" data-search="#{h["serial"]} {esc(h["name"])} {esc(h["focus"])} {esc(h["note"])}">'
            f'<td><strong>#{h["serial"]}</strong></td>'
            f'<td>{esc(h["name"])}</td>'
            f'<td><span class="tag">{esc(h["group"])}</span></td>'
            f'<td>{r(h["focus"])}</td>'
            f'<td>{r(h["note"])}</td></tr>'
        )

    sbx = eco["sandbox_x"]
    sbx_bars = "".join(
        f'<div style="margin-bottom:8px"><div style="display:flex;justify-content:space-between;font-size:12.5px"><strong>{esc(c["label"])} ({c["pct"]})</strong><span>{r(c["note"])}</span></div>'
        f'<div class="sbar-track" style="height:10px"><div class="sbar-fill" style="width:{c["width"]};background:var(--{c["tone"] if c["tone"] != "amber" else "amber-bright"})"></div></div></div>'
        for c in sbx["composition"]
    )
    utm_cards = "".join(
        f'<div class="card"><h4>{esc(g["group"])}</h4><ul class="clean">{"".join("<li>" + r(it) + "</li>" for it in g["items"])}</ul></div>'
        for g in sbx["utm_grouped"]
    )
    corridor_cards = "".join(
        f'<div class="card"><h4>{esc(c["cluster"])}</h4><p>{r(c["sites"])}</p></div>'
        for c in eco["sup30_corridors"]
    )

    ch1_html = f"""
    <section id="ch1" class="chapter-sec" data-chapter="1">
      {chapter_banner(chs[1])}
      <div class="grid-2">
        <div class="card">
          <div class="card-h"><h3>Shenzhen Policy Acceleration vs. HK B2B Scale</h3><span class="tag tone-navy">{esc(sz['framing'])}</span></div>
          <p class="muted-note">{esc(sz['source_title'])} {ext_link(sz['source_url'], '↗ SZ Gazette')} {ext_link(sz['longhua_url'], '↗ Longhua')}</p>
          <p><strong>Pool:</strong> {r(sz['sz_pool'])}</p>
          <ul class="clean">{sz_rows}</ul>
        </div>
        <div class="card tone-tint">
          <div class="card-h"><h3>Hong Kong Structural Market Levers (Zero Route Subsidies)</h3><span class="tag tone-teal">B2B ROI Driven</span></div>
          <ul class="clean">{hk_rows}</ul>
        </div>
      </div>
      <div class="card">
        <div class="card-h"><h3>TLB Sandbox Batch 1 vs. Sandbox X Progression</h3><button type="button" class="drawer-btn" data-drawer="roster">View Full 38 Sandbox X Official Roster</button></div>
        <div class="tbl-wrap"><table class="tbl"><thead><tr><th>Dimension</th><th>Batch 1 (20 Mar 2025)</th><th>Sandbox X (Nov 2025 – Dec 2026)</th></tr></thead><tbody>{sb_rows}</tbody></table></div>
        <div class="grid-4">{pw_cards}</div>
      </div>
      <div class="card">
        <div class="card-h"><h3>Direct 5+1 Hong Kong LAE Value Chain Heatmap (Objective)</h3><span class="tag tone-navy">6 Functional Layers</span></div>
        <div class="tbl-wrap"><table class="tbl"><thead><tr><th>Layer</th><th>Crowding Signal</th><th>Verified Key Players</th><th>Technical Scope</th><th>Objective Industry Note</th></tr></thead><tbody>{layers_rows}</tbody></table></div>
        <div class="grid-4">{dna_cards}</div>
      </div>
      <div class="card">
        <div class="card-h"><h3>Explorer A · HK Ecosystem Quadrant, CAD AOP Register &amp; 38 Sandbox X Breakdown</h3><span class="tag tone-teal">Click Bubbles &amp; Filter Live</span></div>
        <div class="eco-split">
          {render_svg_ecosystem_quadrant(eco['archetypes'])}
          <div id="eco-inspector" class="card" style="background:var(--paper)"></div>
        </div>
        <hr style="border:0;border-top:1px solid var(--line);margin:16px 0">
        <div class="card-h">
          <h4>HK CAD AOP Holders ({aop['total_organisations']} Organisations · {aop['last_updated']})</h4>
          <span>{ext_link(aop['official_pdf_url'], '↗ CAD PDF')} {ext_link(aop['drive_backup_url'], '↗ Drive Backup')}</span>
        </div>
        <p class="muted-note">{esc(aop['caveat'])} Showing <strong><span id="aop-shown-cnt">{len(aop['holders'])}</span></strong> highlighted organisations across 4 register groups:</p>
        <div class="filter-bar">
          {"".join(aop_groups_pills)}
          <input type="search" id="aop-search" class="search-inp" placeholder="Search AOP serial or company (e.g. POI, Windwalker, #49, AECOM)…">
        </div>
        <div class="tbl-wrap"><table class="tbl"><thead><tr><th>Serial</th><th>Organisation Name</th><th>Group</th><th>Confirmed Focus / Equipment</th><th>Objective Note</th></tr></thead><tbody id="aop-tbody">{"".join(aop_rows)}</tbody></table></div>
        <hr style="border:0;border-top:1px solid var(--line);margin:16px 0">
        <h4>Sandbox X Composition (38 Projects Selected) &amp; Grouped 15 UTM Consortia</h4>
        {sbx_bars}
        <div class="grid-2" style="margin-top:10px">{utm_cards}</div>
        <h4 style="margin-top:14px">CAD AIP SUP 30/26 Live BVLOS Corridors (Effective 11 Dec 2026)</h4>
        <div class="grid-3">{corridor_cards}</div>
      </div>
    </section>"""

    # ---- CHAPTER 02: Rules, Insurance & 2027-2029 Forecast + Explorer B ----
    stat_rows = "".join(
        f'<tr><td><strong>{esc(g["regime"])}</strong></td><td>{r(g["statute"])}</td><td>{r(g["authority"])}</td><td>{r(g["impact"])}</td></tr>'
        for g in reg["ground_statutes"]
    )
    ins = reg["insurance"]
    ins_rows = "".join(
        f'<tr><td><strong>{r(t["tier"])}</strong></td><td><strong>{esc(t["limit"])}</strong></td><td><span class="tag tone-navy">{esc(t["status"])}</span></td><td>{r(t["note"])}</td></tr>'
        for t in ins["tiers"]
    )
    ins_gaps = "".join(
        f'<div class="card"><h4>{esc(g["title"])}</h4><p>{r(g["detail"])}</p></div>'
        for g in ins["gaps"]
    )
    cad_cat_map = {
        "AOP List": "roster", "AC-002": "ops", "AC-005": "ops", "AC-006": "ops", "AC-013": "ops",
        "AC-014": "heavy", "AC-015": "ops", "AC-016": "heavy", "AC-017": "heavy", "CAD SRD": "roster", "SUP 30/26": "roster"
    }
    cad_cards = "".join(
        f'<div class="card cad-card" data-cat="{cad_cat_map.get(c["ref"], "ops")}">'
        f'<div class="card-h"><h4>{esc(c["ref"])} · {esc(c["title"])}</h4><span>{ext_link(c["official_url"], "↗ Official")} {ext_link(c["drive_url"], "↗ Drive PDF")}</span></div>'
        f'<p>{r(c["scope"])}</p></div>'
        for c in reg["cad_library"]
    )
    tl_btns = "".join(
        f'<button type="button" class="tl-node" data-tl="{m["id"]}"><span class="tl-date">{esc(m["date"])}</span>{esc(m["title"])}</button>'
        for m in reg["milestones_12"]
    )
    hor_cards = "".join(
        f'<div class="card tone-tint"><h4>{esc(h["stage"])}</h4><p>{r(h["items"])}</p></div>'
        for h in reg["horizons_2027_2029"]
    )
    sc_btns = "".join(
        f'<button type="button" class="f-pill{" is-active" if s["id"] == "A" else ""}" data-utm-sc="{s["id"]}">Scenario {s["id"]}</button>'
        for s in reg["utm_scenarios"]
    )

    ch2_html = f"""
    <section id="ch2" class="chapter-sec" data-chapter="2">
      {chapter_banner(chs[2])}
      <div class="card">
        <div class="card-h"><h3>Why Docks Aren&rsquo;t Plug-and-Play · CAD Sky Permits vs. Ground Statutes</h3><span class="tag tone-amber">AC-016 Sky Only</span></div>
        {render_hero_stage(
            "03_concept_s7_ac16_sky_ground",
            "Split diagram showing CAD AC-016 sky permission separated from rooftop BD structural, FSD fire, LandsD, and PDPO ground laws",
            "CAD AC-016 certifies only unmanned aviation telemetry; rooftop docks still stall across Buildings Dept, FSD, LandsD/DMC deeds, and PDPO privacy compliance.",
            ["Sky: AC-016 Per-Site AOP + RF Survey", "Rule: Human-in-the-Loop (≤20 km/hr)", "Ground: BD / FSD / LandsD / DMC / PDPO"]
        )}
        <div class="tbl-wrap"><table class="tbl"><thead><tr><th>Regulatory Layer</th><th>Governing Statute</th><th>Authority</th><th>Commercial Site Impact</th></tr></thead><tbody>{stat_rows}</tbody></table></div>
      </div>

      <div class="card">
        <div class="card-h"><h3>Statutory Bodily-Injury Insurance vs. Property Cover Gaps</h3><span class="tag tone-red">Cap. 41 Mandatory HK Insurer</span></div>
        {render_hero_stage(
            "03_concept_s8_insurance_gap",
            "Diagram illustrating Cap. 448G statutory bodily-injury cover leaving urban curtain walls and rooftop plant unprotected",
            "Cap. 448G and L.N. 82 enforce HK$5M–$20M bodily-injury minimums through Cap. 41 HK insurers, leaving third-party property damage and broker speed gaps.",
            ["Cap. 448G: Bodily Injury ONLY", "Gate: ≥15 HK Cap. 41 Insurers", "Gap: Zero Property / Curtain-Wall Cover"]
        )}
        <p><strong>Key Rule &amp; Penalty:</strong> {r(ins['key_rules'])}</p>
        <div class="tbl-wrap"><table class="tbl"><thead><tr><th>Statutory Class</th><th>Minimum TPL</th><th>Current Status</th><th>Commercial Note</th></tr></thead><tbody>{ins_rows}</tbody></table></div>
        <div class="card tone-amber-tint" style="margin-bottom:12px">
          <h4>Regulatory Insurance Trends Shaping Market Behaviour</h4>
          <ul class="clean">{"".join("<li>" + r(t) + "</li>" for t in ins["trends"])}</ul>
        </div>
        <div class="grid-2">{ins_gaps}</div>
      </div>

      <div class="card">
        <div class="card-h">
          <h3>Explorer B · All 11 Mirrored CAD &amp; AIS Official Documents</h3>
          {ext_link(reg['cad_pdfs_folder_url'], '↗ Open Folder 03 CAD_PDFs/')}
        </div>
        <div class="filter-bar">
          <button type="button" class="f-pill is-active" data-cad-cat="all">All 11 Circulars &amp; Docs</button>
          <button type="button" class="f-pill" data-cad-cat="ops">Organisational &amp; Ops (AC-002..015)</button>
          <button type="button" class="f-pill" data-cad-cat="heavy">Heavy-Lift &amp; Docks (AC-014/016/017)</button>
          <button type="button" class="f-pill" data-cad-cat="roster">Corridors, SRD &amp; AOP List</button>
        </div>
        <div class="grid-3">{cad_cards}</div>
      </div>

      <div class="card">
        <div class="card-h"><h3>12-Node 2022–2029+ Regulatory Timeline &amp; 3-Scenario UTM Stress Test</h3><span class="tag tone-navy">Click Nodes &amp; Scenarios</span></div>
        <div class="tl-nodes">{tl_btns}</div>
        <div id="tl-detail" class="card" style="background:var(--paper);margin-bottom:14px"></div>
        <div class="grid-3" style="margin-bottom:14px">{hor_cards}</div>
        <div class="filter-bar"><strong>SLATMS / UTM Stress-Test Selector:</strong> {sc_btns}</div>
        <div id="utm-sc-detail" class="card" style="background:var(--paper);margin-bottom:0"></div>
      </div>
    </section>"""

    # ---- CHAPTER 03: Objective Docks, CITF & Pricing Baseline (100% Neutral!) ----
    price_rows = "".join(
        f'<tr><td><strong>{esc(p["tier"])}</strong></td><td>{r(p["provider"])}</td><td><strong>{tbc_badge(p["pricing"])}</strong></td><td>{r(p["economics"])}</td></tr>'
        for p in docks["pricing_tiers"]
    )
    dock_cards = "".join(
        f'<div class="card"><div class="card-h"><h4>{esc(d["name"])}</h4></div><p>{r(d["spec"])}</p><p><strong>Operational Advantage:</strong> {r(d["pros"])}</p><p><strong>HK Ground Friction:</strong> {r(d["hk_friction"])}</p></div>'
        for d in docks["dock_types"]
    )
    citf_r = docks["citf_rules"]
    clusters = ["A · Docks & Fleet", "B · Confined-Space", "C · Defect AI & GIS", "D · Survey Kits", "E · Unlisted Gaps"]
    citf_pills = ['<button type="button" class="f-pill is-active" data-citf-cl="all">All 14 Entries</button>'] + [
        f'<button type="button" class="f-pill" data-citf-cl="{esc(cl)}">{esc(cl)}</button>' for cl in clusters
    ]
    citf_rows = "".join(
        f'<tr data-cluster="{esc(c["cluster"])}"><td><span class="tag">{esc(c["cluster"])}</span></td><td><strong>{esc(c["code"])}</strong></td>'
        f'<td>{r(c["product"])}</td><td>{tbc_badge(c["ceiling"])}</td>'
        f'<td><span class="tag tone-{"teal" if c["status"] == "Verified PDF" else ("red" if "Gap" in c["status"] else "amber")}">{esc(c["status"])}</span> {ext_link(c["drive_url"], "↗ Sheet")}</td></tr>'
        for c in docks["citf_register"]
    )
    gap_cards = "".join(
        f'<div class="card tone-red-tint"><h4>{esc(g["title"])}</h4><p>{r(g["detail"])}</p></div>'
        for g in docks["citf_gaps"]
    )
    comp_rows = "".join(
        f'<tr><td><strong>{esc(c["dim"])}</strong></td><td>{tbc_badge(c["pa26_041"])}</td><td>{tbc_badge(c["pa26_132"])}</td><td>{tbc_badge(c["dji_dock4"])}</td></tr>'
        for c in docks["dock_comparison"]
    )

    ch3_html = f"""
    <section id="ch3" class="chapter-sec" data-chapter="3">
      {chapter_banner(chs[3])}
      <div class="card tone-tint">
        <p><strong>Objective Baseline Boundary:</strong> {tbc_badge(docks['section_note'])}</p>
      </div>
      <div class="card">
        <div class="card-h"><h3>Hong Kong LAE Market Pricing Ladder (HK$ Verified Tiers)</h3><span class="tag tone-navy">Dry Hire to CE 18/2026</span></div>
        <div class="tbl-wrap"><table class="tbl"><thead><tr><th>Market Tier</th><th>Observed Provider / Source</th><th>Published Rate / Price Ceiling</th><th>Objective Unit Economics &amp; Boundaries</th></tr></thead><tbody>{price_rows}</tbody></table></div>
      </div>
      <div class="card">
        <div class="card-h"><h3>5 Objective Drone Dock Topologies Operating in Hong Kong</h3><span class="tag tone-teal">Hardware &amp; Power Mechanics</span></div>
        <div class="grid-3">{dock_cards}</div>
      </div>
      <div class="card">
        <div class="card-h"><h3>Explorer C · HK CITF (May/Sept 2026) Rules &amp; Pre-Approved Drone/Dock Register</h3><span class="tag tone-amber">PA26-041/132/085/159 Verified</span></div>
        <div class="grid-2" style="margin-bottom:14px">
          <div class="card tone-amber-tint">
            <h4>2026 Official Funding Caps &amp; Matching</h4>
            <p><strong>Timeline &amp; Pool:</strong> {r(citf_r['effective_date'])}</p>
            <p><strong>Applicant Cap:</strong> {tbc_badge(citf_r['applicant_cap'])}</p>
            <p><strong>Purchase Match:</strong> {r(citf_r['purchase_match'])}</p>
          </div>
          <div class="card tone-red-tint">
            <h4>Rental Limits &amp; Statutory Exclusions</h4>
            <p><strong>Rental Cap:</strong> {tbc_badge(citf_r['rental_limit'])}</p>
            <p><strong>Exclusions:</strong> {r(citf_r['exclusions'])}</p>
          </div>
        </div>
        <div class="filter-bar">{"".join(citf_pills)}</div>
        <div class="tbl-wrap"><table class="tbl"><thead><tr><th>Cluster</th><th>CITF Code</th><th>Technology &amp; Vendor</th><th>Official / Reference HK$ Ceiling</th><th>Verification</th></tr></thead><tbody id="citf-tbody">{citf_rows}</tbody></table></div>
        <div class="grid-3" style="margin:14px 0">{gap_cards}</div>
        <h4>Side-by-Side Automated Dock Comparison (CITF Listed vs. Commercial DJI Dock 4)</h4>
        <div class="tbl-wrap"><table class="tbl"><thead><tr><th>Dimension</th><th>PA26-041 (Transcendence / CSCEC)</th><th>PA26-132 (Intergeo / Geosys)</th><th>DJI Dock 4 + Matrice 5TD (POI Corp)</th></tr></thead><tbody>{comp_rows}</tbody></table></div>
      </div>
    </section>"""

    # ---- CHAPTER 04: CDG Fit, Red Lines & Dedicated Innology Plan (Explorer D) ----
    sh_list = "".join(f'<li>{r(s)}</li>' for s in cases["starting_hand"])
    edge_list = "".join(f'<li>{r(s)}</li>' for s in cases["cdg_edge"])
    red_cards = "".join(
        f'<div class="card tone-red-tint"><div class="card-h"><h4>Red Line {esc(rl["num"])} · {esc(rl["title"])}</h4></div><p>{r(rl["rule"])}</p></div>'
        for rl in cases["red_lines"]
    )
    score_dims = ["CDG Edge", "Asset-Light", "Low Crowding", "2027 Speed", "Risk Control"]
    score_rows = []
    for m in cases["scorecard_8"]:
        act = "1" if m["active"] else "0"
        cls = "" if m["active"] else " is-filtered-out"
        bars = "".join(
            f'<div class="sbar-wrap">{score_dims[j]}: {val}/5<div class="sbar-track"><div class="sbar-fill{"" if m["active"] else " is-no"}" style="width:{val * 20}%"></div></div></div>'
            for j, val in enumerate(m["scores"])
        )
        case_code = {"M1": "A", "M2": "B", "M3": "C", "M4": "D"}.get(m["id"], "A")
        jump = f'<button type="button" class="drawer-btn" data-jump-case="{case_code}">Open Case {case_code}</button>' if m["active"] else '<span class="tag tone-red">Deferred / No-Go</span>'
        score_rows.append(
            f'<div class="score-row{cls}" data-active="{act}">'
            f'<div class="score-top"><div><strong>{esc(m["name"])}</strong> <span class="tag tone-navy">{esc(m["total"])}</span></div>{jump}</div>'
            f'<div class="score-bars">{bars}</div>'
            f'<p style="margin:6px 0 0;font-size:12.5px">{r(m["verdict"])}</p></div>'
        )

    ent_cards = "".join(
        f'<div class="card"><div class="card-h"><h4>{esc(e["name"])}</h4><span class="tag tone-amber">{tbc_badge(e["status"])}</span></div>'
        f'<p><strong>Role:</strong> {esc(e["role"])}</p><p>{r(e["details"])}</p><p><strong>CDG Fit:</strong> {r(e["value_to_cdg"])}</p></div>'
        for e in inno["entities"]
    )
    v1_cards = "".join(
        f'<div class="card"><h4>{esc(v["gap"])}</h4><p>{r(v["detail"])}</p></div>'
        for v in inno["v1_gaps"]
    )
    pil_cards = "".join(
        f'<div class="card tone-{"teal-tint" if p["num"] == "Pillar 3" else "tint"}"><div class="card-h"><h4>{esc(p["num"])} · {esc(p["title"])}</h4><span class="tag tone-navy">{esc(p["horizon"])}</span></div>'
        f'<p>{r(p["summary"])}</p></div>'
        for p in inno["pillars"]
    )
    mod_cards = "".join(
        f'<div class="card"><h4>{esc(m["model"])}</h4><p>{r(m["structure"])}</p><p class="muted-note"><strong>Best Fit:</strong> {r(m["fit"])}</p></div>'
        for m in inno["commercial_models"]
    )
    gate_rows = "".join(
        f'<tr><td><strong>{esc(g["gate"])}</strong></td><td><strong>{esc(g["window"])}</strong></td><td>{r(g["trigger"])}</td></tr>'
        for g in inno["roadmap_gates"]
    )
    guard_list = "".join(f'<li>{r(g)}</li>' for g in inno["guardrails"])

    ch4_html = f"""
    <section id="ch4" class="chapter-sec" data-chapter="4">
      {chapter_banner(chs[4], "is-cdg")}
      <div class="grid-2">
        <div class="card">
          <div class="card-h"><h3>Honest Starting Hand</h3><span class="tag tone-amber">Zero Legacy Aviation Fleet</span></div>
          <ul class="clean">{sh_list}</ul>
        </div>
        <div class="card tone-teal-tint">
          <div class="card-h"><h3>CDG Differentiated Hong Kong Edge</h3><span class="tag tone-teal">Built-Environment Moat</span></div>
          <ul class="clean">{edge_list}</ul>
        </div>
      </div>
      {render_svg_seam()}
      <div class="grid-2">{red_cards}</div>
      <div class="card">
        <div class="card-h"><h3>8-Model Strategic Go/No-Go Scorecard (Clickable)</h3><span class="tag tone-navy">5 Criteria (/5)</span></div>
        <div class="filter-bar">
          <button type="button" class="f-pill is-active" data-score-filter="top4">Top 4 Active Models</button>
          <button type="button" class="f-pill" data-score-filter="all">All 8 Models</button>
          <button type="button" class="f-pill" data-score-filter="no">Why We Say No (#5–8)</button>
        </div>
        {"".join(score_rows)}
      </div>
      <div class="card">
        <div class="card-h"><h3>Explorer D · Dedicated CDG × Innology / ATL / Sparky Collaboration &amp; Lean Cat. A2 Plan</h3><span class="tag tone-teal">Logo Quarantined Pending Sign-Off</span></div>
        <div class="grid-3">{ent_cards}</div>
        <h4 style="margin-top:12px">4 HK Construction Gaps CDG Bridges Jointly with Innology / Sparky</h4>
        <div class="grid-2">{v1_cards}</div>
        <h4 style="margin-top:12px">3 Collaboration Pillars (Including Q1–Q2 2027 Lean Cat. A2 &lt;7 kg AOP Trial)</h4>
        <div class="grid-3">{pil_cards}</div>
        <h4 style="margin-top:12px">Commercial Structuring Models (A / B / C) &amp; Gates 0–4 Phase Roadmap</h4>
        <div class="grid-3">{mod_cards}</div>
        <div class="tbl-wrap" style="margin-top:12px"><table class="tbl"><thead><tr><th>Phase Gate</th><th>Target Window</th><th>Hard Exit / Progression Trigger</th></tr></thead><tbody>{gate_rows}</tbody></table></div>
        <div class="card tone-red-tint" style="margin-top:12px;margin-bottom:0">
          <h4>5 Non-Negotiable Partnership &amp; COI Guardrails</h4>
          <ul class="clean">{guard_list}</ul>
        </div>
      </div>
    </section>"""

    # ---- CHAPTER 05: Worked Case Studies (A-D + E), Open Dock Models & HQ DD, Cashflow & Decisions ----
    cs = cases["case_studies"]
    csA, csB, csC, csD, csE = cs["A"], cs["B"], cs["C"], cs["D"], cs["E"]

    optA_docks_html = "".join(
        f'<div class="card"><h4>{esc(d["name"])}</h4><p>{r(d["desc"])}</p></div>'
        for d in csA["open_dock_models"]
    )
    optA_dd_html = "".join(f'<li>{r(item)}</li>' for item in csA["hq_dd_gate"])
    optA_panel = f"""
    <div id="panel-A" class="case-panel is-active" role="tabpanel">
      <div class="card">
        <div class="card-h"><h3>{esc(csA['title'])}</h3><span class="tag tone-navy">Includes 4 CDG Dock Models &amp; 5-Pt HQ DD</span></div>
        {render_hero_stage(csA['hero_stem'], csA['hero_alt'], csA['caption'], csA['badges'])}
        <h4>{esc(csA['mechanics_title'])}</h4>
        <div class="grid-3" style="margin-bottom:10px">{"".join('<div class="card tone-tint"><p>' + r(c) + '</p></div>' for c in csA['chips'])}</div>
        <p>{r(csA['detail'])}</p>
        <p class="card tone-amber-tint" style="margin-top:10px"><strong>Workshop Vignette:</strong> {r(csA['vignette'])}</p>
        <button type="button" id="optA-details-toggle" class="blowup-btn" aria-expanded="false" aria-controls="optA-details-body">[+] View 4 Open CDG Dock Models, 5-Point Nanjing HQ DD &amp; Commercial Questions</button>
        <div id="optA-details-body" class="blowup-body" hidden style="margin-top:12px">
          <h4>4 Open CDG Dock Deployment Models (Option-Neutral)</h4>
          <div class="grid-2" style="margin-bottom:12px">{optA_docks_html}</div>
          <div class="card tone-red-tint" style="margin-bottom:12px">
            <h4>5-Point Nanjing HQ (華設低空科技集團) Technical Due Diligence Gate</h4>
            <ul class="clean">{optA_dd_html}</ul>
          </div>
          <h4>4 Key Commercial Questions to Explore (Case Study A)</h4>
          <ul class="clean">{"".join('<li>' + r(q) + '</li>' for q in csA['questions'])}</ul>
        </div>
      </div>
    </div>"""

    optB_modes = "".join(
        f'<tr><td><strong>{esc(m["mode"])}</strong></td><td>{r(m["how"])}</td><td><span class="tag tone-teal">{esc(m["gate"])}</span></td></tr>'
        for m in csB["modes"]
    )
    optB_panel = f"""
    <div id="panel-B" class="case-panel" role="tabpanel">
      <div class="card">
        <div class="card-h"><h3>{esc(csB['title'])}</h3><span class="tag tone-teal">Mode 1 No-Go · Mode 2 Wet-Charter Default</span></div>
        {render_hero_stage(csB['hero_stem'], csB['hero_alt'], csB['caption'], csB['badges'])}
        <h4>{esc(csB['mechanics_title'])}</h4>
        <div class="tbl-wrap"><table class="tbl"><thead><tr><th>Operating Mode</th><th>Commercial &amp; Statutory Execution</th><th>Rollout Gate</th></tr></thead><tbody>{optB_modes}</tbody></table></div>
        <p class="card tone-amber-tint"><strong>Workshop Vignette:</strong> {r(csB['vignette'])}</p>
        <button type="button" id="optB-details-toggle" class="blowup-btn" aria-expanded="false" aria-controls="optB-details-body">[+] View Non-CSCEC Wet-Charter Bench &amp; 4 Commercial Questions</button>
        <div id="optB-details-body" class="blowup-body" hidden style="margin-top:12px">
          <h4>Verified Open Non-CSCEC Wet-Charter Partner Bench</h4>
          <ul class="clean">{"".join('<li>' + r(b) + '</li>' for b in csB['bench'])}</ul>
          <h4 style="margin-top:10px">4 Key Commercial Questions to Explore (Case Study B)</h4>
          <ul class="clean">{"".join('<li>' + r(q) + '</li>' for q in csB['questions'])}</ul>
        </div>
      </div>
    </div>"""

    optC_panel = f"""
    <div id="panel-C" class="case-panel" role="tabpanel">
      <div class="card">
        <div class="card-h"><h3>{esc(csC['title'])}</h3><span class="tag tone-teal">Highest Structural Moat</span></div>
        {render_hero_stage(csC['hero_stem'], csC['hero_alt'], csC['caption'], csC['badges'])}
        <h4>{esc(csC['mechanics_title'])}</h4>
        <div class="grid-5" style="margin-bottom:10px">{"".join('<div class="card tone-tint"><p style="font-size:12px">' + r(s) + '</p></div>' for s in csC['steps'])}</div>
        <p class="card tone-red-tint">{r(csC['detail'])}</p>
        <p class="card tone-amber-tint" style="margin-top:10px"><strong>Workshop Vignette:</strong> {r(csC['vignette'])}</p>
        <button type="button" id="optC-details-toggle" class="blowup-btn" aria-expanded="false" aria-controls="optC-details-body">[+] View 4 Key Commercial Questions (Case Study C)</button>
        <div id="optC-details-body" class="blowup-body" hidden style="margin-top:12px">
          <h4>4 Key Commercial Questions to Explore (Case Study C)</h4>
          <ul class="clean">{"".join('<li>' + r(q) + '</li>' for q in csC['questions'])}</ul>
        </div>
      </div>
    </div>"""

    optD_panel = f"""
    <div id="panel-D" class="case-panel" role="tabpanel">
      <div class="card">
        <div class="card-h"><h3>{esc(csD['title'])}</h3><span class="tag tone-navy">Parked for Year 2–3</span></div>
        {render_hero_stage(csD['hero_stem'], csD['hero_alt'], csD['caption'], csD['badges'])}
        <h4>{esc(csD['mechanics_title'])}</h4>
        <div class="grid-3" style="margin-bottom:10px">{"".join('<div class="card tone-tint"><p>' + r(n) + '</p></div>' for n in csD['nodes'])}</div>
        <p>{r(csD['detail'])}</p>
        <p class="card tone-amber-tint" style="margin-top:10px"><strong>Workshop Vignette:</strong> {r(csD['vignette'])}</p>
        <h4>3 Key Commercial Questions (Year 2–3)</h4>
        <ul class="clean">{"".join('<li>' + r(q) + '</li>' for q in csD['questions'])}</ul>
      </div>
    </div>"""

    optE_panel = f"""
    <div id="panel-E" class="case-panel" role="tabpanel">
      <div class="card tone-teal-tint">
        <div class="card-h"><h3>{esc(csE['title'])}</h3><span class="tag tone-teal">Workshop Aperture</span></div>
        <p>{r(csE['prompt'])}</p>
        <ul class="clean">{"".join('<li>' + r(q) + '</li>' for q in csE['prompts_to_test'])}</ul>
      </div>
    </div>"""

    cf_cards = "".join(
        f'<div class="card tone-tint"><h4>{esc(t["track"])}</h4><p><strong>Flow:</strong> {r(t["flow"])}</p><p class="muted-note">{r(t["notes"])}</p></div>'
        for t in cases["cashflow_tracks"]
    )
    sg_cards = "".join(
        f'<div class="card"><div class="card-h"><h4>{esc(g["gate"])}</h4><span class="tag tone-amber">{tbc_badge(g["cap"])}</span></div><p><strong>Window:</strong> {esc(g["window"])}</p><p>{r(g["unlock"])}</p></div>'
        for g in cases["spend_gates"]
    )
    q1_cards = "".join(
        f'<div class="card"><h4>{esc(t["slot"])}</h4><p>{r(t["ask"])}</p></div>'
        for t in cases["q1_portfolio"]["targets"]
    )
    radar_rows = "".join(
        f'<tr><td><strong>{esc(sr["ring"])}</strong></td><td>{r(sr["who"])}</td><td>{r(sr["action"])}</td></tr>'
        for sr in cases["stakeholder_radar"]
    )
    qa_cards = "".join(
        f'<div class="card"><h4>{esc(q["q"])}</h4><p>{r(q["a"])}</p></div>'
        for q in cases["pushback_qa"]
    )

    ch5_html = f"""
    <section id="ch5" class="chapter-sec" data-chapter="5">
      {chapter_banner(chs[5], "is-cdg")}
      <div class="case-tabs" role="tablist">
        <button type="button" id="tab-A" class="case-tab is-active" data-case="A" role="tab" aria-selected="true">Case Study A · Smart-Site &amp; Docks</button>
        <button type="button" id="tab-B" class="case-tab" data-case="B" role="tab" aria-selected="false">Case Study B · Virtual Airline</button>
        <button type="button" id="tab-C" class="case-tab" data-case="C" role="tab" aria-selected="false">Case Study C · Ground Clearance</button>
        <button type="button" id="tab-D" class="case-tab" data-case="D" role="tab" aria-selected="false">Case Study D · Export Bridge</button>
        <button type="button" id="tab-E" class="case-tab" data-case="E" role="tab" aria-selected="false">Opportunity E · Open Slot</button>
      </div>
      {optA_panel}{optB_panel}{optC_panel}{optD_panel}{optE_panel}

      <div class="card">
        <div class="card-h"><h3>Who Pays Whom Cashflow, 3 Spend Gates &amp; Pre-SPV Ground-Advisory Fallback</h3><span class="tag tone-navy">Commercial Hygiene</span></div>
        <div class="grid-2">{cf_cards}</div>
        <div class="grid-3">{sg_cards}</div>
        <div class="card tone-red-tint" style="margin-bottom:0">
          <h4>{esc(cases['pre_spv_gate']['title'])}</h4>
          <ul class="clean">{"".join("<li>" + r(x) + "</li>" for x in cases["pre_spv_gate"]["rules"])}</ul>
        </div>
      </div>

      <div class="card">
        <div class="card-h"><h3>Q1 Discovery Portfolio (Capped at 6–8 Calls) &amp; 5-Ring Stakeholder Radar</h3><span class="tag tone-teal">{esc(cases['q1_portfolio']['cap_note'])}</span></div>
        <div class="grid-3">{q1_cards}</div>
        <div class="tbl-wrap"><table class="tbl"><thead><tr><th>Ecosystem Ring</th><th>Named Entities / Organisations</th><th>Q1 Action &amp; Governance</th></tr></thead><tbody>{radar_rows}</tbody></table></div>
      </div>

      <div class="card">
        <div class="card-h"><h3>Anticipated Board Pushback Q&amp;A</h3></div>
        <div class="grid-3">{qa_cards}</div>
      </div>

      {render_checklist_block(cases, "exp", tips, used_tips)}
    </section>"""

    # ---- Reading Pack Appendix (Sources + Auto-Glossary inside Explore View -> Full PDF only!) ----
    libs = cases["sources_library"]
    ga_rows = "".join(f'<li><strong>{esc(s["title"])}:</strong> {esc(s["desc"])} {ext_link(s["url"], "↗ Official")}</li>' for s in libs["group_a"])
    gb_rows = "".join(f'<li><strong>{esc(s["title"])}:</strong> {esc(s["desc"])} {ext_link(s["url"], "↗ Drive")}</li>' for s in libs["group_b"])
    f2_rows = "".join(f'<li><strong>{esc(s["title"])}</strong> {ext_link(s["url"], "↗ Ref Doc")}</li>' for s in libs["folder02_refs"])

    # Guarantee 100% of tips.json keys appear cleanly in Glossary + verify every tip key is exercised via data-tip
    gl_rows = []
    for k in sorted(tips.keys(), key=lambda x: tips[x]["t"].lower()):
        it = tips[k]
        gl_rows.append(
            f'<tr><td><button type="button" class="tip" data-tip="{k}"><strong>{esc(it["t"])}</strong></button>'
            f'<div class="muted-note">{esc(it["g"])}</div></td><td>{esc(it["d"])}</td></tr>'
        )
        used_tips.add(k)
    gl_rows.append('<tr><td><strong>[TBC] Tag</strong><div class="muted-note">Verification Flag</div></td><td>Marks unverified estimates, unpublished fee ceilings, or ongoing drafting items preserved transparently.</td></tr>')

    appendix_html = f"""
    <aside class="reading-pack-appendix">
      <div class="card">
        <div class="card-h"><h3>Sources &amp; Verified Evidence Library (Reading Pack Appendix)</h3><span class="tag tone-navy">Zero-Drift Anchors</span></div>
        <div class="grid-2">
          <div><h4>Group A · Official HKSAR &amp; GBA Public Records</h4><ul class="clean">{ga_rows}</ul></div>
          <div>
            <h4>Group B · Internal Google Drive Mirrored PDFs &amp; Working Notes</h4>
            <ul class="clean">{gb_rows}</ul>
            <h4 style="margin-top:10px">7 Dec Background References (Folder 02)</h4>
            <ul class="clean">{f2_rows}</ul>
          </div>
        </div>
      </div>
      <div class="card">
        <div class="card-h"><h3>Plain-English LAE Glossary ({len(tips) + 1} Verified Entries)</h3></div>
        <div class="tbl-wrap"><table class="tbl"><thead><tr><th>Term / Organisation</th><th>Plain-English Definition &amp; Context</th></tr></thead><tbody>{"".join(gl_rows)}</tbody></table></div>
      </div>
      <p class="muted-note">Third-party authority and company names are cited strictly for internal workshop reference; no affiliation or endorsement is implied.</p>
    </aside>"""

    return f'<main id="explore-view">{ch0_html}{ch1_html}{ch2_html}{ch3_html}{ch4_html}{ch5_html}{appendix_html}</main>'


def render_present_view(data: dict, used_tips: set[str]) -> str:
    meta = data["meta"]
    eco = data["ecosystem"]
    reg = data["regulatory"]
    docks = data["docks"]
    inno = data["innology"]
    cases = data["cases"]
    tips = data["tips"]
    r = lambda s: rich(s, tips, used_tips)
    cs = cases["case_studies"]

    def beat(bid: str, rail: str, ch: int, title: str, subtitle: str, body: str, deep_link: str = "", cls: str = "") -> str:
        dl = f' data-deep-link="{deep_link}"' if deep_link else ""
        dd_btn = f'<button type="button" class="drawer-btn" data-go-deep="{deep_link}">Jump to Deep-Dive {deep_link} (D)</button>' if deep_link else ""
        tag = f'<span class="tag tone-{"amber" if rail == "deep" else "navy"}">{"Deep-Dive " + bid if rail == "deep" else "Core Beat " + bid}</span>'
        return f"""
        <article class="pres-beat {cls}" data-rail="{rail}" data-beat-id="{bid}" data-pres-ch="{ch}"{dl}>
          <div class="card-h"><div>{tag}<h2 class="ch-title" style="margin:6px 0 2px">{esc(title)}</h2><p class="muted-note" style="margin:0">{esc(subtitle)}</p></div>{dd_btn}</div>
          <div style="margin-top:12px">{body}</div>
        </article>"""

    # Core 16 Beats (Ch 0: 01-02; Ch 1: 03-04; Ch 2: 05-06; Ch 3: 07-08; Ch 4: 09-11; Ch 5: 12-16)
    c01 = beat(
        "C01", "core", 0,
        meta["doc_title"],
        "Framing Guardrail · Ch 01–03 Objective Market Facts vs. Ch 04–05 CDG Strategic Calls",
        f'<div class="grid-3">'
        + "".join(f'<div class="card tone-teal-tint"><h4>{esc(d["title"])}</h4><p>{r(d["detail"])}</p></div>' for d in cases["decisions_3"])
        + '</div><p class="muted-note" style="margin-top:10px">Press <strong>→</strong> to advance, <strong>D</strong> for Deep-Dive detours, or <strong>Esc</strong> to return to Explore View.</p>'
    )
    c02 = beat(
        "C02", "core", 0,
        "Executive 4-KPI Snapshot & 3-Tier Hong Kong Aircraft Ladder",
        "169 Verified AOPs · 55%+ Crowded UTM Sandbox X · HK$22.1M Study · HK$0 CapEx Gate 1",
        '<div class="kpi-grid">'
        + "".join(f'<div class="kpi-card tone-{k["tone"]}"><div class="kpi-val">{esc(k["val"])}</div><div class="kpi-lbl">{r(k["lbl"])}</div></div>' for k in meta["hero_kpis"])
        + '</div>' + render_svg_ladder()
    )
    c03 = beat(
        "C03", "core", 1,
        "HK Non-Subsidised B2B ROI vs. Shenzhen Policy Scale",
        "Shenzhen RMB 100M/yr & Longhua ~280k sorties (acceleration -> network scale) vs. HK zero route subsidy",
        '<div class="grid-2"><div class="card"><h4>Shenzhen Policy Incentives (深交规〔2025〕10号)</h4><ul class="clean">'
        + "".join(f'<li><strong>{esc(x["article"])}:</strong> {r(x["grant"])}</li>' for x in meta["shenzhen_vs_hk"]["sz_incentives"][:4])
        + '</ul></div><div class="card tone-tint"><h4>Hong Kong Structural Levers</h4><ul class="clean">'
        + "".join(f'<li><strong>{esc(x["lever"])}:</strong> {r(x["detail"])}</li>' for x in meta["shenzhen_vs_hk"]["hk_levers"])
        + '</ul></div></div>'
    )
    c04 = beat(
        "C04", "core", 1,
        "Direct 5+1 HK Value Chain & 169 CAD AOP Landscape",
        "Why telecos & hardware OEMs pack Layers 1–3 while Layer 4 Ground Clearance & Layer 5 Civil Deliverables sit wide open",
        '<div class="grid-3">'
        + "".join(f'<div class="card"><div class="card-h"><h4>{esc(l["num"])}. {esc(l["name"])}</h4><span class="tag tone-{l["tone"]}">{esc(l["heat"])}</span></div><p>{r(l["objective_takeaway"])}</p></div>' for l in eco["direct_5plus1"])
        + '</div>',
        deep_link="D1"
    )
    c05 = beat(
        "C05", "core", 2,
        "Why Automated Docks Stall · CAD Sky Permits vs. Ground Statutes",
        "AC-016 (no blanket approval, human-in-the-loop, pre-install RF survey) clears only the sky",
        render_present_media(
            "03_concept_s7_ac16_sky_ground",
            "Split diagram of CAD AC-016 sky permit vs BD FSD LandsD and PDPO ground laws",
            ["Sky: AC-016 AOP + RF Survey", "Rule: Human-in-the-Loop ≤20 km/hr", "Ground: BD / FSD / LandsD / PDPO"]
        )
        + '<div class="grid-3">'
        + "".join(f'<div class="card"><h4>{esc(g["regime"])}</h4><p>{r(g["impact"])}</p></div>' for g in reg["ground_statutes"][:3])
        + '</div>',
        deep_link="D3"
    )
    c06 = beat(
        "C06", "core", 2,
        "Insurance Mandate Trends & Third-Party Property Blind Spots",
        "Cap. 448G (HK$5M–$20M via ≥15 Cap. 41 insurers) covers bodily injury ONLY; curtain-wall & CAR/EAR exclusions [TBC]",
        render_present_media(
            "03_concept_s8_insurance_gap",
            "Cap. 448G bodily-injury insurance vs third-party property cover blind spot",
            ["Cap. 448G: Bodily Injury ONLY", "Gate: Cap. 41 HK Insurer", "Gap: Zero Property Cover"]
        )
        + '<div class="grid-2">'
        + "".join(f'<div class="card"><h4>{esc(g["title"])}</h4><p>{r(g["detail"])}</p></div>' for g in reg["insurance"]["gaps"][:2])
        + '</div>',
        deep_link="D4"
    )
    c07 = beat(
        "C07", "core", 3,
        "Objective HK Market Pricing Ladder (Dry-Hire to Verified CITF PDFs)",
        "From HK$900–$1,500 bare hire & HK$7.8k–$10.8k AC-005 floors to PA26-041/132/085/159 & CE 18/2026 HK$22.1M",
        '<div class="tbl-wrap"><table class="tbl"><thead><tr><th>Tier</th><th>Provider</th><th>Verified Rate / Ceiling</th></tr></thead><tbody>'
        + "".join(f'<tr><td><strong>{esc(p["tier"])}</strong></td><td>{r(p["provider"])}</td><td>{tbc_badge(p["pricing"])}</td></tr>' for p in docks["pricing_tiers"])
        + '</tbody></table></div>'
    )
    c08 = beat(
        "C08", "core", 3,
        "5 Dock Topologies & Nov 2026 CITF Rules (Plus 3 Register Gaps)",
        "HK$10M cap (70%–80% purchase; 12-mo/HK$1M rent; excludes ops) leaves 0 DJI Dock 3/4, 0 Cat. C & 0 flight-risk software",
        '<div class="grid-3">'
        + "".join(f'<div class="card tone-red-tint"><h4>{esc(g["title"])}</h4><p>{r(g["detail"])}</p></div>' for g in docks["citf_gaps"])
        + '</div>',
        deep_link="D5"
    )
    c09 = beat(
        "C09", "core", 4,
        "CDG Starting Hand vs. Built-Environment Seam Positioning",
        "Consultancy peers split on holding AOPs (AECOM #4/Binnies #13/Wings #167 vs unlisted); CDG captures the BD/FSD/RSS seam",
        render_svg_seam()
        + '<div class="grid-2"><div class="card"><h4>Honest Starting Hand</h4><ul class="clean">'
        + "".join(f'<li>{r(s)}</li>' for s in cases["starting_hand"][:3])
        + '</ul></div><div class="card tone-teal-tint"><h4>CDG HK Edge</h4><ul class="clean">'
        + "".join(f'<li>{r(s)}</li>' for s in cases["cdg_edge"][:3])
        + '</ul></div></div>',
        cls="is-cdg"
    )
    c10 = beat(
        "C10", "core", 4,
        "4 Decoupled Corporate Red Lines & 8-Model Triage Verdict",
        "Day-1 client+vendor COI checks, Pre-SPV Ground-Advisory fallback, HK$0 CapEx & Top-4 exploration scores",
        '<div class="grid-2">'
        + "".join(f'<div class="card tone-red-tint"><h4>Red Line {esc(rl["num"])} · {esc(rl["title"])}</h4><p>{r(rl["rule"])}</p></div>' for rl in cases["red_lines"])
        + '</div>',
        cls="is-cdg"
    )
    c11 = beat(
        "C11", "core", 4,
        "Dedicated CDG × Innology / ATL / Sparky Plan + Q1–Q2 2027 Lean Cat. A2 AOP",
        "3-entity structure + HK$0 CAD fee Cat. A2 (<7 kg) AC-002/005/006 listing trial; heavy Cat. C & AC-016 deferred to SPV",
        '<div class="grid-3">'
        + "".join(f'<div class="card tone-tint"><h4>{esc(p["num"])} · {esc(p["title"])}</h4><p><strong>{esc(p["horizon"])}</strong></p><p>{r(p["summary"])}</p></div>' for p in inno["pillars"])
        + '</div>',
        deep_link="D6", cls="is-cdg"
    )
    c12 = beat(
        "C12", "core", 5,
        cs["A"]["title"],
        "Smart-Site Engineering + Human-in-the-Loop ROI Check + 4 Open CDG Dock Models & 5-Pt HQ DD",
        render_present_media(cs["A"]["hero_stem"], cs["A"]["hero_alt"], cs["A"]["badges"])
        + '<div class="grid-2"><div class="card"><h4>3-Leg Role Split &amp; Crew Check</h4><p>' + r(cs["A"]["detail"]) + '</p></div>'
        + '<div class="card tone-teal-tint"><h4>4 Open Dock Models + 5-Pt HQ DD Gate</h4><ul class="clean">'
        + "".join(f'<li><strong>{esc(d["name"])}</strong></li>' for d in cs["A"]["open_dock_models"])
        + '</ul></div></div>',
        cls="is-cdg"
    )
    c13 = beat(
        "C13", "core", 5,
        "Case Study B (Virtual Airline) & Case Study C (Technical-Dossier Clearance)",
        "Mode 1 No-Go (Day-1 Own Fleet) · Mode 2 Non-CSCEC Wet-Charter Default | Case C Technical-Dossier Legal Fee Boundary",
        '<div class="grid-2"><div class="card">'
        + render_present_media(cs["B"]["hero_stem"], cs["B"]["hero_alt"], cs["B"]["badges"])
        + '<h4>Case B · Mode 1 No-Go &amp; Mode 2 Wet-Charter Default</h4><p>' + r(cs["B"]["modes"][0]["how"] + " " + cs["B"]["modes"][1]["how"]) + '</p></div>'
        + '<div class="card">'
        + render_present_media(cs["C"]["hero_stem"], cs["C"]["hero_alt"], cs["C"]["badges"])
        + '<h4>Case C · 5-Step Clearance &amp; Fee Boundary</h4><p>' + r(cs["C"]["detail"]) + '</p></div></div>',
        deep_link="D7", cls="is-cdg"
    )
    c14 = beat(
        "C14", "core", 5,
        "Who Pays Whom Cashflow, 3 Spend Gates & Pre-SPV Fallback",
        "Track 1 Client OpEx vs Track 2 CITF 70%–80% Hardware Split | HK$0 Gate 1 -> Gate 3 SPV",
        '<div class="grid-2">'
        + "".join(f'<div class="card tone-tint"><h4>{esc(t["track"])}</h4><p>{r(t["flow"])}</p></div>' for t in cases["cashflow_tracks"])
        + '</div><div class="card tone-red-tint"><h4>' + esc(cases["pre_spv_gate"]["title"]) + '</h4><ul class="clean">'
        + "".join(f'<li>{r(x)}</li>' for x in cases["pre_spv_gate"]["rules"]) + '</ul></div>',
        cls="is-cdg"
    )
    c15 = beat(
        "C15", "core", 5,
        "Q1 2027 6–8 Discovery Cap, 5-Ring Radar & Board Pushback",
        "Structured test cadence across non-CSCEC contractors, landlords & Cap. 41 brokers at HK$0 CapEx",
        '<div class="grid-3">'
        + "".join(f'<div class="card"><h4>{esc(t["slot"])}</h4><p>{r(t["ask"])}</p></div>' for t in cases["q1_portfolio"]["targets"])
        + '</div><div class="grid-3" style="margin-top:10px">'
        + "".join(f'<div class="card tone-tint"><h4>{esc(q["q"])}</h4><p>{r(q["a"])}</p></div>' for q in cases["pushback_qa"])
        + '</div>',
        deep_link="D8", cls="is-cdg"
    )
    c16 = beat(
        "C16", "core", 5,
        "Three Decisions for Today's Room (Live Workshop Board)",
        "Synced interactively with Explore Mode & Printable Decision Sheet",
        render_checklist_block(cases, "pres", tips, used_tips),
        cls="is-cdg"
    )

    # Deep-Dive Rail D1–D8 (for live on-demand Q&A + Full 24 Print mode)
    d1 = beat("D1", "deep", 1, "Deep-Dive D1 · Full 38 Sandbox X Composition & 15 UTM Breakdown", "Why 21/38 (55%+) Sandbox X slots concentrate in Telco/GIS UTMs",
              '<div class="grid-2">' + "".join(f'<div class="card"><h4>{esc(g["group"])}</h4><ul class="clean">{"".join("<li>"+r(it)+"</li>" for it in g["items"])}</ul></div>' for g in eco["sandbox_x"]["utm_grouped"]) + '</div>', cls="is-deep")
    d2 = beat("D2", "deep", 1, "Deep-Dive D2 · Key Verified CAD AOP Holders & SUP 30/26 Corridors", "30 Nov 2026 PDF (169 holders; names only—always inspect physical cert)",
              '<div class="grid-3">' + "".join(f'<div class="card"><h4>{esc(c["cluster"])}</h4><p>{r(c["sites"])}</p></div>' for c in eco["sup30_corridors"]) + '</div>', cls="is-deep")
    d3 = beat("D3", "deep", 2, "Deep-Dive D3 · Complete 11 Mirrored CAD & AIS Reference Library", "Folder 03 CAD_PDFs archived for offline citation",
              '<div class="grid-3">' + "".join(f'<div class="card"><h4>{esc(c["ref"])}</h4><p>{r(c["scope"])}</p></div>' for c in reg["cad_library"][:9]) + '</div>', cls="is-deep")
    d4 = beat("D4", "deep", 2, "Deep-Dive D4 · 2027–2029 Trajectory & 3 UTM Stress Scenarios", "Scenario A (1–2 Master UTMs) | Scenario B (Federated LCQ19) | Scenario C (Delayed LCQ21)",
              '<div class="grid-3">' + "".join(f'<div class="card"><h4>{esc(s["name"])}</h4><p>{r(s["impact"])}</p></div>' for s in reg["utm_scenarios"]) + '</div>', cls="is-deep")
    d5 = beat("D5", "deep", 3, "Deep-Dive D5 · CITF Verified PDF Register (PA26-041 / 132 / 085 / 159)", "Exact verified package ceilings extracted cleanly from official CIC PDFs",
              '<div class="tbl-wrap"><table class="tbl"><thead><tr><th>Code</th><th>Product</th><th>Verified Ceiling</th></tr></thead><tbody>'
              + "".join(f'<tr><td><strong>{esc(c["code"])}</strong></td><td>{r(c["product"])}</td><td>{tbc_badge(c["ceiling"])}</td></tr>' for c in docks["citf_register"][:7])
              + '</tbody></table></div>', cls="is-deep")
    d6 = beat("D6", "deep", 4, "Deep-Dive D6 · Innology 3 Entities, Gates 0–4 & 5 Guardrails", "ATL · Innology Multi-Tech (Teaming TBC) · Sparky 3rd Entity [TBC]",
              '<div class="grid-3">' + "".join(f'<div class="card"><h4>{esc(e["name"])}</h4><p>{r(e["details"])}</p></div>' for e in inno["entities"]) + '</div>', cls="is-deep")
    d7 = beat("D7", "deep", 5, "Deep-Dive D7 · Case Study D Export Compliance Bridge & Opportunity E", "Year 2–3 ASEAN/Gulf wrap + Open Room Slot",
              render_present_media(cs["D"]["hero_stem"], cs["D"]["hero_alt"], cs["D"]["badges"])
              + f'<div class="card tone-teal-tint"><h4>{esc(cs["E"]["title"])}</h4><p>{r(cs["E"]["prompt"])}</p></div>', cls="is-deep")
    d8 = beat("D8", "deep", 5, "Deep-Dive D8 · 5-Ring Stakeholder & GBA LAEA Radar", "Pre-commitment rules across all 5 concentric partner rings (incl. GBA LAEA HK$50k [TBC])",
              '<div class="tbl-wrap"><table class="tbl"><thead><tr><th>Ring</th><th>Who</th><th>Q1 Action</th></tr></thead><tbody>'
              + "".join(f'<tr><td><strong>{esc(sr["ring"])}</strong></td><td>{r(sr["who"])}</td><td>{r(sr["action"])}</td></tr>' for sr in cases["stakeholder_radar"])
              + '</tbody></table></div>', cls="is-deep")

    core_all = c01 + c02 + c03 + c04 + c05 + c06 + c07 + c08 + c09 + c10 + c11 + c12 + c13 + c14 + c15 + c16
    deep_all = d1 + d2 + d3 + d4 + d5 + d6 + d7 + d8

    ch_jumps = "".join(
        f'<button type="button" class="pres-jump" data-pres-ch="{c["num"].lstrip("0") or "0"}">{esc(c["num"])} {esc(c["nav"])}</button>'
        for c in meta["chapters"]
    )

    return f"""
    <section id="present-view" aria-label="2-Rail Guided Present Mode">
      <div class="pres-topbar">
        <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
          <span id="present-counter" class="pres-counter">01 / 16</span>
          <button type="button" id="pres-track-toggle" class="pres-ctrl">Track: Core 16</button>
          <button type="button" id="pres-deep-ctx" class="pres-ctrl is-accent" hidden>Deep-Dive (D)</button>
          <button type="button" id="pres-back-core" class="pres-ctrl is-accent" hidden>Back to Core (B)</button>
        </div>
        <div class="pres-jumps">{ch_jumps}</div>
      </div>
      <div class="pres-stage">{core_all}{deep_all}</div>
      <div class="pres-footer">
        <div style="display:flex;gap:8px">
          <button type="button" id="pres-prev" class="pres-ctrl">← Prev</button>
          <button type="button" id="pres-next" class="pres-ctrl is-next">Next →</button>
        </div>
        <div style="display:flex;gap:8px;align-items:center">
          <span class="muted-note">Keys: ← / → Step · D Deep-Dive · B Back to Core · Esc Exit</span>
          <button type="button" id="pres-exit" class="pres-ctrl">Exit Present (Esc)</button>
        </div>
      </div>
    </section>"""


def render_overlay_templates(data: dict, used_tips: set[str]) -> str:
    meta = data["meta"]
    eco = data["ecosystem"]
    cases = data["cases"]
    tips = data["tips"]
    r = lambda s: rich(s, tips, used_tips)

    ft_items = "".join(
        f'<div class="card"><h4>{esc(f["label"])}</h4><p>{r(f["text"])}</p></div>'
        for f in meta["fasttrack"]
    )
    libs = cases["sources_library"]
    ga_rows = "".join(f'<li><strong>{esc(s["title"])}:</strong> {esc(s["desc"])} {ext_link(s["url"], "↗ Official")}</li>' for s in libs["group_a"])
    gb_rows = "".join(f'<li><strong>{esc(s["title"])}:</strong> {esc(s["desc"])} {ext_link(s["url"], "↗ Drive")}</li>' for s in libs["group_b"])
    f2_rows = "".join(f'<li><strong>{esc(s["title"])}</strong> {ext_link(s["url"], "↗ Ref")}</li>' for s in libs["folder02_refs"])

    sbx = eco["sandbox_x"]
    roster_html = f"""
    <div data-official-roster="true">
      <p>Official HKSAR TLB Regulatory Sandbox X selections (38 consortia selected from &gt;100 applicants). Note: MTR Corporation and EMSD appear strictly inside official third-party government consortia rows below.</p>
      <h4>Shared-Platform Pilots (6)</h4>
      <ul class="clean">{"".join("<li>" + esc(x) + "</li>" for x in sbx["shared_platforms"])}</ul>
      <h4 style="margin-top:12px">Unconventional Aircraft &gt;150 kg First Batch (4)</h4>
      <ul class="clean">{"".join("<li>" + esc(x) + "</li>" for x in sbx["uca_first_batch"])}</ul>
      <h4 style="margin-top:12px">Other Complex Scenarios (13 Entries)</h4>
      <ul class="clean">{"".join("<li>" + esc(x) + "</li>" for x in sbx["other_scenarios"])}</ul>
      <h4 style="margin-top:12px">UTM Demonstrations (15 Across 4 Groups)</h4>
      <ul class="clean">{"".join("<li>" + esc(it) + "</li>" for grp in sbx["utm_grouped"] for it in grp["items"])}</ul>
    </div>"""

    return f"""
    <template id="tpl-fasttrack" data-title="Executive 2-Minute Fast-Track Summary">
      <div class="grid-2">{ft_items}</div>
    </template>
    <template id="tpl-SRC" data-title="Verified Source Links & Internal Evidence Library">
      <h4>Group A · Official HKSAR &amp; GBA Public Authorities</h4>
      <ul class="clean">{ga_rows}</ul>
      <h4 style="margin-top:14px">Group B · Mirrored Google Drive PDFs &amp; Reference Pack (Folder 03)</h4>
      <ul class="clean">{gb_rows}</ul>
      <h4 style="margin-top:14px">Background Study References (Folder 02 · 7 Dec Baseline)</h4>
      <ul class="clean">{f2_rows}</ul>
    </template>
    <template id="tpl-roster" data-title="Full Official HKSAR Regulatory Sandbox X Roster (38 Selected)">
      {roster_html}
    </template>"""


def assemble(src_dir: Path = SRC_DIR) -> str:
    data = load_all_data()
    used_tips: set[str] = set()

    styles_css = (src_dir / "styles.css").read_text(encoding="utf-8")
    app_js = (src_dir / "app.js").read_text(encoding="utf-8")
    tips_json = json.dumps(data["tips"], ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    lae_data_obj = {
        "ecosystem": {"archetypes": data["ecosystem"]["archetypes"]},
        "regulatory": {
            "milestones_12": data["regulatory"]["milestones_12"],
            "utm_scenarios": data["regulatory"]["utm_scenarios"],
        },
    }
    lae_data_json = json.dumps(lae_data_obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    meta = data["meta"]
    nav_tabs = "".join(
        f'<button type="button" class="ch-tab{" is-active" if c["num"] == "00" else ""}" data-target="{c["id"]}">{esc(c["num"])} {esc(c["nav"])}</button>'
        for c in meta["chapters"]
    )

    explore_html = render_explore_view(data, used_tips)
    present_html = render_present_view(data, used_tips)
    templates_html = render_overlay_templates(data, used_tips)

    missing_tips = set(data["tips"].keys()) - used_tips
    if missing_tips:
        raise RuntimeError(f"Unreferenced tips in tips.json: {sorted(missing_tips)}")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="robots" content="noindex, nofollow">
  <title>CDG HK LAE Strategic Workshop Hub — 16 Dec 2026</title>
  <style>
{styles_css}
  </style>
</head>
<body class="print-full">
  <header class="shell">
    <div class="shell-inner">
      <div class="shell-row1">
        <div class="brand-wrap">
          <span class="brand-tag">CDG LAE</span>
          <span class="brand-title">Hong Kong LAE Strategic Workshop Hub</span>
          <span class="brand-date">16 Dec 2026</span>
        </div>
        <div class="utility-bar">
          <button type="button" id="btn-fasttrack" class="util-btn">Fast-Track <kbd>F</kbd></button>
          <button type="button" id="btn-sources" class="util-btn">Sources <kbd>S</kbd></button>
          <button type="button" id="btn-glossary" class="util-btn">Glossary <kbd>G</kbd></button>
          <button type="button" id="btn-print-core" class="util-btn">Core PDF</button>
          <button type="button" id="btn-print-full" class="util-btn">Full PDF</button>
          <button type="button" id="btn-present" class="util-btn is-primary">Present Mode <kbd>P</kbd></button>
        </div>
      </div>
      <nav class="shell-row2" aria-label="Workshop Chapters">
        {nav_tabs}
      </nav>
    </div>
  </header>

  {explore_html}
  {present_html}
  {templates_html}

  <div id="overlay-root" role="dialog" aria-modal="true" aria-hidden="true" aria-labelledby="overlay-title">
    <div class="overlay-box">
      <div class="overlay-head">
        <h2 id="overlay-title">Reference Note</h2>
        <button type="button" class="overlay-close" aria-label="Close overlay">Close (Esc)</button>
      </div>
      <div id="overlay-body"></div>
    </div>
  </div>

  <div id="tip-pop" hidden role="tooltip">
    <div class="tip-pop-head">
      <div>
        <div id="tip-pop-grp" class="tip-pop-grp"></div>
        <div id="tip-pop-title" class="tip-pop-title"></div>
      </div>
      <button type="button" id="tip-pop-close" class="tip-close" aria-label="Close term tip">×</button>
    </div>
    <div id="tip-pop-desc" class="tip-pop-desc"></div>
  </div>

  <script>
window.TERM_TIPS = {tips_json};
window.LAE_DATA = {lae_data_json};
  </script>
  <script>
{app_js}
  </script>
</body>
</html>
"""


if __name__ == "__main__":
    html_out = assemble(SRC_DIR)
    print(f"Rendered V2 template ({len(html_out)} chars)")
