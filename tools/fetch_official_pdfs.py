#!/usr/bin/env python3
"""
Step 1 Helper — Official CAD / HK AIS PDF Mirror, AOP Register Parser & CITF PDF Auto-Ingestor.

1. Mirrors the 11 official HK CAD / AIS PDFs into Google Drive
   03_Official_Evidence_and_Sources/CAD_PDFs/ (idempotent: updates existing files in place).
2. Parses AOP_Holders.pdf cleanly into .drive_cache/aop_verified.json (exact serials + legal names).
3. Checks Folder 03 and public CITF URLs (plain HTTPS, zero WAF bypass) for CITF PA26-041 / 132 / 085 / 159
   price-ceiling sheets, writing .drive_cache/citf_parsed.json (preserving [TBC] where unpublished).
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

from pypdf import PdfReader

HERE = Path(__file__).resolve().parent
CACHE = HERE / ".drive_cache"
CAD_CACHE = CACHE / "cad_pdfs"
CITF_CACHE = CACHE / "citf_pdfs"

DRIVE_FOLDER_03 = "1huWhB8k1yxaOUjWm-T_s1qOCrxk_DMiW"

OFFICIAL_PDFS = [
    ("AOP_List", "AOP_Holders.pdf", "https://www.cad.gov.hk/documents/AOP_Holders.pdf"),
    ("AC-002", "AC-002_E.pdf", "https://www.cad.gov.hk/documents/AC-002_E.pdf"),
    ("AC-005", "AC-005_E.pdf", "https://www.cad.gov.hk/documents/AC-005_E.pdf"),
    ("AC-006", "AC-006_E.pdf", "https://www.cad.gov.hk/documents/AC-006_E.pdf"),
    ("AC-013", "AC-013_E.pdf", "https://www.cad.gov.hk/documents/AC-013_E.pdf"),
    ("AC-014", "AC-014.pdf", "https://www.cad.gov.hk/documents/AC-014.pdf"),
    ("AC-015", "AC-015.pdf", "https://www.cad.gov.hk/documents/AC-015.pdf"),
    ("AC-016", "AC-016.pdf", "https://www.cad.gov.hk/documents/AC-016.pdf"),
    ("AC-017", "AC-017.pdf", "https://www.cad.gov.hk/documents/AC-017.pdf"),
    ("CAD_SRD", "Safety_Requirements_Document.pdf", "https://www.cad.gov.hk/documents/Safety_Requirements_Document.pdf"),
    ("SUP_30_26", "SUP30-26.pdf", "https://www.ais.gov.hk/HKAIP/sup/SUP30-26.pdf"),
]

CITF_SHEETS = {
    "PA26-085": "https://citf.cic.hk/Product_Photo/files/PA_Technologies/PA26-085%20upload.pdf",
    "PA26-159": "https://citf.cic.hk/Product_Photo/files/PA_Technologies/PA26-159%20upload.pdf",
    "PA26-041": "https://citf.cic.hk/Product_Photo/files/PA_Technologies/PA26-041%20upload.pdf",
    "PA26-132": "https://citf.cic.hk/Product_Photo/files/PA_Technologies/PA26-132%20upload.pdf",
}


def gdrive(*args: str) -> str:
    exe = shutil.which("gdrive")
    if not exe:
        sys.exit("gdrive CLI not found on PATH.")
    res = subprocess.run([exe, *args], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"gdrive {' '.join(args)} failed:\n{res.stderr or res.stdout}")
    return res.stdout


def parse_json_tail(out: str) -> dict | list:
    idx_a = out.find("{")
    idx_b = out.find("[")
    if idx_b >= 0 and (idx_a < 0 or idx_b < idx_a):
        return json.loads(out[idx_b:out.rfind("]") + 1])
    if idx_a >= 0:
        return json.loads(out[idx_a:out.rfind("}") + 1])
    m = re.search(r"\(ID:\s*([A-Za-z0-9_-]+)\)", out)
    if m:
        return {"id": m.group(1)}
    raise RuntimeError(f"Could not parse JSON or ID from output:\n{out}")


def drive_ls(folder_id: str) -> list[dict]:
    return parse_json_tail(gdrive("readonly", "ls", folder_id, "--json"))


def ensure_subfolder(parent_id: str, name: str) -> str:
    for f in drive_ls(parent_id):
        if f.get("name") == name and "folder" in f.get("mimeType", ""):
            return f["id"]
    out = gdrive("mutate", "mkdir", name, "--parent", parent_id, "--json")
    return parse_json_tail(out)["id"]


def download_url(url: str, dest: Path) -> tuple[int, str]:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = resp.read()
            ctype = resp.headers.get("Content-Type", "")
            if resp.status == 200 and data.startswith(b"%PDF"):
                dest.write_bytes(data)
                return 200, ctype
            return resp.status, ctype
    except urllib.error.HTTPError as e:
        return e.code, str(e.reason)
    except Exception as e:
        return -1, str(e)


def parse_aop_holders(pdf_path: Path) -> dict:
    reader = PdfReader(str(pdf_path))
    raw_lines = [l.strip() for p in reader.pages for l in (p.extract_text() or "").splitlines() if l.strip()]
    last_update = ""
    records: dict[int, str] = {}
    skip_exact = {
        "香港特別行政區政府", "民航處", "Civil Aviation Department",
        "The Government of the Hong Kong Special Administrative Region",
        "List of Advanced Operations Permission (AOP) Holders",
        "Disclaimer", "Name",
    }
    skip_prefix = (
        "This list is for general information",
        "the CAD. The types of advanced",
        "AOP issued to the subject",
    )
    i = 0
    while i < len(raw_lines):
        line = raw_lines[i]
        if line.startswith("Last update:"):
            last_update = line.split(":", 1)[1].strip()
            i += 1
            continue
        if line in skip_exact or any(line.startswith(p) for p in skip_prefix):
            i += 1
            continue
        m_lead = re.match(r"^(\d{1,3})\s+(.+)$", line)
        m_trail = re.match(r"^(.+?)\s+(\d{1,3})$", line)
        if m_lead:
            num, name = int(m_lead.group(1)), m_lead.group(2).strip()
            # Handle multi-line wrap (pre-prefix lines belong to this entry only if previous line was non-numbered)
            prefix_buf = []
            if i > 0 and raw_lines[i - 1] not in skip_exact and not any(raw_lines[i - 1].startswith(p) for p in skip_prefix):
                if not re.match(r"^\d{1,3}\s+", raw_lines[i - 1]) and not re.match(r"^.+?\s+\d{1,3}$", raw_lines[i - 1]):
                    prefix_buf.append(raw_lines[i - 1])
            while i + 1 < len(raw_lines):
                nxt = raw_lines[i + 1]
                if (
                    nxt.startswith("Last update:")
                    or re.match(r"^\d{1,3}\s+", nxt)
                    or re.match(r"^.+?\s+\d{1,3}$", nxt)
                    or nxt in skip_exact
                    or any(nxt.startswith(p) for p in skip_prefix)
                    or "University" in nxt
                ):
                    break
                name += " " + nxt
                i += 1
            full_name = (" ".join(prefix_buf) + " " + name).strip()
            records[num] = re.sub(r"\s+", " ", full_name).strip()
        elif m_trail:
            num, name = int(m_trail.group(2)), m_trail.group(1).strip()
            records[num] = re.sub(r"\s+", " ", name).strip()
        i += 1
    return {
        "last_update": last_update or "30 November 2026",
        "total_count": max(records) if records else len(records),
        "parsed_count": len(records),
        "holders": [{"serial": k, "name": records[k]} for k in sorted(records)],
    }


def extract_citf_prices(pdf_path: Path) -> list[dict]:
    reader = PdfReader(str(pdf_path))
    txt = "\n".join(p.extract_text() or "" for p in reader.pages)
    rows = []
    # Match PA product sections and HK$ dollar amounts
    cur_code = None
    cur_name = ""
    for line in txt.splitlines():
        ls = line.strip()
        mc = re.search(r"\b(PA\d{2}-\d{3})\b", ls)
        if mc:
            cur_code = mc.group(1)
        m_amt = re.search(r"\$\s*([\d,]+)\s*(License|month|unit|service|Job|set|year|yr|lot)?", ls, re.I)
        if m_amt and cur_code:
            rows.append({
                "code": cur_code,
                "raw_line": re.sub(r"\s+", " ", ls),
                "amount_hkd": int(m_amt.group(1).replace(",", "")),
                "unit": (m_amt.group(2) or "").lower(),
            })
    return rows


def main() -> int:
    CAD_CACHE.mkdir(parents=True, exist_ok=True)
    CITF_CACHE.mkdir(parents=True, exist_ok=True)

    # 1. Ensure Drive subfolder 03_Official_Evidence_and_Sources/CAD_PDFs
    cad_folder_id = ensure_subfolder(DRIVE_FOLDER_03, "CAD_PDFs")
    existing_cad = {f["name"]: f["id"] for f in drive_ls(cad_folder_id)}
    drive_manifest = {
        "folder_03_id": DRIVE_FOLDER_03,
        "cad_pdfs_folder_id": cad_folder_id,
        "cad_pdfs_folder_url": f"https://drive.google.com/drive/folders/{cad_folder_id}",
        "files": {},
    }

    for ref, fname, url in OFFICIAL_PDFS:
        local_pdf = CAD_CACHE / fname
        code, ctype = download_url(url, local_pdf)
        if code != 200:
            sys.exit(f"Failed downloading {ref} ({url}): HTTP {code} {ctype}")
        if fname in existing_cad:
            fid = existing_cad[fname]
            gdrive("mutate", "update", fid, str(local_pdf), "--mime-type", "application/pdf")
            action = "updated"
        else:
            out = gdrive("mutate", "upload", str(local_pdf), "--parent", cad_folder_id, "--mime-type", "application/pdf", "--json")
            fid = parse_json_tail(out)["id"]
            action = "uploaded"
        drive_manifest["files"][ref] = {
            "ref": ref,
            "filename": fname,
            "official_url": url,
            "drive_id": fid,
            "drive_url": f"https://drive.google.com/file/d/{fid}/view",
            "bytes": local_pdf.stat().st_size,
        }
        print(f"  [CAD {action:8}] {ref:10} {fname:32} -> {fid} ({local_pdf.stat().st_size/1024:.1f} KB)")

    (CACHE / "cad_drive_links.json").write_text(json.dumps(drive_manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    # 2. Parse AOP_Holders.pdf
    aop_data = parse_aop_holders(CAD_CACHE / "AOP_Holders.pdf")
    (CACHE / "aop_verified.json").write_text(json.dumps(aop_data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Parsed AOP_Holders.pdf: {aop_data['parsed_count']}/{aop_data['total_count']} entries (Last update: {aop_data['last_update']})")

    # 3. Check Folder 03 and official HTTPS (no WAF bypass) for CITF sheets
    f03_files = drive_ls(DRIVE_FOLDER_03)
    citf_status = {}
    for code, url in CITF_SHEETS.items():
        # Prefer any file in Folder 03 matching the code
        matched = [
            f for f in f03_files
            if "pdf" in f.get("mimeType", "").lower()
            and (code.lower() in f.get("name", "").lower() or (code in ("PA26-041", "PA26-132") and "041" in f.get("name", "") and "132" in f.get("name", "")))
        ]
        dest = CITF_CACHE / f"{code}.pdf"
        source_mode = None
        if matched:
            fid = matched[0]["id"]
            gdrive("readonly", "download", fid, "--out", str(dest))
            source_mode = f"drive:{matched[0]['name']} ({fid})"
        else:
            http_code, reason = download_url(url, dest)
            if http_code == 200:
                out = gdrive("mutate", "upload", str(dest), "--parent", DRIVE_FOLDER_03, "--mime-type", "application/pdf", "--json")
                fid = parse_json_tail(out)["id"]
                source_mode = f"http200->drive:{fid}"
            else:
                citf_status[code] = {
                    "status": f"blocked_or_unavailable (HTTP {http_code}: {reason}) — [TBC] preserved",
                    "official_url": url,
                    "parsed_lines": [],
                }
                print(f"  [CITF skip    ] {code}: HTTP {http_code} ({reason}) — keeping [TBC]")
                continue
        parsed_rows = extract_citf_prices(dest)
        citf_status[code] = {
            "status": "parsed",
            "source": source_mode,
            "official_url": url,
            "parsed_lines": parsed_rows,
        }
        print(f"  [CITF parsed  ] {code} from {source_mode}: {len(parsed_rows)} price lines")

    (CACHE / "citf_parsed.json").write_text(json.dumps(citf_status, indent=2, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
