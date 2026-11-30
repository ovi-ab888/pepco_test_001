"""
labels/size_tag.py

Size Tag (AW27 / new design) — ekta Pad sheet ekhon ei tukro gulo jure toiri hoy:

    Pad (header + sheet)      -> Pad.pdf  /  Pad_oeko_tex.pdf (86mm)
    Front panel (per size)    -> <Dept>_Front_*.pdf   + item name + size range
    Size box (per size)       -> <cm_size>.pdf        (74.pdf, 80.pdf ...)
    OEKO-TEX logo (optional)  -> templates/Sizetag/oeko_tex/<Customer>.pdf
    Back panel (last slot)    -> <Dept>_Back_*.pdf    + product_name + washing_code

Folder:
    templates/Sizetag/Pad.pdf, Pad_oeko_tex.pdf   (shared; department folder-e rakhleo cholbe)
    templates/Sizetag/Back Side/Regular_Back_Side.pdf, Oeko_tex_Back_Side.pdf   (shared)
    templates/Sizetag/<Department>/        (e.g. Baby, KIDS)
        Baby_Front_Regular.pdf, Baby_Front_2pack_Regular.pdf
        Baby_Front_OEKO-TEX.pdf, Baby_Front_2pack_OEKO-TEX.pdf
        74.pdf 80.pdf 86.pdf 92.pdf 98.pdf
    templates/Sizetag/oeko_tex/<Customer>.pdf

Size gulo data-r cm_size theke ashe (ascending). N ta size hole 1..N number
slot-e Front, (N+1) number slot-e Back. Size range ("74-98") = prothom-shesh size.

Coordinates / file names: config/size_tag_layout.json
Header fields:             config/size_tag_mapping.json
"""

import os
import re
import sys
import json
import warnings
from collections import OrderedDict

import fitz  # PyMuPDF

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from engine.label_engine import fill_single_label, FONTS, BUILTIN_FONTS, K100
from labels.size_tag_back import fill_back  # product_name + washing_code

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SIZETAG_ROOT = os.path.join(BASE_DIR, "templates", "Sizetag")
CONFIG_PATH = os.path.join(BASE_DIR, "config", "size_tag_mapping.json")        # Pad header fields
LAYOUT_PATH = os.path.join(BASE_DIR, "config", "size_tag_layout.json")         # slots + front mapping
FONTS_DIR = os.path.join(BASE_DIR, "fonts")

# engine-er FONTS-e poppins_medium nai — ekhane jure nilam (fonts/Poppins-Medium.ttf)
FONTS.setdefault("poppins_medium", os.path.join(FONTS_DIR, "Poppins-Medium.ttf"))

PACKS = ["Single Pack", "2 Pack"]


class SizeTagError(Exception):
    """User-ke dekhanor moto bujhano error (missing template / size etc.)."""


