"""
labels/utag.py

Utag — alada module. Template folder:  templates/Benefite/Utag/
    Pad.pdf                 (118 x 50 mm panel-er Pad, 8 slot: 4 x 2, header fixed)
    <size>.pdf              (prottek size-er panel: 56.pdf, 104.pdf, 134.pdf, 134_140.pdf ...)
    <DEPT>/<size>.pdf       (optional — same cm_size-e dept-bhede alada artwork hole, e.g. KIDS/134.pdf)

Logic (Size Tag-er moto):
    * Size gulo data-r cm_size theke (ascending, unique).  '74 cm' -> 74 ; '134/140 cm' -> 134-140
    * Prottek size = 1 ta panel = Pad-er 1 ta slot  (upor-er row bam theke dan, tarpor niche-r row)
    * Panel-er file name = size key:  74 -> 74.pdf ,  134-140 -> 134_140.pdf (ba 134-140.pdf)
    * Panel-er DUI pashe size range (niche : shoja | upor : 180 deg ulta; Poppins Medium 7.1 pt, K100, center):
        Single (74, 80 ... 98 / 134 ... 170) : shob panel-e prothom-shesh size  -> "134-170"
        Double (134/140, 146/152 ... 170)    : nijer panel bade baki panel-er size, pashapashi
                                               (134-140 panel-e: "146-152  158-164  170")  — Size Tag-er logic
    * Ek Style+Colour = ek Pad page.  8 tar beshi size hole porer Pad page.
    * Header (Order ID, Item, Style code, Colour, Designer ...) -> config/pad_header_mapping.json
"""
import os
import sys
import json

import fitz  # PyMuPDF

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from engine.label_engine import fill_single_label, FONTS, K100
from labels import size_tag as _st

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
UTAG_DIR = os.path.join(BASE_DIR, "templates", "Benefite", "Utag")
PAD_FILE = "Pad.pdf"
CONFIG_PATH = os.path.join(BASE_DIR, "config", "pad_header_mapping.json")
FONTS.setdefault("poppins_medium", os.path.join(BASE_DIR, "fonts", "Poppins-Medium.ttf"))

# Header: Pad-e ITEM = Style column, STYLE CODE = Supplier_product_code (shared mapping-er moto).
# Test-e ulta dekhle shudhu eta True kore dao.
SWAP_ITEM_STYLE = False

# ---- Pad-er 8 ta slot (Pad_for_mapping.pdf theke) : panel 50 x 118 mm ----
PANEL_W, PANEL_H = 141.73, 334.49
SLOTS = [  # (x0, y0) — upor row bam->dan, tarpor niche row bam->dan
    (130.39, 226.47), (277.79, 226.47), (425.20, 226.47), (572.60, 226.47),
    (130.06, 583.66), (277.46, 583.66), (424.87, 583.66), (572.27, 583.66),
]

# Size range text (for_Size_range_position_mapping.pdf theke, panel-relative)
RANGE = {
    "font": "poppins_medium",
    "font_size": 7.1,
    "top_baseline": 5.2,       # slot.y0 + eta   (180 deg)
    "bottom_baseline": 6.29,   # slot.y1 - eta   (shoja)
    "gap": 10.0,               # Double-e label-er majhe fak (pt) — beshi hole auto kombe
    "max_width": 120.0,        # panel-er bhetore max choura (pt)
}


class UtagError(_st.SizeTagError):
    """User-ke dekhanor error. SizeTagError-er child — app.py-r existing except-i dhore felbe."""


# --------------------------------------------------------------------------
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
    """Header-e 'SIZE : ...' lagbe na."""
    r = dict(row)
    r.pop("Sizes", None)
    r.pop("Size", None)
    return r


def _search_dirs(rows: list) -> list:
    """Dept folder (jodi templates/Benefite/Utag/<Dept>/ thake) age, tarpor Utag root."""
    dirs = []
    try:
        dept = _st.detect_department(rows)           # Baby / KIDS / OLDER / MEN_&_WOMEN
    except Exception:
        dept = None
    if dept:
        for d in os.listdir(UTAG_DIR) if os.path.isdir(UTAG_DIR) else []:
            p = os.path.join(UTAG_DIR, d)
            if os.path.isdir(p) and d.casefold() == dept.casefold():
                dirs.append(p)
    dirs.append(UTAG_DIR)
    return dirs


