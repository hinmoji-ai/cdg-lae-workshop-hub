#!/usr/bin/env python3
"""
CDG LAE Workshop Hub — Lightweight Content Review Exporter (< 0.5s, zero images).

Parses _hub_build_tools/hub_template.html using Python stdlib only and generates:
  1. _review_drafts/_CONTENT_REVIEW_DRAFT_16Dec2026.md  (flat, indexed redline script)
  2. _review_drafts/_LIGHT_REVIEW_16Dec2026.html         (<130 KB zero-image HTML reviewer)

Does NOT modify hub_template.html, run Playwright PDFs, or upload to Google Drive.
"""
from __future__ import annotations

import argparse
import html as htmlmod
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
SRC_DIR = (HERE / "src") if (HERE / "src").is_dir() else (ROOT / "src")
DEFAULT_TEMPLATE = HERE / "hub_template.html"
OUT_DIR = ROOT / "_review_drafts"
OUT_MD = OUT_DIR / "_CONTENT_REVIEW_DRAFT_16Dec2026.md"
OUT_HTML = OUT_DIR / "_LIGHT_REVIEW_16Dec2026.html"

VOID_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
}

BLOCK_TAGS = {
    "article", "aside", "blockquote", "div", "dl", "dt", "dd",
    "figcaption", "figure", "footer", "h1", "h2", "h3", "h4",
    "h5", "h6", "header", "hr", "li", "main", "nav", "ol",
    "p", "pre", "section", "table", "tbody", "thead", "tr", "ul",
}

DRAWER_ORDER = [
    "fasttrack", "roster", "1A", "2M", "2A", "2S",
    "1T", "2L", "1B", "3U", "3A", "5A", "5D", "5G", "SRC", "glossary",
]


class Node:
    __slots__ = ("tag", "attrs", "children", "text")

    def __init__(self, tag: str, attrs: dict[str, str] | None = None, text: str = ""):
        self.tag = tag  # "#text" for text nodes
        self.attrs = attrs or {}
        self.children: list[Node] = []
        self.text = text

    def cls_list(self) -> set[str]:
        return set((self.attrs.get("class") or "").split())

    def has_cls(self, name: str) -> bool:
        return name in self.cls_list()

    def iter_all(self):
        yield self
        for c in self.children:
            yield from c.iter_all()

    def find_first(self, tag: str | None = None, cls: str | None = None, id_: str | None = None) -> Node | None:
        for n in self.iter_all():
            if tag and n.tag != tag:
                continue
            if cls and not n.has_cls(cls):
                continue
            if id_ and n.attrs.get("id") != id_:
                continue
            return n
        return None

    def find_all(self, tag: str | None = None, cls: str | None = None) -> list[Node]:
        out = []
        for n in self.iter_all():
            if tag and n.tag != tag:
                continue
            if cls and not n.has_cls(cls):
                continue
            out.append(n)
        return out


class TreeBuilder(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.root = Node("document")
        self.stack: list[Node] = [self.root]
        self.raw_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): (htmlmod.unescape(v) if v is not None else "") for k, v in attrs}
        node = Node(t, attr_map)
        self.stack[-1].children.append(node)
        if t not in VOID_TAGS:
            self.stack.append(node)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): (htmlmod.unescape(v) if v is not None else "") for k, v in attrs}
        self.stack[-1].children.append(Node(t, attr_map))

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in VOID_TAGS:
            return
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == t:
                del self.stack[i:]
                break

    def handle_data(self, data: str) -> None:
        if data:
            self.stack[-1].children.append(Node("#text", text=htmlmod.unescape(data)))

    def handle_entityref(self, name: str) -> None:
        ch = htmlmod.unescape(f"&{name};")
        self.stack[-1].children.append(Node("#text", text=ch))

    def handle_charref(self, name: str) -> None:
        ch = htmlmod.unescape(f"&#{name};")
        self.stack[-1].children.append(Node("#text", text=ch))


def scrub_tokens(raw_html: str) -> str:
    txt = re.sub(r"<!--(?!\[).*?-->", "", raw_html, flags=re.S)

    def repl_token(m: re.Match) -> str:
        kind, body = m.group(1), m.group(2)
        parts = body.split("|")
        alt = parts[1].strip() if len(parts) > 1 else ""
        arg2 = parts[2].strip() if len(parts) > 2 else ""
        if kind in ("group", "disclaimer", "has", "photo"):
            return ""
        if kind == "hero":
            return f'<div class="rev-media"><strong>[Concept Artwork]</strong> {alt}</div>'
        if kind == "logo":
            return arg2
        return ""

    return re.sub(r"\{\{(logo|photo|hero|has|disclaimer|group):([^}]*)\}\}", repl_token, txt)


def extract_script_data(raw_html: str) -> tuple[dict[str, str], dict[str, str], dict[str, dict[str, str]], dict[str, dict[str, str]]]:
    import json
    m = re.search(r"<script>(.*?)</script>", raw_html, flags=re.S | re.I)
    if not m:
        return {}, {}, {}, {}
    js = m.group(1)

    def parse_js_obj(var_name: str) -> dict:
        if var_name == "TERM_TIPS" and (SRC_DIR / "tips.json").is_file():
            return json.loads((SRC_DIR / "tips.json").read_text(encoding="utf-8"))
        m_start = re.search(rf"var\s+{var_name}\s*=\s*\{{", js)
        if m_start:
            try:
                obj, _ = json.JSONDecoder().raw_decode(js[m_start.end() - 1 :])
                return obj
            except json.JSONDecodeError:
                pass
        pat = re.compile(rf"var\s+{var_name}\s*=\s*\{{(.*?)\n\s*\}};", re.S)
        mm = pat.search(js)
        if not mm:
            return {}
        body = "{" + mm.group(1) + "}"
        try:
            return json.loads(body)
        except json.JSONDecodeError:
            body2 = re.sub(r'([{\[,]\s*)([A-Za-z_][A-Za-z0-9_]*)\s*:', r'\1"\2":', body)
            body2 = re.sub(r",\s*(\}|\])", r"\1", body2)
            return json.loads(body2)

    drawer_titles = parse_js_obj("DRAWER_TITLES")
    dist_notes = parse_js_obj("DIST_NOTES")
    scatter_data = parse_js_obj("SCATTER_DATA")
    term_tips = parse_js_obj("TERM_TIPS")
    return drawer_titles, dist_notes, scatter_data, term_tips