# --------------------------------------------------------------------------
# config + discovery (UI ei function gulo diye option sajabe)
# --------------------------------------------------------------------------
def load_field_config() -> list:
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def load_layout() -> dict:
    with open(LAYOUT_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def _subfolders(path: str) -> list:
    if not os.path.isdir(path):
        return []
    return sorted(d for d in os.listdir(path) if os.path.isdir(os.path.join(path, d)))


def list_types() -> list:
    """['Regular', 'With OEKO-TEX']"""
    return list(load_layout()["types"].keys())


def list_departments() -> list:
    """templates/Sizetag/ er department folder (oeko_tex, Back Side bade). e.g. ['Baby', 'KIDS']"""
    layout = load_layout()
    skip = {d.lower() for d in layout.get("reserved_dirs", [layout["customer_dir"]])}
    return [d for d in _subfolders(SIZETAG_ROOT) if d.lower() not in skip]


def list_packs() -> list:
    return list(PACKS)


def list_customers() -> list:
    """templates/Sizetag/oeko_tex/*.pdf -> ['Knit Concern Ltd.']"""
    path = os.path.join(SIZETAG_ROOT, load_layout()["customer_dir"])
    if not os.path.isdir(path):
        return []
    return sorted(os.path.splitext(f)[0] for f in os.listdir(path) if f.lower().endswith(".pdf"))


def _find_customer_file(customer: str) -> str:
    """'Knit Concern Ltd.' / 'knit concern ltd' -> templates/Sizetag/oeko_tex/Knit Concern Ltd.pdf"""
    norm = lambda x: re.sub(r"[\s.]+$", "", str(x or "").strip()).casefold()
    folder = os.path.join(SIZETAG_ROOT, load_layout()["customer_dir"])
    for name in list_customers():
        if norm(name) == norm(customer):
            return os.path.join(folder, name + ".pdf")
    raise SizeTagError(f"OEKO-TEX customer file paoa jay ni: '{customer}'. "
                       f"Ache: {', '.join(list_customers()) or '(kichu nai)'}")


def needs_customer(type_name: str) -> bool:
    return bool(load_layout()["types"][type_name].get("needs_customer"))


# --------------------------------------------------------------------------
# fonts + text helpers
# --------------------------------------------------------------------------
def _font(key: str):
    """(fontname, fontfile) — file na thakle PyMuPDF built-in fallback."""
    path = FONTS.get(key)
    if path and os.path.exists(path):
        return key, path
    return BUILTIN_FONTS.get(key, "helv"), None


def _text_w(text: str, size: float, fontname: str, fontfile) -> float:
    if fontfile:
        return fitz.Font(fontfile=fontfile).text_length(text, fontsize=size)
    return fitz.get_text_length(text, fontname=fontname, fontsize=size)


def _put(page, x, y, text, size, fontname, fontfile, sx=1.0):
    morph = (fitz.Point(x, y), fitz.Matrix(sx, 1)) if sx < 1.0 else None
    page.insert_text((x, y), text, fontsize=size, color=K100,
                     fontname=fontname, fontfile=fontfile, morph=morph)


def _put_centered(page, cx, y, text, size, font_key):
    fn, ff = _font(font_key)
    w = _text_w(text, size, fn, ff)
    _put(page, cx - w / 2, y, text, size, fn, ff)


def _split_two(words, size, fn, ff):
    """Duita line-e bhag: jekhane dui line-er boro-ta shobcheye choto hoy."""
    best, best_w = None, None
    for i in range(1, len(words)):
        l1, l2 = " ".join(words[:i]), " ".join(words[i:])
        w = max(_text_w(l1, size, fn, ff), _text_w(l2, size, fn, ff))
        if best_w is None or w < best_w:
            best, best_w = [l1, l2], w
    return best


def _draw_item_name(page, text, cx, baseline, cfg):
    """
    Item name (center):
      1) max_width-e dhorle -> normal font_size
      2) ektu boro -> auto-shrink (min_font_size porjonto), ek line
      3) tar cheyeo boro -> dui line (dorkar hole ektu shrink)
    """
    text = " ".join(str(text or "").split())
    if not text:
        return
    fn, ff = _font(cfg["font"])
    size, min_size = float(cfg["font_size"]), float(cfg["min_font_size"])
    max_w, leading = float(cfg["max_width"]), float(cfg["line_height"])

    w = _text_w(text, size, fn, ff)
    words = text.split()

    if w <= max_w:
        lines, s = [text], size
    elif w * (min_size / size) <= max_w:                 # ektu boro -> shrink
        lines, s = [text], size * max_w / w
    elif len(words) > 1:                                 # beshi boro -> 2 line
        lines = _split_two(words, size, fn, ff)
        widest = max(_text_w(l, size, fn, ff) for l in lines)
        s = size if widest <= max_w else max(min_size, size * max_w / widest)
    else:                                                # ek-ta lomba shobdo
        lines, s = [text], min_size

    for i, line in enumerate(lines):
        lw = _text_w(line, s, fn, ff)
        sx = max_w / lw if lw > max_w else 1.0           # shesh bhorsha: horizontal squeeze
        _put(page, cx - lw * sx / 2, baseline + i * leading, line, s, fn, ff, sx)


# --------------------------------------------------------------------------
# panel helpers
# --------------------------------------------------------------------------
def _panel_rect(page) -> fitz.Rect:
    """Page-er bhetore panel outline (~130 x 200+ pt). Na pele page rect."""
    best = None
    for dr in page.get_drawings():
        r = dr["rect"]
        if 125 < r.width < 136 and r.height > 150:
            if best is None or r.get_area() > best.get_area():
                best = r
    return best or page.rect


def _place_panel(page, panel_bytes: bytes, slot: fitz.Rect):
    """Panel-er outline-ke slot-er sathe thik mile bosay (1:1, vector)."""
    src = fitz.open("pdf", panel_bytes)
    sp = src[0]
    pr = _panel_rect(sp)
    dx, dy = slot.x0 - pr.x0, slot.y0 - pr.y0
    page.show_pdf_page(fitz.Rect(dx, dy, dx + sp.rect.width, dy + sp.rect.height), src, 0)
    src.close()


def _draw_back_fallback(page, slot: fitz.Rect):
    """Back template file na thakle simple outline + hole (shudhu jate crash na kore)."""
    cyan = (0, 0.681, 0.938)
    page.draw_rect(slot, color=cyan, width=0.5)
    page.draw_circle((slot.x0 + slot.width / 2, slot.y0 + 18.45), 4.25, color=cyan, width=0.5)


def _slot_rect(layout: dict, tcfg: dict, idx: int) -> fitz.Rect:
    row, col = divmod(idx, layout["per_row"])
    x0, y0 = layout["cols"][col], tcfg["rows_y"][row]
    return fitz.Rect(x0, y0, x0 + layout["panel_w"], y0 + tcfg["panel_h"])


# --------------------------------------------------------------------------
# one front panel
# --------------------------------------------------------------------------
def _build_front(front_path, box_path, layout, tcfg, pack, item_name, range_text, logo_path):
    doc = fitz.open(front_path)
    page = doc[0]
    panel = _panel_rect(page)
    cx = (panel.x0 + panel.x1) / 2

    _draw_item_name(page, item_name, cx, tcfg["item_baseline"][pack], layout["item"])
    _put_centered(page, cx, tcfg["range_baseline"], range_text,
                  layout["range"]["font_size"], layout["range"]["font"])

    # size box (74.pdf ...) — months text-ke anchor kore mapped offset
    bdoc = fitz.open(box_path)
    bw, bh = bdoc[0].rect.width, bdoc[0].rect.height
    ox, oy = tcfg["size_box_xy"]
    page.show_pdf_page(fitz.Rect(ox, oy, ox + bw, oy + bh), bdoc, 0)
    bdoc.close()

    # OEKO-TEX customer logo block
    if logo_path and tcfg.get("logo_xy"):
        ldoc = fitz.open(logo_path)
        lw, lh = ldoc[0].rect.width, ldoc[0].rect.height
        lx, ly = tcfg["logo_xy"]
        page.show_pdf_page(fitz.Rect(lx, ly, lx + lw, ly + lh), ldoc, 0)
        ldoc.close()

    out = doc.tobytes()
    doc.close()
    return out


# --------------------------------------------------------------------------
# data -> sizes
# --------------------------------------------------------------------------
def _group_rows(rows: list) -> "OrderedDict":
    """Ek Style+Colour = ek sheet."""
    groups = OrderedDict()
    for r in rows:
        key = (str(r.get("Style", "")).strip(), str(r.get("Colour", "")).strip())
        groups.setdefault(key, []).append(r)
    return groups


def _sizes_of(group: list) -> list:
    """cm_size ('74 cm') theke sorted unique int list: [74, 80, 86, 92, 98]"""
    seen = set()
    for r in group:
        m = re.search(r"\d+", str(r.get("cm_size", "")))
        if not m:
            raise SizeTagError(f"cm_size paoa jay ni (Sizes = '{r.get('Sizes', '')}'). "
                               "Data table-e cm_size column check korun.")
        seen.add(int(m.group()))
    return sorted(seen)


def _pack_key(pack: str) -> str:
    return "2 Pack" if re.search(r"\b2\b", str(pack or "")) else "Single Pack"


def _dept_dir(department: str) -> str:
    for d in list_departments():
        if d.lower() == str(department or "").strip().lower():
            return d
    raise SizeTagError(f"Department folder paoa jay ni: '{department}'. "
                       f"Ache: {', '.join(list_departments()) or '(kichu nai)'}")


def _locate(ddir: str, name: str):
    """Prothome department folder-e, na pele templates/Sizetag/ root-e khuje.
    name-e sub-folder thakte pare (e.g. 'Back Side/Regular_Back_Side.pdf'). Na pele None."""
    for base in (ddir, SIZETAG_ROOT):
        p = os.path.join(base, name)
        if os.path.isfile(p):
            return p
    return None


def _find_pad(ddir: str, name: str) -> str:
    p = _locate(ddir, name)
    if p is None:
        raise SizeTagError("Template file paoa jay ni: templates/Sizetag/" + name)
    return p


def _need(path: str) -> str:
    if not os.path.isfile(path):
        raise SizeTagError("Template file paoa jay ni: " + os.path.relpath(path, BASE_DIR))
    return path


# --------------------------------------------------------------------------
# one sheet (one page)
# --------------------------------------------------------------------------
def _build_sheet(group, layout, tcfg, dept, pack, customer) -> bytes:
    row0 = group[0]
    sizes = _sizes_of(group)
    if len(sizes) > layout["max_fronts"]:
        raise SizeTagError(f"{len(sizes)} ta size — ekta Pad-e maximum {layout['max_fronts']} ta Front + 1 Back.")

    ddir = os.path.join(SIZETAG_ROOT, dept)
    pad_path = _find_pad(ddir, tcfg["pad_file"])
    front_path = _need(os.path.join(ddir, tcfg["front_file"][pack].format(dept=dept)))
    back_name = tcfg["back_file"].format(dept=dept)
    back_path = _locate(ddir, back_name)           # shared: templates/Sizetag/Back Side/...
    back_cfg = os.path.join(BASE_DIR, "config", tcfg["back_mapping"])

    missing = [f"{cm}.pdf" for cm in sizes if not os.path.isfile(os.path.join(ddir, f"{cm}.pdf"))]
    if missing:
        raise SizeTagError(f"Size box template paoa jay ni ({dept}): {', '.join(missing)}")

    logo_path = None
    if tcfg.get("needs_customer"):
        if not customer:
            raise SizeTagError("With OEKO-TEX-er jonno Customer select korun.")
        logo_path = _find_customer_file(customer)

    range_text = f"{sizes[0]}-{sizes[-1]}" if sizes[0] != sizes[-1] else str(sizes[0])
    item_name = row0.get("Item_name_English", "")

    # 1) Pad header (ORDER ID, Style, Designer ... fixed coordinates)
    base = fitz.open("pdf", fill_single_label(pad_path, row0, load_field_config()))
    page = base[0]

    # 2) Front panels — 1..N
    for i, cm in enumerate(sizes):
        panel_bytes = _build_front(front_path, os.path.join(ddir, f"{cm}.pdf"),
                                   layout, tcfg, pack, item_name, range_text, logo_path)
        _place_panel(page, panel_bytes, _slot_rect(layout, tcfg, i))

    # 3) Back panel — (N+1) number slot
    back_slot = _slot_rect(layout, tcfg, len(sizes))
    if back_path:
        with open(back_path, "rb") as f:
            _place_panel(page, f.read(), back_slot)
    else:
        warnings.warn(f"Back template nai ({back_name}) — simple outline ankhlam.")
        _draw_back_fallback(page, back_slot)

    # 4) "Front Side" / "Back Side" label — shudhu byabohrito slot-e
    lab = layout["label"]
    for i in range(len(sizes) + 1):
        row, col = divmod(i, layout["per_row"])
        text = "Front Side" if i < len(sizes) else "Back Side"
        _put_centered(page, tcfg["label_centers"][col], tcfg["label_baseline_y"][row],
                      text, lab["font_size"], lab["font"])

    out = base.tobytes()
    base.close()

    # 5) Back text: product_name + washing_code (exact back slot-e)
    return fill_back(out, row0, config_path=back_cfg, panel=back_slot)


# --------------------------------------------------------------------------
# public API
# --------------------------------------------------------------------------
def generate_batch(rows: list, type_name: str = "Regular", department: str = None,
                   pack: str = "Single Pack", customer: str = None) -> bytes:
    """
    rows       : data table-er shob row (per_row=True diye pathate hobe — shob size ek sathe lage)
    type_name  : 'Regular' | 'With OEKO-TEX'
    department : folder name (e.g. 'Baby'); None hole rows[0]['Dept'] theke
    pack       : 'Single Pack' | '2 Pack'
    customer   : With OEKO-TEX hole customer name (oeko_tex/<name>.pdf)
    Returns merged PDF bytes (ek Style+Colour = ek page).
    """
    layout = load_layout()
    if type_name not in layout["types"]:
        raise SizeTagError(f"Unknown Size Tag type: {type_name}")
    if not rows:
        raise SizeTagError("Data row nai.")

    tcfg = layout["types"][type_name]
    dept = _dept_dir(department or rows[0].get("Dept", ""))
    pack = _pack_key(pack)

    merged = fitz.open()
    for group in _group_rows(rows).values():
        sheet = fitz.open("pdf", _build_sheet(group, layout, tcfg, dept, pack, customer))
        merged.insert_pdf(sheet)
        sheet.close()
    out = merged.tobytes()
    merged.close()
    return out