def _find_size_file(dirs: list, key: str):
    """'134-140' -> 134_140.pdf ba 134-140.pdf (case-insensitive). Na pele None."""
    names = [key, key.replace("-", "_"), key.replace("-", " ")]
    for d in dirs:
        try:
            files = {f.casefold(): f for f in os.listdir(d)}
        except OSError:
            continue
        for n in names:
            if f"{n}.pdf".casefold() in files:
                return os.path.join(d, files[f"{n}.pdf".casefold()])
    return None


def _range_text(keys: list) -> str:
    """['56','62','74'] -> '56-74' ; ['134-140','146-152','170'] -> '134-170'"""
    lo = keys[0].split("-")[0]
    hi = keys[-1].split("-")[-1]
    return lo if lo == hi else f"{lo}-{hi}"


def _row_positions(widths: list, cx: float, gap: float) -> list:
    """Label-gulo pashapashi, pura group center-e -> left x list."""
    x = cx - (sum(widths) + gap * (len(widths) - 1)) / 2
    out = []
    for w in widths:
        out.append(x)
        x += w + gap
    return out


def _draw_range(page, slot: fitz.Rect, labels: list):
    """labels : ['134-170']  ba (Double) ['146-152', '158-164', '170'].
    Niche shoja, upor 180 deg ulta (ulta-te-o pora-r order thik thake)."""
    fn, ff = _st._font(RANGE["font"])
    size = RANGE["font_size"]
    gap = RANGE.get("gap", 10.0)
    max_w = RANGE.get("max_width", 120.0)
    widths = [_st._text_w(t, size, fn, ff) for t in labels]
    total = sum(widths) + gap * (len(labels) - 1)
    if total > max_w and len(labels) > 1:                      # beshi lomba -> gap kombe, tarpor font
        gap = max(4.0, (max_w - sum(widths)) / (len(labels) - 1))
        total = sum(widths) + gap * (len(labels) - 1)
        if total > max_w:
            size *= max_w / total
            widths = [_st._text_w(t, size, fn, ff) for t in labels]
            gap = 4.0
    cx = (slot.x0 + slot.x1) / 2
    ybot = slot.y1 - RANGE["bottom_baseline"]
    ytop = slot.y0 + RANGE["top_baseline"]
    for t, w, x in zip(labels, widths, _row_positions(widths, cx, gap)):
        page.insert_text((x, ybot), t, fontsize=size, color=K100, fontname=fn, fontfile=ff)
        # upor : poto 180 deg ghurle bam-dan ulte jay -> mirror kore, origin = dan prante
        page.insert_text((2 * cx - x, ytop), t, fontsize=size, color=K100,
                         fontname=fn, fontfile=ff, rotate=180)


# --------------------------------------------------------------------------
def _build_group(group: list, field_config: list) -> bytes:
    keys = _st._sizes_of(group)                      # cm_size blank hole error
    pad_path = os.path.join(UTAG_DIR, PAD_FILE)
    if not os.path.isfile(pad_path):
        raise UtagError(f"Pad template missing: templates/Benefite/Utag/{PAD_FILE}. Please contact Mr. Ovi.")

    dirs = _search_dirs(group)
    files = {k: _find_size_file(dirs, k) for k in keys}
    missing = [k.replace("-", "_") + ".pdf" for k, v in files.items() if not v]
    if missing:
        raise UtagError(f"Size template missing: {', '.join(missing)}. Please contact Mr. Ovi.")

    header = _header_row(group[0])

    merged = fitz.open()
    per_pad = len(SLOTS)
    for start in range(0, len(keys), per_pad):
        pad = fitz.open("pdf", fill_single_label(pad_path, header, field_config))
        page = pad[0]
        for (x0, y0), key in zip(SLOTS, keys[start:start + per_pad]):
            slot = fitz.Rect(x0, y0, x0 + PANEL_W, y0 + PANEL_H)
            src = fitz.open(files[key])
            page.show_pdf_page(slot, src, 0)
            src.close()
            _draw_range(page, slot, _st._under_labels(keys, key))
        merged.insert_pdf(pad)
        pad.close()
    out = merged.tobytes()
    merged.close()
    return out


def generate_batch(rows: list) -> bytes:
    """rows = data table-er shob row (per_row=True). Ek Style+Colour = ek Pad (8-er beshi size hole porer page)."""
    if not rows:
        raise UtagError("No data rows found.")
    field_config = _field_config()
    merged = fitz.open()
    for group in _st._group_rows(rows).values():
        sheet = fitz.open("pdf", _build_group(group, field_config))
        merged.insert_pdf(sheet)
        sheet.close()
    out = merged.tobytes()
    merged.close()
    return out
