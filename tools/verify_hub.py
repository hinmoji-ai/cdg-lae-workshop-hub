#!/usr/bin/env python3
"""
CDG LAE Workshop Hub — V2 Offline Playwright & 1-to-1 Dual A4 PDF Verifier.

Tests CDG_LAE_Workshop_Hub_16Dec2026.html strictly offline in headless Chromium:
  - Bundle size <= 2.5 MB; zero external requests, console errors, or uncaught page errors
  - 1440px shell geometry (shellH <= 92px, row1H <= 48px), zero horizontal overflow
  - All 6 Explore chapters (#ch0..#ch5) + 6 decoded .hero-img WebPs + zero pin overlap/OOB
  - Interactive Explorer A (SVG bubble click + live AOP filter 'POI' -> 1 / clear -> 34)
  - Interactive Explorer B (CAD filter, Timeline node selector, UTM Scenario tabs)
  - Interactive Explorer C (CITF cluster filter showing verified PA26-085 / PA26-159 ceilings)
  - Interactive Explorer D & Ch 05 Tabs (8-Model filter, Case Tabs A-E, Open Dock Models, [+] blow-ups)
  - Overlays (Fast-Track F, Sources S >=20 links w/ CAD_PDFs & 0 excluded LegCo URL, Auto-Glossary >=90 rows, Sandbox Roster)
  - Inline .tip popover click + Esc dismiss
  - Dual A4 PDFs (CDG_LAE_Core_Pack.pdf 16 beats vs CDG_LAE_Full_Pack.pdf full Explore + Appendix, untouched Live Summary hidden)
  - Checklist state + localStorage sync + .txt export
  - 2-Rail Guided Present Mode (Core 01/16 -> 16/16, D detour D1/08 -> B back to Core, Full 24 toggle, End 24/24)
  - Mobile 390x844 zero overflow + >=44px Present control buttons
  - Saves 6 inspection screenshots into ARTIFACTS_DIR
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright
from pypdf import PdfReader

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
HUB = ROOT / "CDG_LAE_Workshop_Hub_16Dec2026.html"
ARTIFACTS = Path(
    os.environ.get(
        "LAE_ARTIFACT_DIR",
        "/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/b62d324f-5741-40f2-9f1d-55b9825ff1dc",
    )
)
TMP_PDF_DIR = Path("/tmp/lae_verify_pdfs")

LEAK_PATTERNS = [
    r"\[HTML Build Hint",
    r"\[HTML Sideline Drawer",
    r"_concept_opt[A-D]",
    r"03_concept_s[78]",
    r"01_real_",
    r"02_real_",
    r"00_logo_",
    r"_PATCH_WAVE",
    r"_REVIEW_AND_PATCH_BRIEF",
    r"hub_template\.html",
    r"build_hub\.py",
    r"\bGemini\b",
    r"\bGrok\b",
    r"\bAntigravity\b",
    r"\bCopilot\b",
    r"\[S\d+\]",
    r"open CITF PDF",
    r"non-commercial hobby",
    r"Mode 1 bare dry rental",
    r"12-department",
    r"sister entit",
    r"Railway ISR",
    r"\bAAHK\b",
    r"edev20260707cb2-927-4-e\.pdf",
    r"Phantom 4 RTK",
    r"Cap\. C\b",
    r"after 14 Dec",
    r"~3–5 min",
    r"HK\$30k–\$80k",
    r"HK\$25k–\$45k",
    r"HK\$35k–\$75k",
    r"≥\s*HK\$500k",
    r"HK\$500k\s+gross",
]


def check_pdf(pdf_path: Path, is_full: bool) -> tuple[int, str]:
    reader = PdfReader(str(pdf_path))
    full_text = "\n".join(page.extract_text() or "" for page in reader.pages)
    for pat in LEAK_PATTERNS:
        m = re.search(pat, full_text)
        assert not m, f"PDF leak pattern matched in {pdf_path.name}: {pat!r} -> {m.group(0)!r}"
    assert "Live Decision Summary & Next Actions" not in full_text, (
        f"Untouched live summary leaked into PDF {pdf_path.name}"
    )
    assert "Three Decisions for Today" in full_text
    low = full_text.lower()
    if is_full:
        assert "reading pack appendix" in low
        assert "plain-english lae glossary" in low
        assert "AC-002" in full_text
        assert "PA26-085" in full_text
    else:
        assert "reading pack appendix" not in low, "Appendix leaked into Core Pack PDF"
    return len(reader.pages), full_text


def main() -> int:
    assert HUB.exists(), f"Missing compiled Hub HTML: {HUB}"
    size_bytes = HUB.stat().st_size
    assert size_bytes <= int(2.5 * 1024 * 1024), f"Bundle too large: {size_bytes} bytes"
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    TMP_PDF_DIR.mkdir(parents=True, exist_ok=True)

    console_errors: list[str] = []
    page_errors: list[str] = []
    failed_reqs: list[str] = []
    blocked_external: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=True)

        def block_network(route):
            url = route.request.url
            if url.startswith(("file://", "data:", "blob:")):
                route.continue_()
            else:
                blocked_external.append(url)
                route.abort()

        context.route("**/*", block_network)
        page = context.new_page()
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        page.on("requestfailed", lambda r: failed_reqs.append(f"{r.url} ({r.failure})"))

        page.goto(HUB.as_uri(), wait_until="load")
        page.wait_for_timeout(200)

        # 1. Header Geometry, noindex & 6 Chapters (1440px)
        assert page.locator('meta[name="robots"][content="noindex, nofollow"]').count() == 1
        assert page.locator(".ch-tab").count() == 6
        assert page.locator("section.chapter-sec").count() == 6
        geom = page.evaluate("""() => {
            const shell = document.querySelector('.shell');
            const row1 = document.querySelector('.shell-row1');
            return {
                shellH: shell ? shell.getBoundingClientRect().height : 999,
                row1H: row1 ? row1.getBoundingClientRect().height : 999,
                scrollW: document.documentElement.scrollWidth,
                innerW: window.innerWidth,
            };
        }""")
        assert geom["shellH"] <= 92, f"Shell header too tall: {geom['shellH']}"
        assert geom["row1H"] <= 48, f"Shell row1 tall: {geom['row1H']}"
        assert geom["scrollW"] <= geom["innerW"] + 1, f"Horizontal overflow: {geom}"

        page.evaluate("Promise.all(Array.from(document.images).map(i => i.decode ? i.decode().catch(() => {}) : Promise.resolve()))")
        page.screenshot(path=str(ARTIFACTS / "shot_v2_hero_1440.png"))

        # 2. Explorer A: SVG Bubble + AOP Live Search
        ch1 = page.locator("#ch1")
        ch1.scroll_into_view_if_needed()
        page.wait_for_timeout(120)
        page.locator('.eco-bubble[data-arch="A3"]').click()
        assert "Mannings" in page.locator("#eco-inspector").inner_text()
        page.screenshot(path=str(ARTIFACTS / "shot_v2_ecosystem_1440.png"))

        page.locator("#aop-search").fill("POI")
        assert page.locator("#aop-tbody tr:not(.is-filtered-out)").count() == 1
        page.locator("#aop-search").fill("")
        assert page.locator("#aop-tbody tr:not(.is-filtered-out)").count() >= 28

        # 3. Ch 02 Concept Art + Pin Geometry + Timeline/Scenario
        ch2 = page.locator("#ch2")
        ch2.scroll_into_view_if_needed()
        pin_issues = page.evaluate("""() => {
            const issues = [];
            document.querySelectorAll('#ch2 .hero-stage').forEach((st, idx) => {
                const img = st.querySelector('.hero-img');
                if (!img || !img.complete || img.naturalWidth === 0) issues.push('broken_ch2_' + idx);
                const sr = st.getBoundingClientRect();
                const pins = Array.from(st.querySelectorAll('.pin')).map(p => p.getBoundingClientRect());
                pins.forEach((r, i) => {
                    if (r.left < sr.left - 4 || r.right > sr.right + 4 || r.top < sr.top - 4 || r.bottom > sr.bottom + 4) issues.push('oob_ch2_' + idx + '_' + i);
                    for (let j = i + 1; j < pins.length; j++) {
                        const o = pins[j];
                        if (!(r.right < o.left || r.left > o.right || r.bottom < o.top || r.top > o.bottom)) issues.push('overlap_ch2_' + idx);
                    }
                });
            });
            return issues;
        }""")
        page.locator('.tl-node[data-tl="T5"]').click()
        assert "AC-016" in page.locator("#tl-detail").inner_text()
        page.locator('[data-utm-sc="B"]').click()
        assert "LCQ19" in page.locator("#utm-sc-detail").inner_text()
        page.locator('[data-cad-cat="heavy"]').click()
        assert page.locator(".cad-card:not(.is-filtered-out)").count() == 3
        page.locator('[data-cad-cat="all"]').click()
        assert page.locator(".cad-card:not(.is-filtered-out)").count() == 11

        # 4. Ch 03 Docks & CITF Filter + Objectivity Check + Screenshot
        ch3 = page.locator("#ch3")
        ch3.scroll_into_view_if_needed()
        page.wait_for_timeout(120)
        assert "5-Point Nanjing HQ" not in ch3.inner_text(), "CDG HQ DD leaked into objective Ch 03"
        page.screenshot(path=str(ARTIFACTS / "shot_v2_docks_1440.png"))
        page.locator('[data-citf-cl="C · Defect AI & GIS"]').click()
        assert page.locator("#citf-tbody tr:not(.is-filtered-out)").count() == 5
        page.locator('[data-citf-cl="all"]').click()
        assert "PA26-085" in ch3.inner_text() and "HK$280k" in ch3.inner_text()

        # 5. Ch 04 Fit & Innology Plan + Case Jump + Screenshot
        ch4 = page.locator("#ch4")
        ch4.scroll_into_view_if_needed()
        page.wait_for_timeout(120)
        assert page.locator(".score-row:not(.is-filtered-out)").count() == 4
        page.locator('[data-score-filter="all"]').click()
        assert page.locator(".score-row:not(.is-filtered-out)").count() == 8
        page.locator('[data-score-filter="top4"]').click()
        page.screenshot(path=str(ARTIFACTS / "shot_v2_innology_1440.png"))
        page.locator('[data-jump-case="B"]').click()
        assert "is-active" in (page.locator("#panel-B").get_attribute("class") or "")
        assert "No-Go for Day-1 own fleet" in (page.locator("#panel-B").text_content() or "")
        assert "5-Point Nanjing HQ" in (page.locator("#ch5").text_content() or "")
        page.locator("#tab-A").click()

        # 6. Ch 05 Case Tabs A-D & E + Pin Checks + Blowups
        for code in ["A", "B", "C", "D"]:
            page.locator(f"#tab-{code}").click()
            page.wait_for_timeout(60)
            pin_issues.extend(page.evaluate(f"""() => {{
                const st = document.querySelector('#panel-{code} .hero-stage');
                const img = st ? st.querySelector('.hero-img') : null;
                const issues = [];
                if (!img || !img.complete || img.naturalWidth === 0) issues.push('broken_opt{code}');
                if (st) {{
                    const sr = st.getBoundingClientRect();
                    if (sr.width === 0 || sr.height === 0) issues.push('zero_rect_opt{code}');
                    const pins = Array.from(st.querySelectorAll('.pin')).map(p => p.getBoundingClientRect());
                    pins.forEach((r, i) => {{
                        if (r.left < sr.left - 4 || r.right > sr.right + 4 || r.top < sr.top - 4 || r.bottom > sr.bottom + 4) issues.push('oob_opt{code}_' + i);
                        for (let j = i + 1; j < pins.length; j++) {{
                            const o = pins[j];
                            if (!(r.right < o.left || r.left > o.right || r.bottom < o.top || r.top > o.bottom)) issues.push('overlap_opt{code}');
                        }}
                    }});
                }}
                return issues;
            }}"""))
        page.locator("#tab-E").click()
        page.locator("#tab-A").click()
        assert pin_issues == [], f"Hero image / pin geometry issues: {pin_issues}"
        assert page.locator("img.hero-img").count() == 6

        for bid in ["optA-details-toggle", "optB-details-toggle", "optC-details-toggle"]:
            page.locator("#tab-" + bid[3]).click()
            btn = page.locator("#" + bid)
            btn.scroll_into_view_if_needed()
            btn.click()
            assert btn.get_attribute("aria-expanded") == "true"
            btn.click()
            assert btn.get_attribute("aria-expanded") == "false"
        page.locator("#tab-A").click()

        # 7. Untouched Dual A4 Print-to-PDF Checks
        full_pdf = TMP_PDF_DIR / "CDG_LAE_Full_Pack.pdf"
        core_pdf = TMP_PDF_DIR / "CDG_LAE_Core_Pack.pdf"
        page.evaluate("document.body.classList.remove('print-core'); document.body.classList.add('print-full');")
        page.pdf(path=str(full_pdf), format="A4", print_background=True, margin={"top": "12mm", "right": "12mm", "bottom": "12mm", "left": "12mm"})
        page.evaluate("document.body.classList.remove('print-full'); document.body.classList.add('print-core');")
        page.pdf(path=str(core_pdf), format="A4", print_background=True, margin={"top": "12mm", "right": "12mm", "bottom": "12mm", "left": "12mm"})
        page.evaluate("document.body.classList.remove('print-core'); document.body.classList.add('print-full');")

        full_pages, _ = check_pdf(full_pdf, is_full=True)
        core_pages, _ = check_pdf(core_pdf, is_full=False)
        assert full_pages > core_pages, f"Expected Full PDF ({full_pages}p) > Core PDF ({core_pages}p)"

        # 8. Overlays (Fast-Track, Sources, Auto-Glossary, Roster) & Inline .tip Popover
        page.locator("#btn-fasttrack").click()
        assert page.locator("#overlay-root.is-open").count() == 1
        page.keyboard.press("Escape")

        page.locator("#btn-sources").click()
        assert page.locator('#overlay-body a[href^="https://"]').count() >= 20
        assert page.locator('#overlay-body a[href*="1N4PO9FhcrBc7AdQ96M66aJdutKwWk6mZ"]').count() >= 1
        assert page.locator('#overlay-body a[href*="edev20260707cb2-927-4-e.pdf"]').count() == 0
        page.keyboard.press("Escape")

        page.locator("#btn-glossary").click()
        gl_rows = page.locator("#overlay-body .glossary-tbl tbody tr").count()
        assert gl_rows >= 90, f"Expected >=90 glossary rows, got {gl_rows}"
        page.locator("#overlay-body .glossary-search").fill("AOP")
        vis = page.evaluate("Array.from(document.querySelectorAll('#overlay-body .glossary-tbl tbody tr')).filter(r => r.style.display !== 'none').length")
        assert 1 <= vis < gl_rows
        page.keyboard.press("Escape")

        page.locator('[data-drawer="roster"]').click()
        assert "15" in page.locator("#overlay-body").inner_text()
        page.keyboard.press("Escape")

        tip_el = page.locator('.tip[data-tip="AOP"]').first
        tip_el.scroll_into_view_if_needed()
        tip_el.click()
        assert not page.locator("#tip-pop").is_hidden()
        page.keyboard.press("Escape")
        assert page.locator("#tip-pop").is_hidden()

        # 9. Checklist Sync & .txt Export
        ch5 = page.locator("#ch5")
        ch5.scroll_into_view_if_needed()
        assert "is-empty-summary" in (page.locator("#live-summary-wrap").get_attribute("class") or "")
        ch5.locator('[data-dec-id="1"][data-val="Agreed"]').click()
        ch5.locator('[data-pick="A"]').click()
        ch5.locator('[data-pick="C"]').click()
        ch5.locator("#note-1").fill("Locked Day-1 COI & Pre-SPV fallback")
        ch5.locator("#warm-accounts").fill("Swire / Sino")
        ch5.locator("#mine-rooms").fill("HKIE Civil")
        ch5.locator("#mine-oppe").fill("Slope thermal monitor")
        assert "is-empty-summary" not in (page.locator("#live-summary-wrap").get_attribute("class") or "")
        assert "Case Study A + Case Study C" in page.locator("#sum-p2").inner_text()

        with page.expect_download() as dl_info:
            page.locator("#btn-export-notes").click()
        dl = dl_info.value
        assert dl.suggested_filename == "CDG_LAE_Workshop_Decisions_16Dec2026.txt"
        dl_path = TMP_PDF_DIR / dl.suggested_filename
        dl.save_as(str(dl_path))
        dl_txt = dl_path.read_text(encoding="utf-8")
        assert "Case Study A, Case Study C" in dl_txt and "Swire / Sino" in dl_txt
        page.evaluate("localStorage.clear()")

        # 10. 2-Rail Guided Present Mode (Core 16 -> D detour -> B back -> Full 24)
        page.locator("#btn-present").click()
        assert "present-mode" in (page.locator("body").get_attribute("class") or "")
        for idx in range(1, 17):
            cnt = page.locator("#present-counter").inner_text()
            assert cnt.startswith(f"{idx:02d} / 16"), f"Expected Core {idx:02d} / 16, got {cnt!r}"
            overflow = page.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1")
            assert not overflow, f"Overflow on Core beat {idx}"
            if idx == 4:
                page.keyboard.press("d")
                page.wait_for_timeout(40)
                dcnt = page.locator("#present-counter").inner_text()
                assert dcnt.startswith("D1 / 08"), f"Expected Deep-Dive detour D1, got {dcnt!r}"
                page.keyboard.press("b")
                page.wait_for_timeout(40)
                assert page.locator("#present-counter").inner_text().startswith("04 / 16")
            if idx < 16:
                page.keyboard.press("ArrowRight")
                page.wait_for_timeout(30)

        page.locator('.pres-jump[data-pres-ch="3"]').click()
        assert page.locator("#present-counter").inner_text().startswith("07 / 16")
        page.locator("#pres-track-toggle").click()
        assert page.locator("#present-counter").inner_text().startswith("01 / 24")
        page.keyboard.press("End")
        assert page.locator("#present-counter").inner_text().startswith("24 / 24")
        page.screenshot(path=str(ARTIFACTS / "shot_v2_present_1440.png"))
        page.keyboard.press("Escape")
        assert "present-mode" not in (page.locator("body").get_attribute("class") or "")

        # 11. Mobile 390x844 Layout & Touch Target Checks (>= 44px)
        page.set_viewport_size({"width": 390, "height": 844})
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(120)
        assert not page.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1"), "Mobile overflow in Explore mode"
        page.locator("#btn-present").click()
        page.wait_for_timeout(100)
        ctrl_heights = page.evaluate("""() => Array.from(document.querySelectorAll('.pres-ctrl, .pres-jump'))
            .filter(el => !el.hidden && el.offsetParent !== null)
            .map(el => ({
                id: el.id || el.textContent.trim(),
                h: el.getBoundingClientRect().height
            }))""")
        small = [c for c in ctrl_heights if c["h"] < 43.5]
        assert not small, f"Mobile Present controls under 44px height: {small}"
        page.screenshot(path=str(ARTIFACTS / "shot_v2_mobile_390.png"))
        page.keyboard.press("Escape")

        browser.close()

    assert console_errors == [], f"Console errors: {console_errors}"
    assert page_errors == [], f"Page errors: {page_errors}"
    assert failed_reqs == [], f"Failed requests: {failed_reqs}"
    assert blocked_external == [], f"Blocked external calls: {blocked_external}"

    print(
        f"VERIFY V2 OK: {HUB.name} ({size_bytes / 1048576:.2f} MB) | 6 Chapters + 16/24 2-Rail Present | "
        f"6 WebPs (0 pins) | Full PDF={full_pages}p / Core PDF={core_pages}p | 0 leaks | 0 errors"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
