"""
labels/kvi_size.py

KVI Size Sticker — alada module. Template folder:  templates/Benefite/KVI Size Sticker/
    KIDS_Pad.pdf / OLDER_Pad.pdf / MEN_WOMEN_Pad.pdf     (dept-wise Pad, slot outline lagbe na)
    <size>.pdf   ba   <DEPT>/<size>.pdf                  (prottek size-er sticker: 104.pdf, 134_140.pdf, XS.pdf ...)
Pad file-er nam + slot position: config/kvi_size_mapping.json (Pad_for_mapping.pdf theke).

Logic (Size Tag / Utag-er moto):
    * Dept = data-r Dept column (KIDS, TEENS->OLDER, MEN/WOMEN -> MEN_WOMEN)
    * Size = cm_size theke, ascending, unique ('104 cm' -> 104 ; '134/140 cm' -> 134-140 ; MEN/WOMEN -> XS, S, M ...)
    * Prottek size = 1 ta sticker = Pad-er 1 ta slot (bam theke dan)
    * Sticker file: <size>.pdf (134-140 -> 134_140.pdf). Dept folder thakle age sekhane (KIDS/134.pdf ≠ OLDER/134.pdf).
      MEN_WOMEN-e MEN_XS.pdf / WOMEN_XS.pdf thakle ogulo, na hole XS.pdf.
    * Sticker-er height slot-er sathe na mille error (vul dept-er file lagle dhora porbe).
    * Size range lekha nei. Ek Style+Colour = ek Pad; slot-er beshi size hole porer Pad page.
    * Header -> config/pad_header_mapping.json
"""
import os
import re
import sys
import json

import fitz  # PyMuPDF

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from engine.label_engine import fill_single_label
from labels import size_tag as _st

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
KVI_DIR = os.path.join(BASE_DIR, "templates", "Benefite", "KVI Size Sticker")
CONFIG_PATH = os.path.join(BASE_DIR, "config", "pad_header_mapping.json")
MAPPING_PATH = os.path.join(BASE_DIR, "config", "kvi_size_mapping.json")

# Header: ITEM = Style column, STYLE CODE = Supplier_product_code (Utag-r moto). Ulta dekhle True.
SWAP_ITEM_STYLE = False
SIZE_TOL = 2.0   # sticker height vs slot height (pt)


class KviSizeError(_st.SizeTagError):
    """User-ke dekhanor error. SizeTagError-er child — app.py-r existing except-i dhore felbe."""


# --------------------------------------------------------------------------
def _norm(s: str) -> str:
    """'MEN_&_WOMEN' / 'MEN___WOMEN' / 'men women' -> 'MENWOMEN'"""
    return re.sub(r"[^0-9A-Za-z]+", "", str(s or "")).upper()


def _load_mapping() -> dict:
    with open(MAPPING_PATH, "r", encoding="utf-8") as f:
        return json.load(f)["departments"]


def _field_config() -> list:
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    if not SWAP_ITEM_STYLE:
        return cfg

    def _col(e):
        if isinstance(e, dict):
            for v in e.values():
                if v in ("Style", "Supplier_product_code"):
                    return v
        return None
    a = next((e for e in cfg if _col(e) == "Style"), None)
    b = next((e for e in cfg if _col(e) == "Supplier_product_code"), None)
    if a and b:
        for k in ("x", "y"):
            if k in a and k in b:
                a[k], b[k] = b[k], a[k]
    return cfg


def _header_row(row: dict) -> dict:
    r = dict(row)
    r.pop("Sizes", None)
    r.pop("Size", None)
    return r


def detect_department(rows: list, depts: dict):
    """Dept column -> mapping-er dept nam (KIDS / OLDER / MEN_WOMEN). Na bujhle None."""
    want = set(_st._tokens(rows[0].get("Dept", ""))) if rows else set()
    if not want:
        return None
    for name, cfg in depts.items():
        tokens = set()
        for a in cfg.get("aliases", []) + [name]:
            tokens |= set(_st._tokens(a))
        if want & tokens:
            return name
    return None


def _find_pad(dept: str, cfg: dict) -> str:
    """Config-er nam; na pele folder-e '<dept> ... Pad' nam-er PDF (for_mapping bade)."""
    try:
        files = os.listdir(KVI_DIR)
    except OSError:
        files = []
    low = {f.casefold(): f for f in files}
    want = cfg.get("pad", "")
    if want.casefold() in low:
        return os.path.join(KVI_DIR, low[want.casefold()])
    for f in sorted(files):
        n = _norm(f)
        if f.lower().endswith(".pdf") and "PAD" in n and "MAPPING" not in n and _norm(dept) in n:
            return os.path.join(KVI_DIR, f)
    raise KviSizeError(f"Pad template missing: templates/Benefite/KVI Size Sticker/{want}. Please contact Mr. Ovi.")


