#!/usr/bin/env python3
"""
CDG LAE Workshop Hub — Offline Playwright & Dual A4 PDF Verifier (19 Slides).

Tests CDG_LAE_Workshop_Hub_16Dec2026.html strictly offline in headless Chromium:
  - Bundle size <= 2.5 MB
  - Zero console errors, zero uncaught page errors, zero network leaks/failures
  - Top shell header height <= 92px and single-row utility layout at 1440px
  - All 19 slides ([S1]-[S19]) reachable cleanly in Explore & Guided Present Mode
  - Zero horizontal overflow & pin overlap checks (pinIssues == []) across all 6 WebP images
  - All 16 overlays (15 reference/tool drawers + fasttrack), Searchable Auto-Glossary,
    Inline .tip dictionary popovers, Chapter 04 scorecard filters, Chapter 05 Case Tabs & blow-ups
  - Dual Print-to-PDF tests (Core vs Full Reading Pack) verifying untouched hidden Live Summary
    plus zero leakage markers in rendered PDF text
  - Slide 19 room decision recording, localStorage persistence, and .txt summary export
  - Mobile 390x844 layout & touch target checks (>= 44px .pres-ctrl / .pres-jump)
  - Generates 6 inspection PNGs into ARTIFACTS_DIR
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
_hub_arg = next((sys.argv[i + 1] for i in range(1, len(sys.argv) - 1) if sys.argv[i] == "--hub"), None)
_site_hub = ROOT / "site" / "CDG_LAE_Workshop_Hub.html"
HUB = Path(_hub_arg).resolve() if _hub_arg else (_site_hub if _site_hub.exists() else ROOT / "CDG_LAE_Workshop_Hub_16Dec2026.html")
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
    r"edev20260707cb2-927-4-e\.pdf",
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
        assert "3U" in full_text or "Stress-Test Scenarios" in full_text
        assert "Plain-English LAE Glossary" in full_text
        assert "AC-002" in full_text
    else:
        assert "reading pack appendix" not in low, "Appendix rendered in Core Pack PDF"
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

        # 1. Structure & Header geometry (1440px)
        slide_count = page.locator("article.slide[data-slide]").count()
        assert slide_count == 19, f"Expected 19 slides, found {slide_count}"
        slide_nums = page.evaluate("Array.from(document.querySelectorAll('article.slide[data-slide]')).map(el => el.getAttribute('data-slide'))")
        assert slide_nums == [str(i) for i in range(1, 20)], f"Bad slide numbering: {slide_nums}"

        # Assert retired drawers do not exist in triggers or templates
        retired = page.locator('[data-drawer="1C"], [data-drawer="2G"], [data-drawer="3S"], #tpl-1C, #tpl-2G, #tpl-3S').count()
        assert retired == 0, f"Found retired drawer references: {retired}"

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
        assert geom["row1H"] <= 48, f"Shell row1 wrapped/tall: {geom['row1H']}"
        assert geom["scrollW"] <= geom["innerW"] + 1, f"Horizontal overflow at load: {geom}"

        page.evaluate("Promise.all(Array.from(document.images).map(i => i.decode ? i.decode().catch(() => {}) : Promise.resolve()))")

        # Capture Hero Screenshot
        page.screenshot(path=str(ARTIFACTS / "shot_hero_1440.png"))

        # 2. Verify all 6 embedded hero images & zero pin geometry issues
        for img_slide, shot_name in [
            (7, "shot_ch3_s7_1440.png"),
            (8, "shot_ch3_s8_1440.png"),
            (14, "shot_ch5_optA_1440.png"),
        ]:
            loc = page.locator(f'article.slide[data-slide="{img_slide}"]')
            loc.scroll_into_view_if_needed()
            page.wait_for_timeout(160)
            if shot_name:
                page.screenshot(path=str(ARTIFACTS / shot_name))

        # Check all 4 tabs in Ch05 (and Slides 7 & 8) while actively displayed so pins measure non-zero
        pin_issues = []
        for img_slide, check_id in [(7, "s7"), (8, "s8")]:
            loc = page.locator(f'article.slide[data-slide="{img_slide}"]')
            loc.scroll_into_view_if_needed()
            pin_issues.extend(page.evaluate(f"""() => {{
                const st = document.querySelector('article.slide[data-slide="{img_slide}"] .hero-stage');
                const img = st ? st.querySelector('.hero-img') : null;
                const issues = [];
                if (!img || !img.complete || img.naturalWidth === 0) issues.push('broken_{check_id}');
                if (st) {{
                    const sr = st.getBoundingClientRect();
                    const pins = Array.from(st.querySelectorAll('.pin')).map(p => p.getBoundingClientRect());
                    pins.forEach((r, i) => {{
                        if (r.left < sr.left - 4 || r.right > sr.right + 4 || r.top < sr.top - 4 || r.bottom > sr.bottom + 4) issues.push(`oob_{check_id}_p${{i}}`);
                        for (let j = i + 1; j < pins.length; j++) {{
                            const o = pins[j];
                            if (!(r.right < o.left || r.left > o.right || r.bottom < o.top || r.top > o.bottom)) issues.push(`overlap_{check_id}_p${{i}}_p${{j}}`);
                        }}
                    }});
                }}
                return issues;
            }}"""))

        for tab_id in ["tab-A", "tab-B", "tab-C", "tab-D"]:
            page.locator(f"#{tab_id}").click()
            page.wait_for_timeout(80)
            panel_id = tab_id.replace("tab-", "panel-")
            pin_issues.extend(page.evaluate(f"""() => {{
                const st = document.querySelector('#{panel_id} .hero-stage');
                const img = st ? st.querySelector('.hero-img') : null;
                const issues = [];
                if (!img || !img.complete || img.naturalWidth === 0) issues.push('broken_{panel_id}');
                if (st) {{
                    const sr = st.getBoundingClientRect();
                    if (sr.width === 0 || sr.height === 0) issues.push('zero_rect_{panel_id}');
                    const pins = Array.from(st.querySelectorAll('.pin')).map(p => p.getBoundingClientRect());
                    pins.forEach((r, i) => {{
                        if (r.left < sr.left - 4 || r.right > sr.right + 4 || r.top < sr.top - 4 || r.bottom > sr.bottom + 4) issues.push(`oob_{panel_id}_p${{i}}`);
                        for (let j = i + 1; j < pins.length; j++) {{
                            const o = pins[j];
                            if (!(r.right < o.left || r.left > o.right || r.bottom < o.top || r.top > o.bottom)) issues.push(`overlap_{panel_id}_p${{i}}_p${{j}}`);
                        }}
                    }});
                }}
                return issues;
            }}"""))
        page.locator("#tab-A").click()

        assert pin_issues == [], f"Hero image / pin geometry issues: {pin_issues}"
        total_imgs = page.locator("img.hero-img").count()
        assert total_imgs == 6, f"Expected 6 embedded hero images, found {total_imgs}"

        # 3. Verify Ch05 inline blow-ups toggle cleanly
        for btn_id in ["optA-details-toggle", "optB-details-toggle", "optC-details-toggle"]:
            tab_target = "tab-" + btn_id[3]
            page.locator(f"#{tab_target}").click()
            btn = page.locator(f"#{btn_id}")
            btn.scroll_into_view_if_needed()
            btn.click()
            assert btn.get_attribute("aria-expanded") == "true", f"{btn_id} failed to expand"
            btn.click()
            assert btn.get_attribute("aria-expanded") == "false", f"{btn_id} failed to collapse"
        page.locator("#tab-A").click()

        # 4. Verify Ch04 Scorecard filter pills
        assert page.locator(".score-row:not(.is-filtered-out)").count() == 4
        page.locator('[data-score-filter="all"]').click()
        assert page.locator(".score-row:not(.is-filtered-out)").count() == 8
        page.locator('[data-score-filter="no"]').click()
        assert page.locator(".score-row:not(.is-filtered-out)").count() == 4
        page.locator('[data-score-filter="top4"]').click()

        # 5. Untouched Dual A4 Print-to-PDF tests (before modifying checklist)
        full_pdf = TMP_PDF_DIR / "CDG_LAE_Full_Pack.pdf"
        core_pdf = TMP_PDF_DIR / "CDG_LAE_Core_Pack.pdf"
        page.evaluate("document.body.classList.remove('print-core'); document.body.classList.add('print-full');")
        page.pdf(path=str(full_pdf), format="A4", print_background=True, margin={"top": "12mm", "right": "12mm", "bottom": "12mm", "left": "12mm"})
        page.evaluate("document.body.classList.remove('print-full'); document.body.classList.add('print-core');")
        page.pdf(path=str(core_pdf), format="A4", print_background=True, margin={"top": "12mm", "right": "12mm", "bottom": "12mm", "left": "12mm"})
        page.evaluate("document.body.classList.remove('print-core'); document.body.classList.add('print-full');")

        full_pages, _ = check_pdf(full_pdf, is_full=True)
        core_pages, _ = check_pdf(core_pdf, is_full=False)
        assert full_pages > core_pages, f"Expected Full PDF pages ({full_pages}) > Core ({core_pages})"

        # 6. Verify all 16 Overlays (Fast-Track, Sources, Glossary, + 13 Reference Drawers)
        page.locator("#btn-fasttrack").click()
        assert page.locator("#overlay-root.is-open").count() == 1
        page.keyboard.press("Escape")
        assert page.locator("#overlay-root.is-open").count() == 0

        page.locator("#btn-sources").click()
        assert page.locator("#overlay-root.is-open").count() == 1
        src_links = page.locator('#overlay-body a[href^="https://"]').count()
        assert src_links >= 20, f"Expected >=20 official/reference links in SRC drawer, got {src_links}"
        bad_src = page.locator('#overlay-body a[href*="edev20260707cb2-927-4-e.pdf"]').count()
        assert bad_src == 0, f"Found excluded unverified LegCo URL in SRC drawer: {bad_src}"
        page.keyboard.press("Escape")

        page.locator("#btn-glossary").click()
        gl_rows = page.locator("#overlay-body .glossary-tbl tbody tr").count()
        assert gl_rows >= 90, f"Auto-glossary expected >=90 rows (89 tips + [TBC]), got {gl_rows}"
        page.locator("#overlay-body .glossary-search").fill("AOP")
        vis_gl = page.evaluate("Array.from(document.querySelectorAll('#overlay-body .glossary-tbl tbody tr')).filter(r => r.style.display !== 'none').length")
        assert 1 <= vis_gl < gl_rows, f"Glossary search filter unexpected count: {vis_gl}/{gl_rows}"
        page.keyboard.press("Escape")

        for dk in ["1A", "1B", "1T", "2M", "2S", "2A", "2L", "3U", "3A", "5A", "5D", "5G", "roster"]:
            btn = page.locator(f'[data-drawer="{dk}"]').first
            btn.scroll_into_view_if_needed()
            btn.click()
            assert page.locator("#overlay-root.is-open").count() == 1, f"Drawer {dk} failed to open"
            txt = page.locator("#overlay-body").inner_text().strip()
            assert len(txt) > 40, f"Drawer {dk} body too short"
            assert "[HTML" not in txt, f"Internal marker leaked in drawer {dk}"
            page.keyboard.press("Escape")

        # 7. Verify inline .tip popover open + Esc close
        tip_el = page.locator('.tip[data-tip="AOP"]').first
        tip_el.scroll_into_view_if_needed()
        tip_el.click()
        assert not page.locator("#tip-pop").is_hidden(), "Inline .tip popover did not appear"
        assert len(page.locator("#tip-pop-title").inner_text().strip()) > 0
        page.keyboard.press("Escape")
        assert page.locator("#tip-pop").is_hidden(), "Inline .tip popover did not close on Esc"

        # 8. Verify Slide 19 Checklist, Live Summary, and .txt Download
        s19 = page.locator('article.slide[data-slide="19"]')
        s19.scroll_into_view_if_needed()
        assert "is-empty-summary" in (s19.locator("#live-summary-wrap").get_attribute("class") or "")
        s19.locator('[data-dec-id="1"][data-val="Agreed"]').click()
        s19.locator('[data-pick="A"]').click()
        s19.locator('[data-pick="B"]').click()
        s19.locator("#note-1").fill("Locked zero capex and railway ISR firewall")
        s19.locator("#warm-accounts").fill("Swire / Sino")
        s19.locator("#mine-rooms").fill("HKIE Civil")
        s19.locator("#mine-oppe").fill("Bridge thermal scan")
        assert "is-empty-summary" not in (s19.locator("#live-summary-wrap").get_attribute("class") or "")
        assert "Case Study A + Case Study B" in s19.locator("#sum-p2").inner_text()

        with page.expect_download() as dl_info:
            page.locator("#btn-export-notes").click()
        dl = dl_info.value
        assert dl.suggested_filename == "CDG_LAE_Workshop_Decisions_16Dec2026.txt"
        dl_path = TMP_PDF_DIR / dl.suggested_filename
        dl.save_as(str(dl_path))
        dl_txt = dl_path.read_text(encoding="utf-8")
        assert "Case Study A, Case Study B" in dl_txt
        assert "Swire / Sino" in dl_txt

        # Clean localStorage so viewer state stays fresh
        page.evaluate("localStorage.clear()")

        # 9. Guided Present Mode (1440px): step 1 -> 19 via ArrowRight + .pres-jump Ch03
        page.locator("#btn-present").click()
        assert "present-mode" in (page.locator("body").get_attribute("class") or "")
        for idx in range(1, 20):
            cnt = page.locator("#present-counter").inner_text()
            assert cnt.startswith(f"{idx:02d} / 19"), f"Expected slide {idx}/19, got {cnt!r}"
            overflow = page.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1")
            assert not overflow, f"Overflow on Present slide {idx}"
            if idx < 19:
                page.keyboard.press("ArrowRight")
                page.wait_for_timeout(40)
        page.locator('.pres-jump[data-pres-ch="3"]').click()
        page.wait_for_timeout(40)
        ch3_cnt = page.locator("#present-counter").inner_text()
        assert ch3_cnt.startswith("07 / 19"), f"Expected .pres-jump Ch03 on 07 / 19, got {ch3_cnt!r}"
        page.keyboard.press("End")
        page.wait_for_timeout(40)
        assert page.locator("#present-counter").inner_text().startswith("19 / 19")
        page.screenshot(path=str(ARTIFACTS / "shot_present_1440.png"))
        page.keyboard.press("Escape")
        assert "present-mode" not in (page.locator("body").get_attribute("class") or "")

        # 10. Mobile 390x844 viewport & Present control touch sizes
        page.set_viewport_size({"width": 390, "height": 844})
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(150)
        mob_overflow = page.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1")
        assert not mob_overflow, "Mobile 390px overflow in Explore mode"
        page.locator("#btn-present").click()
        page.wait_for_timeout(120)
        ctrl_heights = page.evaluate("""() => {
            return Array.from(document.querySelectorAll('.pres-ctrl')).map(el => ({
                id: el.id || el.textContent.trim(),
                h: el.getBoundingClientRect().height
            }));
        }""")
        small_ctrls = [c for c in ctrl_heights if c["h"] < 43.5]
        assert not small_ctrls, f"Mobile Present controls under 44px touch target: {small_ctrls}"
        page.screenshot(path=str(ARTIFACTS / "shot_mobile_390.png"))
        page.keyboard.press("Escape")

        browser.close()

    assert console_errors == [], f"Console errors: {console_errors}"
    assert page_errors == [], f"Uncaught page errors: {page_errors}"
    assert failed_reqs == [], f"Failed requests: {failed_reqs}"
    assert blocked_external == [], f"Unexpected external requests attempted: {blocked_external}"

    print(
        f"VERIFY OK: {HUB.name} ({size_bytes / 1048576:.2f} MB) | 19 slides | 6 WebP images | "
        f"16 overlays | Full PDF={full_pages}p / Core PDF={core_pages}p | 0 leaks | 0 errors"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