def clean_ws(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def join_inline_pieces(children: list[Node]) -> str:
    acc = ""
    prev_tag = ""
    prev_cls: set[str] = set()
    for c in children:
        part = node_inline_md(c)
        if not part:
            continue
        ctag = c.tag
        ccls = c.cls_list() if hasattr(c, "cls_list") else set()
        if acc:
            last_ch = acc[-1]
            first_ch = part[0]
            needs_sep = (
                ctag in ("div", "p", "h1", "h2", "h3", "h4")
                or prev_tag in ("div", "p", "h1", "h2", "h3", "h4")
                or (prev_tag == "span" and ctag == "span" and bool((prev_cls & {"auth-badge", "auth-name", "kpi-val"}) or ("auth-role" in ccls)))
                or (prev_tag in ("strong", "b") and first_ch not in " \n\t.,;:!?)]—–/-")
            )
            if needs_sep and last_ch not in " \n\t([—–/:" and first_ch not in " \n\t.,;:!?)]—–/":
                if (prev_cls & {"step-k", "stat-num", "tier-k", "dist-label", "auth-badge", "auth-name", "kpi-val"}) or ("auth-role" in ccls):
                    acc += " — "
                elif prev_tag in ("strong", "b") and ctag == "#text" and not part.lstrip().startswith((":", "—", "·")):
                    if not acc.endswith(":**") and not acc.endswith(": "):
                        acc += ": "
                    else:
                        acc += " "
                else:
                    acc += " "
        acc += part
        prev_tag = ctag
        prev_cls = ccls
    return acc


def node_inline_md(node: Node) -> str:
    if node.tag == "#text":
        return node.text
    cls = node.cls_list()
    if node.tag == "br":
        return " "
    if (
        node.tag in ("script", "style", "svg", "input", "textarea")
        or "kpi-cue" in cls
        or "data-jump-opt" in node.attrs
        or (node.tag == "button" and "data-drawer" in node.attrs and not (cls & {"kpi-tile", "liab-pill"}))
    ):
        return ""
    if "tbc" in cls:
        inner = clean_ws(join_inline_pieces(node.children))
        return f"`{inner}`"
    if node.tag == "a":
        href = node.attrs.get("href", "")
        label = clean_ws(join_inline_pieces(node.children))
        if href.startswith(("http://", "https://")):
            return f"[{label}]({href})"
        return label
    inner = join_inline_pieces(node.children)
    if node.tag in ("strong", "b"):
        t = clean_ws(inner)
        return f"**{t}**" if t else ""
    if node.tag in ("em", "i"):
        t = clean_ws(inner)
        return f"*{t}*" if t else ""
    return inner


def escape_cell(s: str) -> str:
    s = clean_ws(s).replace("|", "\\|")
    return s or "—"


def table_to_md(tbl: Node) -> list[str]:
    rows = tbl.find_all("tr")
    if not rows:
        return []
    parsed: list[list[str]] = []
    for tr in rows:
        cells = [c for c in tr.children if c.tag in ("th", "td")]
        parsed.append([escape_cell(node_inline_md(c)) for c in cells])
    max_cols = max(len(r) for r in parsed)
    for r in parsed:
        while len(r) < max_cols:
            r.append("—")
    out = []
    out.append("| " + " | ".join(parsed[0]) + " |")
    out.append("| " + " | ".join(["---"] * max_cols) + " |")
    for r in parsed[1:]:
        out.append("| " + " | ".join(r) + " |")
    return out


def should_skip_for_md(node: Node) -> bool:
    cls = node.cls_list()
    if node.tag in ("script", "style", "template", "header", "footer"):
        return True
    if cls & {"print-only", "print-cover", "overlay-root", "filter-bar", "m5-tabs",
              "scen-tabs", "tl-rail", "checklist-toolbar", "action-row",
              "print-note-mirror", "status-row", "pick-row", "note-area",
              "inspector-card", "glossary-search"}:
        return True
    return False


def render_md_nodes(nodes: list[Node], dist_notes: dict[str, str], scatter_data: dict[str, dict[str, str]],
                    lines: list[str], in_slide_id: str = "") -> None:
    for n in nodes:
        if n.tag == "#text":
            continue
        if should_skip_for_md(n):
            continue
        cls = n.cls_list()

        # Diagram SVG -> concise structured summary (unless purely decorative aria-hidden)
        if n.tag == "svg":
            if n.attrs.get("aria-hidden") == "true":
                continue
            aria = n.attrs.get("aria-label", "").strip()
            texts = [clean_ws(node_inline_md(t)) for t in n.find_all("text")]
            texts = [t for t in texts if t]
            if aria:
                lines.append(f"> **[Diagram: {aria}]**")
            if "diagram" in cls and n.find_all("g"):
                g_items = [g for g in n.find_all("g") if "svg-node" in g.cls_list()]
                if any("data-scatter-layer" in g.attrs for g in g_items):
                    g_items = sorted(g_items, key=lambda g: g.attrs.get("data-scatter-layer", ""))
                for g in g_items:
                    g_txt = " · ".join(t for t in (clean_ws(node_inline_md(x)) for x in g.find_all("text")) if t)
                    if "data-scatter-layer" in g.attrs:
                        lk = g.attrs["data-scatter-layer"]
                        info = scatter_data.get(lk, {})
                        if info:
                            lines.append(f"> - **[{in_slide_id}-{lk}] {info.get('title', '')}** (`{info.get('badge', '')}`)")
                            lines.append(f">   - HK Status Today: {info.get('comp', '')}")
                            lines.append(f">   - What It Covers: {info.get('part', '')}")
                            lines.append(f">   - Open Gap / Room Question: **{info.get('verdict', '')}**")
                    elif g_txt:
                        lines.append(f"> - {g_txt}")
            lines.append("")
            continue

        # Chart 1 distribution box -> expand all bars + DIST_NOTES
        if "dist-box" in cls:
            lines.append("**Sandbox X Awarded Composition (`n = 38` from `>100` apps; Oct 2026 TLB):**")
            lines.append("")
            bar_idx = 0
            for b in n.find_all("button", cls="dist-bar-row"):
                bar_idx += 1
                key = b.attrs.get("data-dist-bar", "")
                lbl = clean_ws(node_inline_md(b.find_first(cls="dist-label") or b))
                num = clean_ws(node_inline_md(b.find_first(cls="dist-num") or b))
                note_html = dist_notes.get(key, "")
                note_txt = re.sub(r"<[^>]+>", "", htmlmod.unescape(note_html))
                lines.append(f"- **[{in_slide_id}-Bar{bar_idx}] {lbl} — `{num}`:** {clean_ws(note_txt)}")
            lines.append("")
            continue

        # Journey map cards -> clean summary list
        if "journey-wrap" in cls:
            lines.append("### Workshop Contents Map")
            lines.append("")
            for card in n.find_all("button", cls="journey-card"):
                idx_el = card.find_first(cls="journey-idx")
                pace_el = card.find_first(cls="journey-pace")
                title_el = card.find_first(cls="journey-title")
                verd_el = card.find_first(cls="journey-verdict")
                idx = clean_ws(node_inline_md(idx_el)) if idx_el else ""
                pace = clean_ws(node_inline_md(pace_el)) if pace_el else ""
                ttl = clean_ws(node_inline_md(title_el)) if title_el else ""
                vrd = clean_ws(node_inline_md(verd_el)) if verd_el else ""
                lines.append(f"- **Stage {idx} ({pace}) — {ttl}:** {vrd}")
            lines.append("")
            continue

        # Scenario panel tags [S8-ScenA] etc.
        if "scen-panel" in cls:
            sk = n.attrs.get("data-scen-panel", "")
            lines.append(f"#### [{in_slide_id}-Scen{sk}] Scenario {sk}")
            lines.append("")
            render_md_nodes(n.children, dist_notes, scatter_data, lines, in_slide_id)
            continue

        # Timeline detail tags [S7-T0]..[S7-T11]
        if "tl-detail" in cls:
            tk = n.attrs.get("data-tl-panel", "")
            h3 = n.find_first("h3")
            p = n.find_first("p")
            htxt = clean_ws(node_inline_md(h3)) if h3 else ""
            ptxt = clean_ws(node_inline_md(p)) if p else ""
            lines.append(f"- **[{in_slide_id}-T{tk}] {htxt}:** {ptxt}")
            continue

        # Hero artwork & photo tokens
        if "rev-media" in cls:
            lines.append(f"> {clean_ws(node_inline_md(n))}")
            lines.append("")
            continue
        if "pin-legend" in cls:
            pins = [clean_ws(node_inline_md(sp)) for sp in n.children if sp.tag == "span"]
            if pins:
                lines.append(f"> **Artwork Callouts:** {' | '.join(pins)}")
                lines.append("")
            continue
        if n.tag == "figcaption":
            lines.append(f"*{clean_ws(node_inline_md(n))}*")
            lines.append("")
            continue

        # Headings
        if n.tag in ("h1", "h2", "h3", "h4"):
            lvl = {"h1": "###", "h2": "###", "h3": "####", "h4": "#####"}[n.tag]
            txt = clean_ws(node_inline_md(n))
            if txt:
                lines.append(f"{lvl} {txt}")
                lines.append("")
            continue

        # Verdict lead / paragraphs
        if n.tag == "p":
            txt = clean_ws(node_inline_md(n))
            if txt:
                lines.append(f"> {txt}" if "verdict-lead" in cls else txt)
                lines.append("")
            continue

        # Lists
        if n.tag in ("ul", "ol"):
            idx_num = 1
            for li in n.children:
                if li.tag != "li":
                    continue
                prefix = f"{idx_num}." if n.tag == "ol" else "-"
                idx_num += 1
                sub_lists = [c for c in li.children if c.tag in ("ul", "ol")]
                if sub_lists:
                    inline_parts = [c for c in li.children if c.tag not in ("ul", "ol")]
                    head = clean_ws("".join(node_inline_md(c) for c in inline_parts))
                    if head:
                        lines.append(f"{prefix} {head}")
                    for sl in sub_lists:
                        for sub_li in sl.children:
                            if sub_li.tag == "li":
                                lines.append(f"  - {clean_ws(node_inline_md(sub_li))}")
                else:
                    lines.append(f"{prefix} {clean_ws(node_inline_md(li))}")
            lines.append("")
            continue

        # Tables
        if n.tag == "table":
            lines.extend(table_to_md(n))
            lines.append("")
            continue

        # Inline blowup toggle buttons -> crisp bold header above expanded body
        if n.tag == "button" and "inline-blowup-btn" in cls:
            txt = clean_ws(node_inline_md(n))
            if txt:
                lines.append(f"**{txt}**")
                lines.append("")
            continue

        # Inline drawer trigger buttons rendered inline outside action-row (e.g. slide-head)
        if n.tag == "button" and "data-drawer" in n.attrs:
            if in_slide_id.startswith("S"):
                continue
            dk = n.attrs["data-drawer"]
            lines.append(f"*See Supplement `[D-{dk}]`*")
            lines.append("")
            continue

        # Special containers first (e.g. kpi-strip / liab-strip use <button>, not block children)
        if "kpi-strip" in cls:
            tiles = []
            for k in n.children:
                if k.tag in ("div", "button") and "kpi-tile" in k.cls_list():
                    v = clean_ws(node_inline_md(k.find_first(cls="kpi-val") or k))
                    l = clean_ws(node_inline_md(k.find_first(cls="kpi-lbl") or k))
                    tiles.append(f"**{v}** — {l}")
            if tiles:
                lines.append("**Key Benchmarks:** " + " · ".join(tiles))
                lines.append("")
            continue

        if "price-stack" in cls:
            lines.append("**4-Tier Stepped HK Pricing & Value Stack:**")
            lines.append("")
            for ts in n.children:
                if ts.tag == "div" and "tier-step" in ts.cls_list():
                    lines.append(f"- {clean_ws(node_inline_md(ts))}")
            lines.append("")
            continue

        if "liab-strip" in cls:
            lines.append("**Cap. 448G Mandatory Liability Tiers (Bodily Injury & Death Only · Cap. 41 Gate):**")
            for lp in n.children:
                if lp.tag in ("div", "button") and "liab-pill" in lp.cls_list():
                    lines.append(f"- {clean_ws(node_inline_md(lp))}")
            lines.append("")
            continue

        if "auth-strip" in cls:
            chips = [clean_ws(node_inline_md(ch)) for ch in n.children if ch.tag == "div" and "auth-chip" in ch.cls_list()]
            if chips:
                lines.append("**Key Authorities:** " + " · ".join(chips))
                lines.append("")
            continue

        if "mech-strip" in cls or "step-bar" in cls or "ac16-grid" in cls or "cash-nodes" in cls:
            items = [clean_ws(node_inline_md(ch)) for ch in n.children if ch.tag == "div"]
            for it in items:
                if it:
                    lines.append(f"- {it}")
            lines.append("")
            continue

        if "debate-prompt" in cls or "vignette" in cls or "scen-trigger" in cls:
            txt = clean_ws(node_inline_md(n))
            if txt:
                lines.append(f"> {txt}")
                lines.append("")
            continue

        if "verdict-band" in cls:
            lines.append("> **HIGH-CONTRAST ANCHOR:**")
            sub_lines: list[str] = []
            render_md_nodes(n.children, dist_notes, scatter_data, sub_lines, in_slide_id)
            for sl in sub_lines:
                lines.append(("> " + sl) if sl else ">")
            lines.append("")
            continue

        if "kill-box" in cls:
            if not n.find_first("h3"):
                lines.append("**Blunt Proof Tests:**")
                lines.append("")
            render_md_nodes(n.children, dist_notes, scatter_data, lines, in_slide_id)
            continue

        if "decision-card" in cls:
            dnum = n.attrs.get("data-dec", "")
            h3 = n.find_first("h3")
            p = n.find_first("p")
            lines.append(f"#### [{in_slide_id}-Dec{dnum}] {clean_ws(node_inline_md(h3)) if h3 else ''}")
            if p:
                lines.append(clean_ws(node_inline_md(p)))
            pending_lbl = ""
            for ch in n.children:
                if ch.tag != "div":
                    continue
                ccls = ch.cls_list()
                if not ccls and not ch.attrs.get("id"):
                    pending_lbl = clean_ws(node_inline_md(ch))
                elif "pick-row" in ccls:
                    opts = [clean_ws(node_inline_md(b)) for b in ch.find_all("button")]
                    if opts:
                        prefix = f"- {pending_lbl} `" if pending_lbl else "- Options: `"
                        lines.append(prefix + "` | `".join(opts) + "`")
                        pending_lbl = ""
                elif "mine-grid" in ccls:
                    mf_lbls = [clean_ws(node_inline_md(mf.find_first("label"))) for mf in ch.find_all("div", cls="mine-field") if mf.find_first("label")]
                    if mf_lbls:
                        prefix = f"- {pending_lbl} `" if pending_lbl else "- Room Capture Fields: `"
                        lines.append(prefix + "` | `".join(mf_lbls) + "`")
                        pending_lbl = ""
            lines.append("")
            continue

        if "scene-grid" in cls:
            for sc in n.children:
                if sc.tag == "div" and "scene-card" in sc.cls_list():
                    lines.append(f"- {clean_ws(node_inline_md(sc))}")
            lines.append("")
            continue

        if "grid-4" in cls:
            subcards = [c for c in n.children if c.tag == "div" and "subcard" in c.cls_list()]
            if subcards:
                lines.append("**Live HK Proof Anchors:**")
                for c in subcards:
                    lines.append(f"- {clean_ws(node_inline_md(c))}")
                lines.append("")
                continue

        # Simple text leaf divs (cards without inner block tags)
        has_block_child = any(c.tag in BLOCK_TAGS or c.tag == "svg" for c in n.children)
        if not has_block_child and n.tag in ("div", "aside"):
            if "hero-stage" in cls:
                render_md_nodes(n.children, dist_notes, scatter_data, lines, in_slide_id)
                continue
            if "eyebrow" in cls:
                txt = clean_ws(node_inline_md(n))
                if txt:
                    lines.append(f"**{txt}**")
                    lines.append("")
                continue
            txt = clean_ws(node_inline_md(n))
            if txt and not ("slide-num" in cls or "t-kicker" in cls):
                lines.append(f"- {txt}")
            continue

        render_md_nodes(n.children, dist_notes, scatter_data, lines, in_slide_id)


KEEP_HTML_CLASSES = {"verdict-lead", "verdict-band", "debate-prompt", "vignette", "kill-box", "rev-media", "tbc", "eyebrow", "tip", "remark-bar", "cash-track", "cash-nodes", "cash-node", "ac16-grid", "ac16-item"}


def render_clean_html_nodes(nodes: list[Node], dist_notes: dict[str, str], scatter_data: dict[str, dict[str, str]],
                            in_slide_id: str = "", parent_tag: str = "") -> str:
    """Serialize parsed template tree into clean lightweight HTML for human reading."""
    parts: list[str] = []
    for n in nodes:
        if n.tag == "#text":
            txt = re.sub(r"\s+", " ", n.text)
            if not txt.strip() and parent_tag in ("ul", "ol", "table", "thead", "tbody", "tr", "section", "article"):
                continue
            parts.append(htmlmod.escape(txt))
            continue
        cls = n.cls_list()
        if n.tag in ("script", "style", "template", "header", "footer") or "data-jump-opt" in n.attrs:
            continue
        if cls & {"print-only", "print-cover", "overlay-root", "filter-bar", "m5-tabs",
                  "scen-tabs", "tl-rail", "checklist-toolbar", "action-row",
                  "print-note-mirror", "status-row", "pick-row", "note-area",
                  "acct-input", "mine-grid", "inspector-card", "glossary-search", "kpi-cue"}:
            # Keep quick option list & room-capture field prompts inside decision-card cleanly
            if "pick-row" in cls:
                opts = [clean_ws(node_inline_md(b)) for b in n.find_all("button")]
                if opts:
                    parts.append('<p class="rev-opts">Options: ' + " · ".join(f'<code>{htmlmod.escape(o)}</code>' for o in opts) + "</p>")
            elif "mine-grid" in cls:
                mf_lbls = [clean_ws(node_inline_md(mf.find_first("label"))) for mf in n.find_all("div", cls="mine-field") if mf.find_first("label")]
                if mf_lbls:
                    parts.append('<p class="rev-opts">Fields: ' + " · ".join(f'<code>{htmlmod.escape(f)}</code>' for f in mf_lbls) + "</p>")
            continue

        if n.tag == "svg":
            if n.attrs.get("aria-hidden") == "true":
                continue
            aria = n.attrs.get("aria-label", "").strip()
            g_items = [g for g in n.find_all("g") if "svg-node" in g.cls_list()]
            if any("data-scatter-layer" in g.attrs for g in g_items):
                g_items = sorted(g_items, key=lambda g: g.attrs.get("data-scatter-layer", ""))
            parts.append('<div class="rev-diagram">')
            if aria:
                parts.append(f'<div class="rev-diag-title">[Diagram] {htmlmod.escape(aria)}</div>')
            if g_items:
                parts.append("<ul>")
                for g in g_items:
                    if "data-scatter-layer" in g.attrs:
                        lk = g.attrs["data-scatter-layer"]
                        info = scatter_data.get(lk, {})
                        parts.append(
                            f'<li><span class="ref-tag" data-copy="{in_slide_id}-{lk}">[{in_slide_id}-{lk}]</span> '
                            f'<strong>{htmlmod.escape(info.get("title", ""))}</strong> '
                            f'<span class="rev-pill">{htmlmod.escape(info.get("badge", ""))}</span><br>'
                            f'<small>HK Status Today: {htmlmod.escape(info.get("comp", ""))} | What It Covers: {htmlmod.escape(info.get("part", ""))}</small><br>'
                            f'<strong>Open Gap / Room Question:</strong> {htmlmod.escape(info.get("verdict", ""))}</li>'
                        )
                    else:
                        g_txt = " · ".join(t for t in (clean_ws(node_inline_md(x)) for x in g.find_all("text")) if t)
                        if g_txt:
                            parts.append(f"<li>{htmlmod.escape(g_txt)}</li>")
                parts.append("</ul>")
            parts.append("</div>")
            continue

        if "dist-box" in cls:
            parts.append('<div class="rev-card"><h4>Sandbox X Awarded Composition (n = 38 from &gt;100 apps)</h4><ul>')
            b_idx = 0
            for b in n.find_all("button", cls="dist-bar-row"):
                b_idx += 1
                key = b.attrs.get("data-dist-bar", "")
                lbl = clean_ws(node_inline_md(b.find_first(cls="dist-label") or b))
                num = clean_ws(node_inline_md(b.find_first(cls="dist-num") or b))
                note_html = htmlmod.unescape(dist_notes.get(key, ""))
                parts.append(
                    f'<li><span class="ref-tag" data-copy="{in_slide_id}-Bar{b_idx}">[{in_slide_id}-Bar{b_idx}]</span> '
                    f'<strong>{htmlmod.escape(lbl)} ({htmlmod.escape(num)}):</strong> {note_html}</li>'
                )
            parts.append("</ul></div>")
            continue

        if "journey-wrap" in cls:
            parts.append('<div class="rev-card"><h4>Workshop Contents Map</h4><ol class="rev-journey">')
            for card in n.find_all("button", cls="journey-card"):
                idx_el = card.find_first(cls="journey-idx")
                pace_el = card.find_first(cls="journey-pace")
                title_el = card.find_first(cls="journey-title")
                verd_el = card.find_first(cls="journey-verdict")
                idx = clean_ws(node_inline_md(idx_el)) if idx_el else ""
                pace = clean_ws(node_inline_md(pace_el)) if pace_el else ""
                ttl = clean_ws(node_inline_md(title_el)) if title_el else ""
                vrd = clean_ws(node_inline_md(verd_el)) if verd_el else ""
                parts.append(f'<li><strong>Stage {htmlmod.escape(idx)} ({htmlmod.escape(pace)}) — {htmlmod.escape(ttl)}:</strong> {htmlmod.escape(vrd)}</li>')
            parts.append("</ol></div>")
            continue

        if n.tag == "button" and "inline-blowup-btn" in cls:
            txt = clean_ws(node_inline_md(n))
            if txt:
                parts.append(f'<p><strong>{htmlmod.escape(txt)}</strong></p>')
            continue

        if n.tag == "button" and "data-drawer" in n.attrs:
            dk = n.attrs["data-drawer"]
            if "kpi-tile" in cls or "liab-pill" in cls:
                inner = render_clean_html_nodes(n.children, dist_notes, scatter_data, in_slide_id, "div")
                parts.append(
                    f'<div class="rev-kpi">{inner} '
                    f'<a class="drawer-ref-link" href="#D-{htmlmod.escape(dk)}">[See Drawer D-{htmlmod.escape(dk)}]</a></div>'
                )
                continue
            if in_slide_id.startswith("S"):
                continue
            parts.append(f'<a class="drawer-ref-link" href="#D-{htmlmod.escape(dk)}">[See Drawer D-{htmlmod.escape(dk)}]</a>')
            continue

        if "hero-stage" in cls:
            parts.append(render_clean_html_nodes(n.children, dist_notes, scatter_data, in_slide_id, n.tag))
            continue

        out_cls = [c for c in n.attrs.get("class", "").split() if c in KEEP_HTML_CLASSES]
        if "scen-panel" in cls:
            sk = n.attrs.get("data-scen-panel", "")
            parts.append(f'<div class="rev-scen"><h4><span class="ref-tag" data-copy="{in_slide_id}-Scen{sk}">[{in_slide_id}-Scen{sk}]</span> Scenario {htmlmod.escape(sk)}</h4>')
            parts.append(render_clean_html_nodes(n.children, dist_notes, scatter_data, in_slide_id, n.tag))
            parts.append("</div>")
            continue
        if "tl-detail" in cls:
            tk = n.attrs.get("data-tl-panel", "")
            parts.append(f'<div class="rev-tl-item"><span class="ref-tag" data-copy="{in_slide_id}-T{tk}">[{in_slide_id}-T{tk}]</span>')
            parts.append(render_clean_html_nodes(n.children, dist_notes, scatter_data, in_slide_id, n.tag))
            parts.append("</div>")
            continue

        # Standard tag reconstruction (preserving clean semantic HTML)
        attrs_str = ""
        if out_cls:
            attrs_str += f' class="{htmlmod.escape(" ".join(out_cls))}"'
        if n.tag == "span" and "tip" in out_cls and "data-tip" in n.attrs:
            attrs_str += f' tabindex="0" data-tip="{htmlmod.escape(n.attrs["data-tip"])}"'
        if n.tag == "a" and n.attrs.get("href"):
            href = n.attrs["href"]
            if href.startswith(("http://", "https://", "#")):
                attrs_str += f' href="{htmlmod.escape(href)}"'
            if href.startswith(("http://", "https://")):
                attrs_str += ' target="_blank" rel="noopener"'
        if n.tag in VOID_TAGS:
            parts.append(f"<{n.tag}{attrs_str}>")
        else:
            inner = render_clean_html_nodes(n.children, dist_notes, scatter_data, in_slide_id, n.tag)
            if not inner.strip() and n.tag not in ("td", "th"):
                continue
            if n.tag == "span" and not attrs_str:
                parts.append(inner)
            else:
                parts.append(f"<{n.tag}{attrs_str}>{inner}</{n.tag}>")
    return "".join(parts)


def main() -> int:
    import json
    global OUT_DIR, OUT_MD, OUT_HTML
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out-dir", type=Path, default=OUT_DIR)
    ap.add_argument("--web-names", action="store_true", help="Write index.html and draft.md instead of dated filenames")
    args = ap.parse_args()
    OUT_DIR = args.out_dir
    OUT_MD = OUT_DIR / ("draft.md" if args.web_names else OUT_MD.name)
    OUT_HTML = OUT_DIR / ("index.html" if args.web_names else OUT_HTML.name)
    if SRC_DIR.is_dir():
        from build_hub import assemble_template
        raw = assemble_template(SRC_DIR)
    else:
        raw = DEFAULT_TEMPLATE.read_text(encoding="utf-8")
    drawer_titles, dist_notes, scatter_data, term_tips = extract_script_data(raw)
    scrubbed = scrub_tokens(raw)

    tb = TreeBuilder()
    tb.feed(scrubbed)
    doc = tb.root

    sections = [s for s in doc.find_all("section") if "data-ch" in s.attrs]
    templates = {t.attrs.get("id", "").removeprefix("tpl-"): t for t in doc.find_all("template") if t.attrs.get("id", "").startswith("tpl-")}

    # Collect slides for index and rendering
    slides_data: list[tuple[str, str, str, Node, int]] = []  # ref, ch_name, title, node, words
    ch_names = {
        "0": "Front Door",
        "1": "Chapter 01 · Market Reality Today",
        "2": "Chapter 02 · Demand, Crowding & Payers",
        "3": "Chapter 03 · Live Rules Today & 2027–2029 Forecast",
        "4": "Chapter 04 · Where CDG Fits, Partners & Screening",
        "5": "Chapter 05 · Case Studies, Money Flow & Calls",
    }

    for sec in sections:
        ch = sec.attrs["data-ch"]
        for art in sec.find_all("article"):
            if "data-slide" not in art.attrs:
                continue
            sn = art.attrs["data-slide"]
            ref = f"S{sn}"
            title = clean_ws(art.attrs.get("data-title", ""))
            # Rough word count from markdown export
            tmp_lines: list[str] = []
            render_md_nodes(art.children, dist_notes, scatter_data, tmp_lines, ref)
            wc = len(" ".join(tmp_lines).split())
            slides_data.append((ref, ch_names.get(ch, f"Chapter {ch}"), title, art, wc))

    drawer_rows: list[tuple[str, str, Node, int]] = []
    for dk in DRAWER_ORDER:
        if dk not in templates:
            continue
        t_node = templates[dk]
        dref = f"D-{dk}"
        dtitle = drawer_titles.get(dk, "Executive 2-Minute Fast-Track" if dk == "fasttrack" else dk)
        tmp_lines = []
        render_md_nodes(t_node.children, dist_notes, scatter_data, tmp_lines, dref)
        wc = len(" ".join(tmp_lines).split())
        drawer_rows.append((dref, dtitle, t_node, wc))

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    num_drawers = len(drawer_rows)
    num_tips = len(term_tips)
    tip_groups = [
        ("Company / Market Player", "Group 1 — Companies & Market Players"),
        ("HK Gov / Public Body", "Group 2 — Hong Kong Government Departments & Public Bodies"),
        ("Statutory / Technical Term", "Group 3 — Key Statutory, Technical & Commercial Terms"),
    ]

    n_slides = len(slides_data)
    last_ref = f"S{n_slides}"

    # ------------------------------------------------------------------ 1. Markdown Draft
    md_lines: list[str] = [
        "# CDG LAE Strategic Workshop Hub — Content Review Draft (16 Dec 2026)",
        "",
        f"> **Lightweight Review Mode:** Zero Base64 images or scripts. All {n_slides} slides (`[S1]`–`[{last_ref}]`), all 12 timeline items, all 3 UTM scenarios (`[D-3U]`), all 8 triage options, all {num_drawers} clickable drawers (`[D-*]`), and all {num_tips} inline dictionary tooltips (`[D-TIPS]`) are flattened below for fast word-level editing across multiple review rounds.",
        "> **How to Give Fast Redlines:** Reference any section by its bracket ID—for example: *`[S4] shorten bullet 2`*, *`[D-3U] adjust wording`*, *`[D-2L] update statutory note`*, or *`[D-TIPS] tweak CAD AC-016 note`*. Once content freezes, say **\"full deploy\"** to re-compile the final single-file HTML Hub.",
        "",
        f"## Index — Main Spine (`[S1]`–`[{last_ref}]`)",
        "",
        "| Ref | Chapter | Slide Title | ~Words |",
        "|---|---|---|---:|",
    ]
    total_main_words = 0
    for ref, ch_lbl, title, _, wc in slides_data:
        total_main_words += wc
        md_lines.append(f"| `[{ref}]` | {ch_lbl} | {escape_cell(title)} | {wc} |")
    md_lines.extend([
        f"| **TOTAL** | **Front Door + 5 Chapters** | **{n_slides} Sections Flattened** | **{total_main_words}** |",
        "",
        "## Index — Clickable Reference Drawers (`[D-*]`)",
        "",
        "| Ref | Drawer Title | ~Words |",
        "|---|---|---:|",
    ])
    for dref, dtitle, _, wc in drawer_rows:
        md_lines.append(f"| `[{dref}]` | {escape_cell(dtitle)} | {wc} |")
    md_lines.extend([
        f"| `[D-TIPS]` | Part C · Inline Hover / Click Dictionary ({num_tips} Entries) | — |",
        "", "---", "", f"## Part A — Main Reading Spine (`[S1]`–`[{last_ref}]`)", "",
    ])

    cur_ch = None
    for ref, ch_lbl, title, art, _ in slides_data:
        if ch_lbl != cur_ch:
            cur_ch = ch_lbl
            md_lines.extend([f"## {ch_lbl}", ""])
        md_lines.extend([f"### [{ref}] {title}", ""])
        render_md_nodes(art.children, dist_notes, scatter_data, md_lines, ref)
        # Note drawers linked from this slide
        linked_drawers = []
        seen_md: set[str] = set()
        for btn in art.find_all("button"):
            if "data-drawer" in btn.attrs:
                dk = btn.attrs["data-drawer"]
                if dk not in seen_md:
                    seen_md.add(dk)
                    linked_drawers.append(f"`[D-{dk}]`")
        if linked_drawers:
            md_lines.extend(["**Linked Supplements on Screen:** " + " · ".join(linked_drawers), ""])
        md_lines.append("")

    md_lines.extend(["---", "", f"## Part B — Clickable Reference Drawers (`[D-*]` · {num_drawers} Total)", ""])
    for dref, dtitle, t_node, _ in drawer_rows:
        md_lines.extend([f"### [{dref}] {dtitle}", ""])
        render_md_nodes(t_node.children, dist_notes, scatter_data, md_lines, dref)
        if dref == "D-glossary":
            md_lines.append(f"*Note: At runtime and in Print-to-PDF, the Glossary table is auto-populated directly from the **{num_tips} verified entries** in Part C (`[D-TIPS]`) below plus the `[TBC]` Marker rule.*")
        md_lines.append("")

    md_lines.extend(["---", "", f"## Part C — Inline Hover / Click Dictionary (`[D-TIPS]` · {num_tips} Entries)", ""])
    for grp_key, grp_heading in tip_groups:
        grp_items = [(k, v) for k, v in term_tips.items() if v.get("g") == grp_key]
        if not grp_items:
            continue
        md_lines.extend([f"### {grp_heading} ({len(grp_items)})", "", "| Key | Term / Organisation | Plain-English Definition |", "|---|---|---|"])
        for k, v in grp_items:
            md_lines.append(f"| `{escape_cell(k)}` | **{escape_cell(v.get('t', ''))}** | {escape_cell(v.get('d', ''))} |")
        md_lines.append("")

    OUT_MD.write_text("\n".join(md_lines), encoding="utf-8")

    # ------------------------------------------------------------------ 2. Lightweight HTML Reviewer
    jump_opts = [f'<option value="">Jump to section ([S1]–[{last_ref}], [D-*], or [D-TIPS])…</option>']
    for ref, ch_lbl, title, _, _ in slides_data:
        jump_opts.append(f'<option value="{ref}">[{ref}] {htmlmod.escape(title)}</option>')
    for dref, dtitle, _, _ in drawer_rows:
        jump_opts.append(f'<option value="{dref}">[{dref}] {htmlmod.escape(dtitle)}</option>')
    jump_opts.append(f'<option value="D-TIPS">[D-TIPS] Part C · Inline Hover / Click Dictionary ({num_tips} Entries)</option>')

    slide_cards_html: list[str] = []
    last_ch = None
    for ref, ch_lbl, title, art, wc in slides_data:
        if ch_lbl != last_ch:
            last_ch = ch_lbl
            slide_cards_html.append(f'<h2 class="rev-stage-head">{htmlmod.escape(ch_lbl)}</h2>')
        body_html = render_clean_html_nodes(art.children, dist_notes, scatter_data, ref, "article")
        drawer_chips = []
        seen_hd: set[str] = set()
        for btn in art.find_all("button"):
            if "data-drawer" in btn.attrs:
                dk = btn.attrs["data-drawer"]
                if dk not in seen_hd:
                    seen_hd.add(dk)
                    drawer_chips.append(f'<a class="drawer-ref-link" href="#D-{dk}">[Open Drawer D-{dk}]</a>')
        sup_bar = ('<div class="rev-sup-bar">Supplements: ' + " ".join(drawer_chips) + "</div>") if drawer_chips else ""
        slide_cards_html.append(
            f'<article class="rev-section" id="{ref}" data-kind="main">'
            f'<div class="rev-sec-top"><button type="button" class="ref-tag" data-copy="{ref}" title="Click to copy [{ref}]">[{ref}]</button>'
            f'<span class="rev-meta">{htmlmod.escape(ch_lbl)} · ~{wc} words</span></div>'
            f'{body_html}{sup_bar}</article>'
        )

    drawer_cards_html: list[str] = [f'<h2 class="rev-stage-head">Part B · Clickable Reference Drawers ([D-*] · {num_drawers} Total)</h2>']
    for dref, dtitle, t_node, wc in drawer_rows:
        body_html = render_clean_html_nodes(t_node.children, dist_notes, scatter_data, dref, "article")
        if dref == "D-glossary":
            body_html += f'<p><em>Auto-generated at runtime from the <strong>{num_tips} verified entries</strong> in <a href="#D-TIPS">[D-TIPS]</a> below plus the <code>[TBC]</code> Marker rule.</em></p>'
        drawer_cards_html.append(
            f'<article class="rev-section rev-drawer-card" id="{dref}" data-kind="drawer">'
            f'<div class="rev-sec-top"><button type="button" class="ref-tag tag-drawer" data-copy="{dref}" title="Click to copy [{dref}]">[{dref}]</button>'
            f'<span class="rev-meta">Supplement Drawer · ~{wc} words</span></div>'
            f'<h3>{htmlmod.escape(dtitle)}</h3>{body_html}</article>'
        )

    tips_tbl_parts: list[str] = []
    for grp_key, grp_heading in tip_groups:
        grp_items = [(k, v) for k, v in term_tips.items() if v.get("g") == grp_key]
        if not grp_items:
            continue
        rows_s = "".join(
            f'<tr><td><code>{htmlmod.escape(k)}</code></td><td><strong>{htmlmod.escape(v.get("t", ""))}</strong></td><td>{htmlmod.escape(v.get("d", ""))}</td></tr>'
            for k, v in grp_items
        )
        tips_tbl_parts.append(
            f'<h4>{htmlmod.escape(grp_heading)} ({len(grp_items)})</h4>'
            f'<table><thead><tr><th>Key</th><th>Term / Organisation</th><th>Plain-English Definition</th></tr></thead><tbody>{rows_s}</tbody></table>'
        )
    drawer_cards_html.append(
        f'<article class="rev-section rev-drawer-card" id="D-TIPS" data-kind="drawer">'
        f'<div class="rev-sec-top"><button type="button" class="ref-tag tag-drawer" data-copy="D-TIPS" title="Click to copy [D-TIPS]">[D-TIPS]</button>'
        f'<span class="rev-meta">Part C · Inline Hover / Click Dictionary ({num_tips} Entries)</span></div>'
        f'<h3>Part C · Inline Hover / Click Dictionary ({num_tips} Verified Entries)</h3>'
        f'<p>Dotted underlined terms anywhere in <code>[S1]</code>–<code>[{last_ref}]</code> or <code>[D-*]</code> open these definitions on hover, click/tap, or keyboard Enter/Esc.</p>'
        f'{"".join(tips_tbl_parts)}</article>'
    )

    index_rows_html = "".join(
        f'<tr><td><a href="#{ref}">[{ref}]</a></td><td>{htmlmod.escape(ch_lbl)}</td><td>{htmlmod.escape(title)}</td><td style="text-align:right">{wc}</td></tr>'
        for ref, ch_lbl, title, _, wc in slides_data
    )
    term_tips_json = json.dumps(term_tips, ensure_ascii=False).replace("</", "<\\/")

    light_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CDG LAE Workshop · Lightweight Content Review (16 Dec 2026)</title>
<style>
:root{{--paper:#F7F5F0;--card:#FFFFFF;--rule:#DFD9CC;--navy:#0F4C81;--navy-deep:#0A3560;--navy-soft:#EBF1F6;--teal:#215B58;--teal-soft:#E4F0EE;--amber:#7A4C0B;--amber-soft:#FBF1DE;--ink:#1E2833;--ink-2:#4B5563;--mono:ui-monospace,Consolas,monospace;--sans:system-ui,-apple-system,"Segoe UI",Arial,"Microsoft JhengHei",sans-serif;--serif:Georgia,"Noto Serif TC",serif}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--paper);color:var(--ink);font-family:var(--sans);font-size:15.5px;line-height:1.58;overflow-wrap:anywhere}}
h1,h2,h3,h4{{font-family:var(--serif);color:var(--ink);margin:0 0 .5em;line-height:1.25}}
p,ul,ol{{margin:0 0 .85em;max-width:78ch}}
a{{color:var(--navy)}}
.eyebrow{{font-family:var(--mono);font-size:.74rem;text-transform:uppercase;letter-spacing:.05em;color:var(--ink-2);margin-bottom:4px}}
.rev-bar{{position:sticky;top:0;z-index:30;background:rgba(247,245,240,.97);border-bottom:1px solid var(--rule);backdrop-filter:blur(6px)}}
.rev-bar-inner{{max-width:940px;margin:0 auto;padding:8px 18px;display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between}}
.rev-title{{font-family:var(--serif);font-weight:700;font-size:.98rem;color:var(--navy)}}
.rev-controls{{display:flex;flex-wrap:wrap;gap:6px;align-items:center;max-width:100%;min-width:0}}
.btn-m{{min-height:34px;padding:4px 10px;border-radius:6px;border:1px solid #C8C0AF;background:#fff;font-size:.78rem;font-weight:600;cursor:pointer}}
.btn-m.is-active{{background:var(--navy);border-color:var(--navy);color:#fff}}
.inp-s,.sel-j{{min-height:34px;padding:4px 9px;border-radius:6px;border:1px solid #C8C0AF;background:#fff;font-size:.80rem;max-width:100%;min-width:0}}
.sel-j{{max-width:min(320px,100%)}}
.wrap{{max-width:940px;margin:0 auto;padding:18px 18px 64px}}
.rev-intro,.rev-section{{background:var(--card);border:1px solid var(--rule);border-radius:9px;padding:18px 22px;margin-bottom:16px;overflow-x:auto}}
.rev-stage-head{{margin:24px 0 10px;padding-bottom:6px;border-bottom:2px solid var(--navy);color:var(--navy);font-size:1.28rem}}
.rev-sec-top{{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:8px}}
.ref-tag{{display:inline-block;font-family:var(--mono);font-size:.76rem;font-weight:700;color:var(--navy);background:var(--navy-soft);border:1px solid #B8CEE0;padding:2px 8px;border-radius:5px;cursor:pointer}}
.tag-drawer{{color:var(--teal);background:var(--teal-soft);border-color:#9EC9C6}}
.rev-meta{{font-family:var(--mono);font-size:.74rem;color:var(--ink-2)}}
.verdict-lead{{border-left:3px solid var(--teal);padding:3px 0 3px 11px;font-weight:600}}
.verdict-band{{background:#EBF1F6;border:1px solid #B8CEE0;border-left:4px solid var(--navy);border-radius:8px;padding:12px 15px;margin:10px 0}}
.debate-prompt,.vignette,.kill-box,.rev-card,.rev-diagram,.rev-scen,.rev-tl-item,.rev-kpi,.cash-track{{background:#FAF8F4;border:1px solid var(--rule);border-radius:7px;padding:10px 13px;margin:9px 0}}
.remark-bar{{background:var(--navy-soft);border:1px solid #B8CEE0;border-left:4px solid var(--navy);border-radius:7px;padding:9px 13px;margin:10px 0;font-size:.88rem}}
.ac16-grid,.cash-nodes{{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:8px;margin:8px 0}}
.ac16-item,.cash-node{{background:#fff;border:1px solid var(--rule);border-left:3px solid var(--navy);border-radius:6px;padding:8px 10px;font-size:.84rem}}
.rev-media{{background:#FDF7EA;border:1px dashed #C98A2B;border-radius:6px;padding:7px 11px;font-size:.86rem;margin:8px 0}}
.drawer-ref-link{{display:inline-block;margin:4px 6px 4px 0;font-family:var(--mono);font-size:.76rem;font-weight:700;background:var(--teal-soft);color:var(--teal);padding:2px 8px;border-radius:5px;text-decoration:none}}
.rev-sup-bar{{margin-top:10px;padding-top:8px;border-top:1px dashed var(--rule);font-size:.82rem}}
table{{width:100%;border-collapse:collapse;font-size:.86rem;margin:8px 0}}
th,td{{padding:7px 9px;border:1px solid var(--rule);vertical-align:top;text-align:left}}
th{{background:#EFECE4;color:var(--navy)}}
.tbc{{font-family:var(--mono);font-size:.78em;font-weight:700;color:var(--amber);background:var(--amber-soft);border:1px solid #E3BA74;padding:1px 5px;border-radius:4px}}
body.hl-tbc .tbc{{background:#F59E0B;color:#111;border-color:#B45309;box-shadow:0 0 0 2px rgba(245,158,11,.3)}}
.tip{{border-bottom:1.5px dotted rgba(15,76,129,.55);cursor:help;border-radius:2px}}
.tip:hover,.tip:focus-visible,.tip.is-pinned{{background:var(--navy-soft);color:var(--navy-deep);outline:none}}
.tip-pop{{position:fixed;z-index:95;width:max-content;max-width:min(330px,calc(100vw - 24px));background:var(--navy-deep);color:#F7F9FB;border:1px solid #2A5B8C;border-radius:9px;padding:10px 13px;box-shadow:0 12px 28px rgba(10,25,41,.28);font-size:.82rem;line-height:1.45}}
.tip-pop[hidden]{{display:none}}
.tip-pop-head{{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:3px}}
.tip-pop-grp{{font-family:var(--mono);font-size:.66rem;text-transform:uppercase;letter-spacing:.05em;color:#B9D4EC;font-weight:700}}
.tip-pop-close{{border:0;background:rgba(255,255,255,.14);color:#fff;border-radius:4px;width:22px;height:22px;cursor:pointer;display:none;align-items:center;justify-content:center;padding:0}}
.tip-pop.is-pinned .tip-pop-close{{display:inline-flex}}
.tip-pop-title{{font-family:var(--serif);font-weight:700;font-size:.90rem;color:#fff;margin-bottom:3px}}
.tip-pop-body{{color:#E4ECF4;margin:0}}
.hidden{{display:none !important}}
.toast{{position:fixed;bottom:16px;right:16px;background:var(--navy);color:#fff;padding:7px 13px;border-radius:7px;font-size:.82rem;opacity:0;transition:opacity .15s ease;pointer-events:none}}
.toast.show{{opacity:1}}
</style>
</head>
<body>
<header class="rev-bar">
  <div class="rev-bar-inner">
    <div>
      <div class="rev-title">CDG LAE Workshop · Content Review Draft (16 Dec 2026)</div>
      <div style="font-size:.74rem;color:var(--ink-2)">Lightweight text-only mode (0 images · {num_tips} live tooltip terms) · Click any [S#] or [D-*] badge to copy reference ID</div>
    </div>
    <div class="rev-controls">
      <button type="button" class="btn-m is-active" id="mode-main">Main Spine (S1–{last_ref})</button>
      <button type="button" class="btn-m" id="mode-all">Main + All {num_drawers} Drawers &amp; Dict</button>
      <button type="button" class="btn-m" id="mode-tbc">Highlight [TBC]</button>
      <select class="sel-j" id="rev-jump" aria-label="Jump to section">{''.join(jump_opts)}</select>
      <input type="search" class="inp-s" id="rev-search" placeholder="Search keyword…" aria-label="Filter sections">
    </div>
  </div>
</header>

<main class="wrap">
  <section class="rev-intro">
    <h1>Content Review Outline (For Multi-Round Edits Before Full Deploy)</h1>
    <p>All <strong>{n_slides} main sections</strong>, <strong>12 timeline entries</strong>, <strong>3 UTM scenarios</strong>, <strong>8 triage options</strong>, <strong>{num_drawers} clickable drawers</strong>, and <strong>{num_tips} interactive dictionary entries</strong> (hover or click any dotted term) are flattened here with zero heavy graphics. Reply with short redlines like <code>[S4] shorten bullet 2</code>, <code>[S10-ScenA] tweak...</code>, or <code>[D-TIPS] refine...</code>; once frozen, say <strong>“full deploy”</strong> to update the final HTML Hub.</p>
    <details>
      <summary style="cursor:pointer;font-weight:700;color:var(--navy)">Open Quick Contents Index ({len(slides_data)} Slides · ~{total_main_words} main words)</summary>
      <table><thead><tr><th>Ref</th><th>Chapter</th><th>Slide Title</th><th style="text-align:right">~Words</th></tr></thead><tbody>{index_rows_html}</tbody></table>
    </details>
  </section>

  <div id="main-list">
    {''.join(slide_cards_html)}
  </div>

  <div id="drawer-list" class="hidden">
    {''.join(drawer_cards_html)}
  </div>
</main>
<div id="tip-pop" class="tip-pop" role="tooltip" hidden>
  <div class="tip-pop-head"><span class="tip-pop-grp" id="tip-pop-grp"></span><button type="button" class="tip-pop-close" id="tip-pop-close" aria-label="Close definition">✕</button></div>
  <div class="tip-pop-title" id="tip-pop-title"></div>
  <div class="tip-pop-body" id="tip-pop-body"></div>
</div>
<div class="toast" id="toast">Copied</div>
<script>
(function(){{
  var TERM_TIPS = {term_tips_json};
  var mMain = document.getElementById("mode-main");
  var mAll = document.getElementById("mode-all");
  var mTbc = document.getElementById("mode-tbc");
  var dList = document.getElementById("drawer-list");
  var sInput = document.getElementById("rev-search");
  var jSel = document.getElementById("rev-jump");
  var toast = document.getElementById("toast");
  var cards = Array.prototype.slice.call(document.querySelectorAll(".rev-section"));
  var includeDrawers = false;

  function applyFilters() {{
    var q = (sInput.value || "").trim().toLowerCase();
    var showDrawers = includeDrawers || q.length > 0;
    dList.classList.toggle("hidden", !showDrawers);
    cards.forEach(function(c) {{
      var isD = c.getAttribute("data-kind") === "drawer";
      var vis = (!isD || showDrawers) && (!q || c.textContent.toLowerCase().indexOf(q) >= 0);
      c.classList.toggle("hidden", !vis);
    }});
  }}
  mMain.addEventListener("click", function() {{
    includeDrawers = false; mMain.classList.add("is-active"); mAll.classList.remove("is-active"); applyFilters();
  }});
  mAll.addEventListener("click", function() {{
    includeDrawers = true; mAll.classList.add("is-active"); mMain.classList.remove("is-active"); applyFilters();
  }});
  mTbc.addEventListener("click", function() {{
    var on = document.body.classList.toggle("hl-tbc");
    mTbc.classList.toggle("is-active", on);
  }});
  sInput.addEventListener("input", applyFilters);
  jSel.addEventListener("change", function() {{
    var id = jSel.value;
    if (!id) return;
    if (id.indexOf("D-") === 0) {{ includeDrawers = true; mAll.classList.add("is-active"); mMain.classList.remove("is-active"); applyFilters(); }}
    var el = document.getElementById(id);
    if (el) el.scrollIntoView({{ behavior: "smooth", block: "start" }});
  }});
  document.querySelectorAll(".drawer-ref-link").forEach(function(a) {{
    a.addEventListener("click", function() {{
      includeDrawers = true; mAll.classList.add("is-active"); mMain.classList.remove("is-active"); applyFilters();
    }});
  }});
  document.querySelectorAll("[data-copy]").forEach(function(b) {{
    b.addEventListener("click", function() {{
      var tag = "[" + b.getAttribute("data-copy") + "]";
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(tag).catch(function(){{}});
      toast.textContent = "Copied " + tag;
      toast.classList.add("show");
      setTimeout(function(){{ toast.classList.remove("show"); }}, 1200);
    }});
  }});

  /* Lightweight #tip-pop controller */
  var tipPop = document.getElementById("tip-pop"), tipGrp = document.getElementById("tip-pop-grp"), tipTitle = document.getElementById("tip-pop-title"), tipBody = document.getElementById("tip-pop-body"), tipCloseBtn = document.getElementById("tip-pop-close");
  var activeTipEl = null, tipPinned = false, tipTimer = null;
  function posTip(el) {{
    var r = el.getBoundingClientRect(), vw = window.innerWidth || 1024, vh = window.innerHeight || 768;
    tipPop.style.visibility = "hidden"; tipPop.hidden = false;
    var pw = tipPop.offsetWidth || 300, ph = tipPop.offsetHeight || 90;
    var left = Math.max(12, Math.min(r.left, vw - pw - 12));
    var top = (r.bottom + 8 + ph > vh - 12 && r.top - ph - 8 >= 12) ? (r.top - ph - 8) : Math.min(vh - ph - 12, r.bottom + 8);
    tipPop.style.left = Math.round(left) + "px"; tipPop.style.top = Math.round(Math.max(12, top)) + "px";
    tipPop.style.visibility = "";
  }}
  function openTip(el, pin) {{
    var e = TERM_TIPS[el.getAttribute("data-tip")];
    if (!e) return;
    if (tipTimer) clearTimeout(tipTimer);
    if (activeTipEl && activeTipEl !== el) activeTipEl.classList.remove("is-pinned");
    activeTipEl = el; tipPinned = !!pin;
    tipGrp.textContent = e.g; tipTitle.textContent = e.t; tipBody.textContent = e.d;
    tipPop.classList.toggle("is-pinned", tipPinned); el.classList.toggle("is-pinned", tipPinned);
    tipPop.hidden = false; posTip(el);
  }}
  function closeTip(restore) {{
    if (tipTimer) clearTimeout(tipTimer);
    var prev = activeTipEl, was = !tipPop.hidden;
    if (activeTipEl) activeTipEl.classList.remove("is-pinned");
    activeTipEl = null; tipPinned = false; tipPop.hidden = true; tipPop.classList.remove("is-pinned");
    if (restore && was && prev && prev.focus) prev.focus();
    return was;
  }}
  document.addEventListener("mouseover", function(ev) {{
    var el = ev.target && ev.target.closest ? ev.target.closest(".tip[data-tip]") : null;
    if (el) {{ if (tipTimer) clearTimeout(tipTimer); if (!tipPinned) openTip(el, false); return; }}
    if (ev.target && ev.target.closest && ev.target.closest("#tip-pop")) {{ if (tipTimer) clearTimeout(tipTimer); }}
  }});
  document.addEventListener("mouseout", function(ev) {{
    if (tipPinned) return;
    var from = ev.target && ev.target.closest ? ev.target.closest(".tip[data-tip], #tip-pop") : null;
    var to = ev.relatedTarget && ev.relatedTarget.closest ? ev.relatedTarget.closest(".tip[data-tip], #tip-pop") : null;
    if (from && !to) tipTimer = setTimeout(function(){{ if (!tipPinned) closeTip(false); }}, 120);
  }});
  document.addEventListener("focusin", function(ev) {{
    var el = ev.target && ev.target.closest ? ev.target.closest(".tip[data-tip]") : null;
    if (el && !tipPinned) openTip(el, false);
  }});
  document.addEventListener("click", function(ev) {{
    var el = ev.target && ev.target.closest ? ev.target.closest(".tip[data-tip]") : null;
    if (el) {{ ev.preventDefault(); ev.stopPropagation(); if (tipPinned && activeTipEl === el) closeTip(false); else openTip(el, true); return; }}
    if (ev.target && ev.target.closest && ev.target.closest("#tip-pop")) return;
    if (activeTipEl) closeTip(false);
  }});
  document.addEventListener("keydown", function(ev) {{
    if (ev.key === "Escape" && closeTip(true)) {{ ev.preventDefault(); return; }}
    var el = ev.target && ev.target.closest ? ev.target.closest(".tip[data-tip]") : null;
    if (el && (ev.key === "Enter" || ev.key === " ")) {{ ev.preventDefault(); if (tipPinned && activeTipEl === el) closeTip(false); else openTip(el, true); }}
  }});
  tipCloseBtn.addEventListener("click", function(ev){{ ev.stopPropagation(); closeTip(true); }});
  window.addEventListener("scroll", function(){{ if (activeTipEl && !tipPop.hidden) {{ if (tipPinned) posTip(activeTipEl); else closeTip(false); }} }}, {{ capture: true, passive: true }});
}})();
</script>
</body>
</html>
"""
    OUT_HTML.write_text(light_html, encoding="utf-8")

    md_kb = OUT_MD.stat().st_size / 1024
    html_kb = OUT_HTML.stat().st_size / 1024
    print(f"EXPORTED REVIEW FILES ({len(slides_data)} slides, {len(drawer_rows)} drawers, {num_tips} glossary tooltips):")
    print(f"  MD  : {OUT_MD} ({md_kb:.1f} KB, {total_main_words} main words)")
    print(f"  HTML: {OUT_HTML} ({html_kb:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
