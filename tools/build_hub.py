#!/usr/bin/env python3
"""
CDG LAE Workshop Hub — single-file bundler.

Reads the authorable template (hub_template.html), compresses every image found in
../assets and ../assets/logos, embeds them as Base64 data URIs, and writes one
offline, email-safe HTML file next to the assets folder.

Usage
  python build_hub.py                         # local folder (e.g. Google Drive for Desktop)
  python build_hub.py --assets PATH --out PATH
  python build_hub.py --from-drive            # pull assets + Content Bank from the LAE Drive folder
  python build_hub.py --from-drive --publish  # ...and update the published HTML in Drive in place

Template tokens (resolved at build time — nothing is hidden with JavaScript):
  {{logo:STEM|ALT|FALLBACK_HTML}}  logo image if present, else the fallback HTML (may be empty)
  {{photo:STEM|ALT|CAPTION}}       <figure> with photo + caption if present, else nothing
  {{hero:STEM|ALT}}                concept illustration <img> if present, else an editorial panel
  {{has:STEM|CLASS}}               CLASS if the asset exists, else empty
  {{disclaimer:GROUP}}             third-party-logo disclaimer, only if a gov_/pub_/co_ logo rendered in GROUP
  {{group:GROUP}}                  sets the current group for subsequent logo tokens (no output)
Requires: Python 3.9+ and Pillow (pip install Pillow).
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import html
import io
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

try:
    from PIL import Image, ImageOps
except ImportError:  # pragma: no cover
    sys.exit("Pillow is required:  pip install Pillow")

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SRC_DIR = (HERE / "src") if (HERE / "src").is_dir() else (ROOT / "src")
OUT_NAME = "CDG_LAE_Workshop_Hub_16Dec2026.html"

PARTIAL_HTML_ORDER = [
    "shell_head.html",
    "ch00_cover.html",
    "ch01_today.html",
    "ch02_market.html",
    "ch03_rules.html",
    "ch04_fit.html",
    "ch05_cases.html",
    "ch05_drawers.html",
    "shell_foot.html",
]


def assemble_template(src_dir: Path = SRC_DIR) -> str:
    """Assemble modular src/ partials into a single hub_template.html string."""
    styles_css = (src_dir / "styles.css").read_text(encoding="utf-8")
    app_js = (src_dir / "app.js").read_text(encoding="utf-8")
    tips_obj = json.loads((src_dir / "tips.json").read_text(encoding="utf-8"))
    tips_json = json.dumps(tips_obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    body_html = "\n".join(
        (src_dir / name).read_text(encoding="utf-8").rstrip("\n")
        for name in PARTIAL_HTML_ORDER
        if (src_dir / name).is_file()
    ) + "\n"
    return (
        body_html
        .replace("{{styles_css}}", styles_css)
        .replace("{{app_js}}", app_js)
        .replace("{{tips_json}}", tips_json)
    )

# Drive IDs (LAE / 01_Active_Workshop_Content_Bank_and_HTML)
DRIVE_FOLDER_01 = "1lj_gwNwG60cPVSSYe9Pjn3LB010Q-Kj8"
DRIVE_ASSETS = "1lDiWQ0mgLFtrdQAE4Gl8X5mTLtCnjLHE"
DRIVE_LOGOS = "1-5VlsQBdsOE22FU2A5kSMf2pePYOxAAX"
DRIVE_CONTENT_BANK = "1YICFcErPUtfkle5xa5X_y0E67akKktWmNJhJ8HekTQo"

IMG_EXT = {".jpg", ".jpeg", ".png", ".webp", ".svg"}
PHOTO_MAX_W = 1200
LOGO_MAX_H = 80
LOGO_MAX_KB = 25
SIZE_BUDGET = int(2.5 * 1024 * 1024)
PHOTO_TARGETS_KB = [150, 120, 100, 85, 70]
PARTNER_GATED = "00_logo_innology_aerovision"
THIRD_PARTY_PREFIXES = ("gov_", "pub_", "co_")

DISCLAIMER = (
    '<p class="mark-disclaimer">Third-party authority and company logos are displayed strictly '
    "for internal workshop reference; no affiliation or endorsement is implied.</p>"
)

TOKEN_RE = re.compile(r"\{\{(logo|photo|hero|has|disclaimer|group):([^}]*)\}\}")


# ----------------------------------------------------------------------------- assets
def scan_assets(assets_dir: Path) -> dict[str, Path]:
    """Map file stem -> path for assets/ and assets/logos/ (first match wins: webp > png > jpg)."""
    found: dict[str, Path] = {}
    pref = {".svg": 0, ".webp": 1, ".png": 2, ".jpg": 3, ".jpeg": 3}
    for d in (assets_dir, assets_dir / "logos"):
        if not d.is_dir():
            continue
        for p in sorted(d.iterdir()):
            if p.suffix.lower() in IMG_EXT and p.is_file():
                cur = found.get(p.stem)
                if cur is None or pref[p.suffix.lower()] < pref[cur.suffix.lower()]:
                    found[p.stem] = p
    return found


def _webp(im: Image.Image, q: int, lossless: bool = False) -> bytes:
    b = io.BytesIO()
    im.save(b, "WEBP", quality=q, method=6, lossless=lossless)
    return b.getvalue()


def compress_photo(path: Path, target_kb: int) -> tuple[bytes, str, tuple[int, int]]:
    im = ImageOps.exif_transpose(Image.open(path))
    im = im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") else "RGB")
    if im.width > PHOTO_MAX_W:
        im = im.resize((PHOTO_MAX_W, round(im.height * PHOTO_MAX_W / im.width)), Image.LANCZOS)
    data = b""
    for q in range(82, 50, -4):
        data = _webp(im, q)
        if len(data) <= target_kb * 1024:
            break
    return data, "image/webp", im.size


def compress_logo(path: Path) -> tuple[bytes, str, tuple[int, int]]:
    if path.suffix.lower() == ".svg":
        txt = re.sub(r"<!--.*?-->", "", path.read_text(encoding="utf-8"), flags=re.S)
        txt = re.sub(r">\s+<", "><", re.sub(r"\s{2,}", " ", txt)).strip()
        data = txt.encode("utf-8")
        if len(data) <= LOGO_MAX_KB * 1024:
            return data, "image/svg+xml", (0, 0)
        sys.exit(f"Logo {path.name} is an SVG over {LOGO_MAX_KB} KB — simplify it or supply a PNG.")
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGBA")
    bbox = im.getbbox()  # trim transparent margins so uniform-height boxes look even
    if bbox:
        im = im.crop(bbox)
    if im.height > LOGO_MAX_H:
        im = im.resize((max(1, round(im.width * LOGO_MAX_H / im.height)), LOGO_MAX_H), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "PNG", optimize=True)
    data, mime = b.getvalue(), "image/png"
    if len(data) > LOGO_MAX_KB * 1024:
        data, mime = _webp(im, 100, lossless=True), "image/webp"
        q = 90
        while len(data) > LOGO_MAX_KB * 1024 and q >= 50:
            data = _webp(im, q)
            q -= 10
    return data, mime, im.size


def data_uri(data: bytes, mime: str) -> str:
    return f"data:{mime};base64,{base64.b64encode(data).decode('ascii')}"


# ----------------------------------------------------------------------------- template
class Resolver:
    def __init__(self, assets: dict[str, Path], photo_kb: int, web_img_dir: Path | None = None):
        self.assets = assets
        self.photo_kb = photo_kb
        self.web_img_dir = web_img_dir
        self.cache: dict[str, tuple[str, tuple[int, int], int]] = {}
        self.used: set[str] = set()
        self.third_party_rendered: dict[str, int] = {}
        self.group = "page"
        self.report: list[tuple[str, int, str]] = []

    def is_logo(self, stem: str) -> bool:
        p = self.assets.get(stem)
        return bool(p and p.parent.name == "logos") or stem.startswith(("00_logo",) + THIRD_PARTY_PREFIXES)

    def uri(self, stem: str):
        if stem not in self.assets:
            return None
        if stem not in self.cache:
            p = self.assets[stem]
            if self.is_logo(stem):
                data, mime, size = compress_logo(p)
                kind = "logo"
            else:
                data, mime, size = compress_photo(p, self.photo_kb)
                kind = "photo"
            if self.web_img_dir is not None:
                ext = {"image/webp": ".webp", "image/png": ".png", "image/svg+xml": ".svg"}.get(mime, ".bin")
                digest = hashlib.sha256(stem.encode("utf-8")).hexdigest()[:8]
                fname = f"fig-{digest}{ext}"
                (self.web_img_dir / fname).write_bytes(data)
                src_val = f"img/{fname}"
            else:
                src_val = data_uri(data, mime)
            self.cache[stem] = (src_val, size, len(data))
            self.report.append((stem, len(data), kind))
        self.used.add(stem)
        return self.cache[stem]

    def __call__(self, m: re.Match) -> str:
        kind, args = m.group(1), m.group(2).split("|")
        stem = args[0].strip()
        if kind == "group":
            self.group = stem
            return ""
        if kind == "disclaimer":
            return DISCLAIMER if self.third_party_rendered.get(stem) else ""
        if kind == "has":
            return args[1] if stem in self.assets else ""
        got = self.uri(stem)
        alt = html.escape(args[1] if len(args) > 1 else "", quote=True)
        if kind == "logo":
            if not got:
                return args[2] if len(args) > 2 else ""
            src, (w, h), _ = got
            if stem.startswith(THIRD_PARTY_PREFIXES):
                self.third_party_rendered[self.group] = self.third_party_rendered.get(self.group, 0) + 1
            dims = f' width="{w}" height="{h}"' if w else ""
            return f'<img class="logo-img" src="{src}" alt="{alt}"{dims}>'
        if kind == "photo":
            if not got:
                return ""
            src, (w, h), _ = got
            cap = args[2] if len(args) > 2 else ""
            return (f'<figure class="proof"><img src="{src}" alt="{alt}" width="{w}" height="{h}">'
                    f'<figcaption>{cap}</figcaption></figure>')
        if kind == "hero":
            if not got:
                return f'<div class="hero-fallback" role="img" aria-label="{alt}"></div>'
            src, (w, h), _ = got
            return f'<img class="hero-img" src="{src}" alt="{alt}" width="{w}" height="{h}">'
        return m.group(0)


def render(template: str, assets: dict[str, Path], photo_kb: int, web_img_dir: Path | None = None) -> tuple[str, Resolver]:
    tpl = re.sub(r"<!--(?!\[).*?-->", "", template, flags=re.S)  # strip authoring comments
    r = Resolver(assets, photo_kb, web_img_dir=web_img_dir)
    # Resolve sequentially so {{group:...}} applies to the tokens that follow it.
    out, pos = [], 0
    for m in TOKEN_RE.finditer(tpl):
        out.append(tpl[pos:m.start()])
        out.append(r(m))
        pos = m.end()
    out.append(tpl[pos:])
    page = "".join(out)
    # Disclaimers are emitted by tokens placed at the end of each module, after its logos.
    return page, r


# ----------------------------------------------------------------------------- Drive
def gdrive(*args: str) -> str:
    exe = shutil.which("gdrive")
    if not exe:
        sys.exit("--from-drive / --publish need the gdrive CLI (available in the cloud workspace).")
    res = subprocess.run([exe, *args], capture_output=True, text=True)
    if res.returncode != 0:
        sys.exit(f"gdrive {' '.join(args)} failed:\n{res.stderr or res.stdout}")
    return res.stdout


def drive_ls(folder: str) -> list[dict]:
    out = gdrive("readonly", "ls", folder, "--json")
    start = out.find("[")
    return json.loads(out[start:out.rfind("]") + 1]) if start >= 0 else []


def pull_from_drive(cache: Path) -> Path:
    assets = cache / "assets"
    (assets / "logos").mkdir(parents=True, exist_ok=True)
    for folder, dest in ((DRIVE_ASSETS, assets), (DRIVE_LOGOS, assets / "logos")):
        wanted = set()
        for f in drive_ls(folder):
            name = f.get("name", "")
            if Path(name).suffix.lower() not in IMG_EXT:
                continue
            wanted.add(name)
            target = dest / name
            stamp = target.with_suffix(target.suffix + ".mtime")
            if target.exists() and stamp.exists() and stamp.read_text() == f.get("modifiedTime", ""):
                continue
            print(f"  ↓ {name}")
            gdrive("readonly", "download", f["id"], "--out", str(target))
            stamp.write_text(f.get("modifiedTime", ""))
        for p in dest.iterdir():  # drop files removed from Drive
            if p.is_file() and p.suffix.lower() in IMG_EXT and p.name not in wanted:
                p.unlink()
    gdrive("readonly", "export", DRIVE_CONTENT_BANK, str(cache / "content_bank.md"), "--format", "md")
    return assets


def publish(out: Path) -> str | None:
    existing = [f for f in drive_ls(DRIVE_FOLDER_01) if f.get("name") == out.name]
    if existing:
        fid = existing[0]["id"]
        gdrive("mutate", "update", fid, str(out), "--mime-type", "text/html")
        print(f"Updated Drive file in place: {out.name} ({fid})")
        return fid
    res = gdrive("mutate", "upload", str(out), "--parent", DRIVE_FOLDER_01, "--mime-type", "text/html", "--json")
    fid = None
    try:
        start = res.find("{")
        if start >= 0:
            fid = json.loads(res[start:res.rfind("}") + 1]).get("id")
    except Exception:
        pass
    print(f"Uploaded new Drive file: {out.name}" + (f" ({fid})" if fid else ""))
    return fid


# ----------------------------------------------------------------------------- main
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--assets", type=Path, default=ROOT / "assets")
    ap.add_argument("--out", type=Path, default=ROOT / OUT_NAME)
    ap.add_argument("--web-dir", type=Path, default=None, help="Optional directory to build fast multi-file web site (index.html + img/)")
    ap.add_argument("--template", type=Path, default=HERE / "hub_template.html")
    ap.add_argument("--write-template", action="store_true", help="Also write assembled hub_template.html to disk")
    ap.add_argument("--content-bank", type=Path, default=None, help="Markdown export of the Content Bank for the fidelity check")
    ap.add_argument("--from-drive", action="store_true")
    ap.add_argument("--publish", action="store_true")
    ap.add_argument("--skip-qa", action="store_true")
    a = ap.parse_args()

    cache = HERE / ".drive_cache"
    if a.from_drive:
        print("Pulling assets and Content Bank from Drive …")
        a.assets = pull_from_drive(cache)
        a.content_bank = a.content_bank or cache / "content_bank.md"
    elif a.content_bank is None and (cache / "content_bank.md").exists():
        a.content_bank = cache / "content_bank.md"

    assets = scan_assets(a.assets)
    if a.template == HERE / "hub_template.html" and SRC_DIR.is_dir():
        template = assemble_template(SRC_DIR)
        if a.write_template:
            a.template.write_text(template, encoding="utf-8")
    else:
        template = a.template.read_text(encoding="utf-8")

    page, r = "", None
    for kb in PHOTO_TARGETS_KB:
        page, r = render(template, assets, kb)
        if len(page.encode("utf-8")) <= SIZE_BUDGET:
            break
        print(f"  size {len(page.encode()) / 1048576:.2f} MB over budget — retrying photos at ≤{PHOTO_TARGETS_KB[PHOTO_TARGETS_KB.index(kb) + 1] if kb != PHOTO_TARGETS_KB[-1] else kb} KB")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(page, encoding="utf-8")

    size = len(page.encode("utf-8"))
    print(f"\nEmbedded assets ({len(r.report)}):")
    for stem, n, kind in sorted(r.report):
        print(f"  {kind:5}  {n / 1024:7.1f} KB  {stem}")
    unmapped = sorted(set(assets) - r.used)
    if unmapped:
        print("Unmapped files (not referenced by the hub, not embedded):", ", ".join(unmapped))
    if PARTNER_GATED in r.used:
        print("NOTE: Partner logo detected — confirm written partner sign-off before sharing.")
    print(f"\nWrote {a.out}  ({size / 1048576:.2f} MB)")

    web_index = None
    if a.web_dir is not None:
        a.web_dir.mkdir(parents=True, exist_ok=True)
        web_img_dir = a.web_dir / "img"
        web_img_dir.mkdir(parents=True, exist_ok=True)
        for stale in web_img_dir.glob("fig-*"):
            if stale.is_file():
                stale.unlink()
        web_page, _ = render(template, assets, PHOTO_TARGETS_KB[0], web_img_dir=web_img_dir)
        web_index = a.web_dir / "index.html"
        web_index.write_text(web_page, encoding="utf-8")
        (a.web_dir / ".nojekyll").write_text("", encoding="utf-8")
        print(f"Wrote {web_index}  ({len(web_page.encode('utf-8')) / 1024:.1f} KB + external img/)")

    if not a.skip_qa:
        sys.path.insert(0, str(HERE))
        import qa_hub  # noqa: E402
        ok = qa_hub.run(a.out, a.content_bank)
        if web_index is not None:
            print("\nRunning QA on multi-file web build:")
            ok = qa_hub.run(web_index, a.content_bank, allow_local_img=True) and ok
        if not ok:
            print("QA FAILED — not publishing.")
            return 1
    if a.publish:
        publish(a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
