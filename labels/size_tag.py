"""
labels/size_tag.py

Size Tag — General Items-er "Size Tag" checkbox + dropdown (4 variant):

    Regular | 2pack | OEKO-TEX | 2pack_OEKO-TEX

Ek sheet (Pad) ei tukro gulo jure toiri hoy:

    Pad (header + sheet)      -> Pad.pdf  /  Pad_oeko_tex.pdf (86mm, OEKO variant)
    Front panel (per size)    -> <Dept>/<Prefix>_<variant>.pdf  + Item_name_English + size range
    Size box (per size)       -> <Dept>/<cm_size>.pdf         (74.pdf, 80.pdf ...)
    OEKO-TEX logo block       -> oeko_tex/<Supplier_name>.pdf (OEKO variant-e, Supplier_name diye match)
    Back panel (last slot)    -> Back Side/*.pdf  + product_name + washing_code

Folder:
    templates/Sizetag/
        Pad.pdf, Pad_oeko_tex.pdf
        Back Side/Regular_Back_Side.pdf, Oeko_tex_Back_Side.pdf
        oeko_tex/<Supplier name>.pdf
        Baby/  KIDS/  OLDER/  MEN_&_WOMEN/
            56.pdf 62.pdf ... 98.pdf            (size box, cm_size diye)
            Baby_Regular.pdf, Baby_2pack.pdf, Baby_OEKO-TEX.pdf, Baby_2pack_OEKO-TEX.pdf
        (MEN_&_WOMEN-e: MEN_Regular.pdf, WOMEN_Regular.pdf ... — MEN/WOMEN data theke)

Department data-r Dept column theke auto bojha hoy (na pele cm_size-er file dekhe).
Size gulo data-r cm_size theke (ascending). N ta size hole 1..N slot-e Front,
(N+1) number slot-e Back. Size range ("74-98") = prothom-shesh size.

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


class SizeTagError(Exception):
    """User-ke dekhanor moto bujhano error (missing template / size etc.)."""


# --------------------------------------------------------------------------
# config + discovery
# --------------------------------------------------------------------------
def load_field_config() -> list:
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def load_layout() -> dict:
    with open(LAYOUT_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def list_variants() -> list:
    """Dropdown option: ['Regular', '2pack', 'OEKO-TEX', '2pack_OEKO-TEX'] (Regular = default)"""
    return list(load_layout()["variants"].keys())


def _variant(layout: dict, variant: str):
    """-> (type_cfg, pack, front_file_pattern, needs_logo)"""
    v = layout["variants"].get(variant)
    if v is None:
        raise SizeTagError(f"Unknown Size Tag type: '{variant}'. Ache: {', '.join(layout['variants'])}")
    tcfg = layout["types"][v["type"]]
    return tcfg, v["pack"], v["front_file"], bool(tcfg.get("logo_xy"))


def _subfolders(path: str) -> list:
    if not os.path.isdir(path):
        return []
    return sorted(d for d in os.listdir(path) if os.path.isdir(os.path.join(path, d)))


def list_departments() -> list:
    """templates/Sizetag/ er department folder (oeko_tex, Back Side bade).
    e.g. ['Baby', 'KIDS', 'MEN_&_WOMEN', 'OLDER']"""
    layout = load_layout()
    skip = {d.lower() for d in layout.get("reserved_dirs", [layout["customer_dir"]])}
    return [d for d in _subfolders(SIZETAG_ROOT) if d.lower() not in skip]


def list_customers() -> list:
    """templates/Sizetag/oeko_tex/*.pdf -> logo file-er naam (Supplier_name-er sathe milbe)"""
    path = os.path.join(SIZETAG_ROOT, load_layout()["customer_dir"])
    if not os.path.isdir(path):
        return []
    return sorted(os.path.splitext(f)[0] for f in os.listdir(path) if f.lower().endswith(".pdf"))


def _norm_name(x) -> str:
    """'K. C. PRINT LTD.' / 'k c print ltd' / 'KC PRINT LTD' -> 'kcprintltd'"""
    return re.sub(r"[^0-9a-z]+", "", str(x or "").casefold())


def _find_supplier_logo(supplier: str) -> str:
    """Supplier_name-er sathe milano logo PDF (oeko_tex folder). Na pele SizeTagError."""
    if not str(supplier or "").strip():
        raise SizeTagError("Supplier_name khali — OEKO-TEX logo bachai kora jachhe na. Data table-e Supplier_name din.")
    folder = os.path.join(SIZETAG_ROOT, load_layout()["customer_dir"])
    for name in list_customers():
        if _norm_name(name) == _norm_name(supplier):
            return os.path.join(folder, name + ".pdf")
    have = ", ".join(list_customers()) or "(kichu nai)"
    raise SizeTagError(f"OEKO-TEX logo file paoa jay ni: Supplier_name = '{supplier}'. "
                       f"templates/Sizetag/oeko_tex/ e oi nam-e PDF din. Ache: {have}")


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

    # OEKO-TEX logo block (Supplier_name diye bachai kora)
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
# data -> sizes / department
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


def _range_text(sizes: list) -> str:
    """[74, 80, 98] -> '74-98'  (ek-ta size hole shudhu '74')"""
    return f"{sizes[0]}-{sizes[-1]}" if sizes[0] != sizes[-1] else str(sizes[0])


def _tokens(name: str) -> list:
    """'MEN_&_WOMEN' -> ['men', 'women'] ; 'BABY' -> ['baby']"""
    return [t for t in re.split(r"[^0-9a-z]+", str(name or "").casefold()) if t]


def detect_department(rows: list):
    """
    Data theke department folder bojha:
      1) Dept column (BABY -> Baby, MEN/WOMEN -> MEN_&_WOMEN ...)
      2) na mille: je folder-e shob cm_size-er file ache (jodi ekta-i hoy)
    Na bujhle None (UI tokhon user-ke select korte dey).
    """
    depts = list_departments()
    if not rows or not depts:
        return None
    want = _tokens(rows[0].get("Dept", ""))
    if want:
        for d in depts:                                        # sob token mile
            if set(want) <= set(_tokens(d)):
                return d
        for d in depts:                                        # kono ekta token mile
            if set(want) & set(_tokens(d)):
                return d
    try:
        sizes = _sizes_of(rows)
    except SizeTagError:
        return None
    hits = [d for d in depts
            if all(os.path.isfile(os.path.join(SIZETAG_ROOT, d, f"{cm}.pdf")) for cm in sizes)]
    return hits[0] if len(hits) == 1 else None


def _dept_dir(department: str) -> str:
    for d in list_departments():
        if d.lower() == str(department or "").strip().lower():
            return d
    raise SizeTagError(f"Department folder paoa jay ni: '{department}'. "
                       f"Ache: {', '.join(list_departments()) or '(kichu nai)'}")


def _file_prefix(dept: str, rows: list) -> str:
    """Front file-er prefix.  Folder 'Baby' -> 'Baby' (Baby_Regular.pdf).
    Folder 'MEN_&_WOMEN' -> 'MEN' ba 'WOMEN' (MEN_Regular.pdf / WOMEN_Regular.pdf) — data theke."""
    parts = [p for p in re.split(r"_&_|\s*&\s*", dept) if p]
    if len(parts) <= 1:
        return dept
    dept_col = str(rows[0].get("Dept", "")).strip().casefold() if rows else ""
    for p in parts:                                   # Dept column = MEN / WOMEN
        if p.casefold() == dept_col:
            return p
    for r in rows:                                    # Item_name_English (WOMEN age: "WOMENS'" er bhetore MEN ache)
        name = str(r.get("Item_name_English", "")).upper()
        for p in sorted(parts, key=len, reverse=True):
            if re.search(r"\b" + re.escape(p.upper()), name):
                return p
    raise SizeTagError(f"'{dept}' folder-e {' na '.join(parts)} bojha jay ni. "
                       f"Dept column-e {' ba '.join(parts)} din ba Item_name_English-e likhun.")


def _resolve_dept(rows: list, department):
    dept = department or detect_department(rows)
    if not dept:
        raise SizeTagError(
            f"Department bojha jay ni (Dept = '{rows[0].get('Dept', '') if rows else ''}'). "
            f"Ache: {', '.join(list_departments()) or '(kichu nai)'}. Department select korun.")
    return _dept_dir(dept)


def _locate(ddir: str, name: str):
    """Prothome department folder-e, na pele templates/Sizetag/ root-e khuje.
    name-e sub-folder thakte pare (e.g. 'Back Side/Regular_Back_Side.pdf'). Na pele None."""
    for base in (ddir, SIZETAG_ROOT):
        p = os.path.join(base, name)
        if os.path.isfile(p):
            return p
    return None


def _need(path):
    if not path or not os.path.isfile(path):
        raise SizeTagError("Template file paoa jay ni: " + (os.path.relpath(path, BASE_DIR) if path else "?"))
    return path


# --------------------------------------------------------------------------
# one sheet (one page)
# --------------------------------------------------------------------------
def _build_sheet(group, layout, tcfg, dept, pack, front_pat, needs_logo) -> bytes:
    row0 = group[0]
    sizes = _sizes_of(group)
    if len(sizes) > layout["max_fronts"]:
        raise SizeTagError(f"{len(sizes)} ta size — ekta Pad-e maximum {layout['max_fronts']} ta Front + 1 Back.")

    ddir = os.path.join(SIZETAG_ROOT, dept)
    pad_name = tcfg["pad_file"]
    pad_path = _locate(ddir, pad_name)
    if pad_path is None:
        raise SizeTagError("Template file paoa jay ni: templates/Sizetag/" + pad_name)
    front_path = _need(os.path.join(ddir, front_pat.format(prefix=_file_prefix(dept, group))))
    back_name = tcfg["back_file"].format(dept=dept)
    back_path = _locate(ddir, back_name)           # shared: templates/Sizetag/Back Side/...
    back_cfg = os.path.join(BASE_DIR, "config", tcfg["back_mapping"])

    missing = [f"{cm}.pdf" for cm in sizes if not os.path.isfile(os.path.join(ddir, f"{cm}.pdf"))]
    if missing:
        raise SizeTagError(f"Size box template paoa jay ni ({dept}): {', '.join(missing)}")

    logo_path = _find_supplier_logo(row0.get("Supplier_name", "")) if needs_logo else None

    range_text = _range_text(sizes)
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
# UI helper: generate korar AGE check
# --------------------------------------------------------------------------
def preview(rows: list, variant: str = "Regular", department: str = None) -> dict:
    """
    Exception chhuray na — UI eta diye status dekhay.
    Returns {"ok", "department", "sheets": [{"label","sizes","range","back_slot"}],
             "problems": [generate hobe na], "warnings": [generate hobe]}
    """
    res = {"ok": False, "department": None, "sheets": [], "problems": [], "warnings": []}
    layout = load_layout()
    try:
        tcfg, pack, front_pat, needs_logo = _variant(layout, variant)
    except SizeTagError as e:
        res["problems"].append(str(e))
        return res
    if not rows:
        res["problems"].append("Data row nai.")
        return res
    try:
        dept = _resolve_dept(rows, department)
    except SizeTagError as e:
        res["problems"].append(str(e))
        return res
    res["department"] = dept
    ddir = os.path.join(SIZETAG_ROOT, dept)

    if _locate(ddir, tcfg["pad_file"]) is None:
        res["problems"].append(f"Pad template nai: {tcfg['pad_file']}")
    try:
        front_name = front_pat.format(prefix=_file_prefix(dept, rows))
        if not os.path.isfile(os.path.join(ddir, front_name)):
            res["problems"].append(f"Front template nai: {dept}/{front_name}")
    except SizeTagError as e:
        res["problems"].append(str(e))
    if _locate(ddir, tcfg["back_file"].format(dept=dept)) is None:
        res["warnings"].append("Back Side template nai — simple outline boshbe.")

    for (style, colour), group in _group_rows(rows).items():
        try:
            sizes = _sizes_of(group)
        except SizeTagError as e:
            res["problems"].append(str(e))
            continue
        if len(sizes) > layout["max_fronts"]:
            res["problems"].append(f"{len(sizes)} ta size — ekta Pad-e maximum {layout['max_fronts']} ta.")
        missing = [f"{cm}.pdf" for cm in sizes if not os.path.isfile(os.path.join(ddir, f"{cm}.pdf"))]
        if missing:
            res["problems"].append(f"Size box nai ({dept}): {', '.join(missing)}")
        if needs_logo:
            try:
                _find_supplier_logo(group[0].get("Supplier_name", ""))
            except SizeTagError as e:
                res["problems"].append(str(e))
        res["sheets"].append({
            "label": " · ".join(x for x in (style, colour) if x) or "Sheet",
            "sizes": sizes, "range": _range_text(sizes), "back_slot": len(sizes) + 1,
        })

    res["ok"] = not res["problems"]
    return res


# --------------------------------------------------------------------------
# public API
# --------------------------------------------------------------------------
def generate_batch(rows: list, variant: str = "Regular", department: str = None) -> bytes:
    """
    rows       : data table-er shob row (app-e per_row=True — shob size ek sathe lage)
    variant    : 'Regular' | '2pack' | 'OEKO-TEX' | '2pack_OEKO-TEX'
    department : None hole data-r Dept / cm_size theke auto
    Returns merged PDF bytes (ek Style+Colour = ek page).
    """
    layout = load_layout()
    tcfg, pack, front_pat, needs_logo = _variant(layout, variant)
    if not rows:
        raise SizeTagError("Data row nai.")
    dept = _resolve_dept(rows, department)

    merged = fitz.open()
    for group in _group_rows(rows).values():
        sheet = fitz.open("pdf", _build_sheet(group, layout, tcfg, dept, pack, front_pat, needs_logo))
        merged.insert_pdf(sheet)
        sheet.close()
    out = merged.tobytes()
    merged.close()
    return out