def _dept_dirs(dept: str, cfg: dict) -> list:
    """templates/Benefite/KVI Size Sticker/<dept folder> (jodi thake) age, tarpor root."""
    names = {_norm(dept)} | {_norm(a) for a in cfg.get("aliases", [])}
    dirs = []
    if os.path.isdir(KVI_DIR):
        for d in sorted(os.listdir(KVI_DIR)):
            p = os.path.join(KVI_DIR, d)
            if os.path.isdir(p) and _norm(d) in names:
                dirs.append(p)
    dirs.append(KVI_DIR)
    return dirs


def _men_or_women(rows: list):
    dept_col = str(rows[0].get("Dept", "")).strip().upper() if rows else ""
    if dept_col in ("MEN", "WOMEN"):
        return dept_col
    for r in rows:
        name = str(r.get("Item_name_English", "")).upper()
        if re.search(r"\bWOMEN", name):
            return "WOMEN"
        if re.search(r"\bMEN", name):
            return "MEN"
    return None


def _find_sticker(dirs: list, key: str, prefix=None):
    names = ([f"{prefix}_{key}", f"{prefix}_{key.replace('-', '_')}"] if prefix else []) + \
            [key, key.replace("-", "_"), key.replace("-", " ")]
    for d in dirs:
        try:
            files = {f.casefold(): f for f in os.listdir(d)}
        except OSError:
            continue
        for n in names:
            if f"{n}.pdf".casefold() in files:
                return os.path.join(d, files[f"{n}.pdf".casefold()])
    return None


def _outline_offset(page, w: float, h: float) -> tuple:
    """Sticker-er nijer outline (die-line) page-er kon theke koto bhetore (~0.1-0.3 pt)."""
    for d in page.get_drawings():
        r = d["rect"]
        if abs(r.width - w) < 1.5 and abs(r.height - h) < 1.5:
            return r.x0, r.y0
    return 0.0, 0.0


# --------------------------------------------------------------------------
def _build_group(group: list, depts: dict, field_config: list) -> bytes:
    dept = detect_department(group, depts)
    if not dept:
        raise KviSizeError(f"Department could not be detected (Dept = '{group[0].get('Dept', '')}'). "
                           f"KVI Size Sticker supports: {', '.join(depts)}.")
    cfg = depts[dept]
    slots = cfg["slots"]
    sw, sh = cfg["slot_w"], cfg["slot_h"]

    keys = _st._sizes_of(group)                          # cm_size blank hole error
    pad_path = _find_pad(dept, cfg)
    dirs = _dept_dirs(dept, cfg)
    prefix = _men_or_women(group) if dept == "MEN_WOMEN" else None

    files = {k: _find_sticker(dirs, k, prefix) for k in keys}
    missing = [k.replace("-", "_") + ".pdf" for k, v in files.items() if not v]
    if missing:
        raise KviSizeError(f"Sticker template missing ({dept}): {', '.join(missing)}. Please contact Mr. Ovi.")

    srcs = {}
    for k, p in files.items():                           # slot-er sathe height mile ki na
        doc = fitz.open(p)
        h = doc[0].rect.height
        if abs(h - sh) > SIZE_TOL:
            doc.close()
            for d in srcs.values():
                d.close()
            raise KviSizeError(f"{os.path.relpath(p, BASE_DIR)} is {h / 2.8346:.0f} mm tall "
                               f"but the {dept} slot is {sh / 2.8346:.0f} mm. Wrong file for this department?")
        srcs[k] = doc

    header = _header_row(group[0])
    merged = fitz.open()
    per_pad = len(slots)
    for start in range(0, len(keys), per_pad):
        pad = fitz.open("pdf", fill_single_label(pad_path, header, field_config))
        page = pad[0]
        for (x0, y0), key in zip(slots, keys[start:start + per_pad]):
            sp = srcs[key][0]
            ox, oy = _outline_offset(sp, sw, sh)
            page.show_pdf_page(fitz.Rect(x0 - ox, y0 - oy, x0 - ox + sp.rect.width, y0 - oy + sp.rect.height),
                               srcs[key], 0)
        merged.insert_pdf(pad)
        pad.close()
    for d in srcs.values():
        d.close()
    out = merged.tobytes()
    merged.close()
    return out


def generate_batch(rows: list) -> bytes:
    """rows = data table-er shob row (per_row=True). Ek Style+Colour = ek Pad (slot-er beshi size hole porer page)."""
    if not rows:
        raise KviSizeError("No data rows found.")
    depts = _load_mapping()
    field_config = _field_config()
    merged = fitz.open()
    for group in _st._group_rows(rows).values():
        sheet = fitz.open("pdf", _build_group(group, depts, field_config))
        merged.insert_pdf(sheet)
        sheet.close()
    out = merged.tobytes()
    merged.close()
    return out
