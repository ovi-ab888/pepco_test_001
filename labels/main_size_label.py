"""
labels/main_size_label.py
"Main Size Label" — PEPCO size sticker Pad (General Items block).

Templates:
    templates/Main Size Label/Pad/<pad>.pdf                (4 Pad files)
    templates/Main Size Label/<Folder>/<size>.pdf          (one sticker per size)
      Folders: Baby, KIDS, MEN, WOMEN, OLDER
      e.g. Baby/0_3.pdf, KIDS/3_4.pdf, KIDS/92_98.pdf, OLDER/9-10.pdf, MEN/XL.pdf

Logic (Hanger Sticker-er moto, kintu 4-ta Pad):
  1. Data-r "Sizes" (XS, S, M ... / 3/4, 4/5 ... / 92-98 ...) er proti token
     ke shob folder-er file-er sathe EXACT match kora hoy.
  2. Je folder-e shob size mile jay, sheitar Pad use hoy:
        Baby -> Baby_Pad | KIDS -> KIDS_Pad | OLDER -> OLDER_Pad |
        MEN / WOMEN -> MEN___WOMEN_Pad
  3. Letter size (XS..3XL) MEN ar WOMEN dui folder-e ache -> Item_name_English
     dekhe thik hoy (WOMEN age check, karon "WOMENS'" er bhetore "MEN" ache).
  4. Slot-gulo Pad PDF-er nijer outline theke auto-detect hoy, sticker size
     onujayi (smallest size first). Slot-er cheye beshi size -> next Pad page.

Notun size = shudhu PDF drop korle hoy (code change lagbe na).
"""
import os
import re
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
import fitz
from engine.label_engine import fill_single_label
from labels.benefite import (
    BenefiteSizeError,
    load_field_config,
    _item_style_swapped,
    _without_sizes,
)

BASE_DIR = os.path.join(os.path.dirname(__file__), "..")
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")
ROOT_NAME = "Main Size Label"

# size folder -> Pad file (inside templates/Main Size Label/Pad/)
PAD_FOR_FOLDER = {
    "Baby": "Baby_Pad.pdf",
    "KIDS": "KIDS_Pad.pdf",
    "OLDER": "OLDER_Pad.pdf",
    "MEN": "MEN___WOMEN_Pad.pdf",
    "WOMEN": "MEN___WOMEN_Pad.pdf",
}

# baby cm size -> months range key (PO te "56, 62 ..." lekha thakle)
CM_TO_KEY = {
    "56": "0-0", "62": "0-3", "68": "3-6", "74": "6-9",
    "80": "9-12", "86": "12-18", "92": "18-24", "98": "24-36",
}

# Slot positions (x0, y0, x1, y1 in PDF points), top row -> bottom row, left -> right.
# Fallback jokhon Pad template-e slot-er nil outline NAI (GitHub-er Pad-gulote outline muchhe deya).
# Outline thakle template theke auto-detect hoy, ar ei list lage na.
PAD_SLOTS = {
    "Baby_Pad.pdf": [
        (90.6, 214.0, 189.9, 384.1), (195.5, 214.0, 294.7, 384.1), (300.4, 214.0, 399.6, 384.1),
        (405.3, 214.0, 504.5, 384.1), (510.2, 214.0, 609.4, 384.1), (615.0, 214.0, 714.3, 384.1),
        (719.9, 214.0, 819.1, 384.1),
        (90.6, 410.6, 189.9, 580.6), (195.5, 410.6, 294.7, 580.6), (300.4, 410.6, 399.6, 580.6),
        (405.3, 410.6, 504.5, 580.6), (510.2, 410.6, 609.4, 580.6), (615.0, 410.6, 714.3, 580.6),
        (719.9, 410.6, 819.1, 580.6),
    ],
    "KIDS_Pad.pdf": [
        (102.7, 219.4, 167.9, 344.2), (173.5, 219.4, 238.7, 344.2), (244.4, 219.4, 309.6, 344.2),
        (315.3, 219.4, 380.5, 344.2), (386.1, 219.4, 451.3, 344.2), (457.0, 219.4, 522.2, 344.2),
    ],
    "MEN___WOMEN_Pad.pdf": [
        (102.7, 219.4, 167.9, 327.2), (173.5, 219.4, 238.7, 327.2), (244.4, 219.4, 309.6, 327.2),
        (315.3, 219.4, 380.5, 327.2), (386.1, 219.4, 451.3, 327.2), (457.0, 219.4, 522.2, 327.2),
        (527.9, 219.4, 593.1, 327.2), (598.7, 219.4, 663.9, 327.2),
    ],
    "OLDER_Pad.pdf": [
        (90.6, 214.0, 212.5, 327.4), (218.2, 214.0, 340.1, 327.4), (345.8, 214.0, 467.6, 327.4),
        (473.3, 214.0, 595.2, 327.4),
        (90.6, 337.3, 212.5, 450.7), (218.2, 337.3, 340.1, 450.7), (345.8, 337.3, 467.6, 450.7),
        (473.3, 337.3, 595.2, 450.7),
    ],
}

LETTER_ORDER = ["XXS", "XS", "S", "M", "L", "XL", "XXL", "3XL", "4XL", "5XL"]
_RANGE_RE = re.compile(r"^(\d+)\s*[-_:/]\s*(\d+)$")


# ----------------------------- size keys -----------------------------
def _key(token: str) -> str:
    """'3/4' '3_4' '3-4' -> '3-4' ; '15' -> '15' ; 'xxxl' -> '3XL' ; 'XL' -> 'XL'"""
    t = str(token).strip().upper().replace(".PDF", "")
    m = _RANGE_RE.match(t)
    if m:
        return f"{int(m.group(1))}-{int(m.group(2))}"
    if t == "XXXL":
        return "3XL"
    if t == "XXXXL":
        return "4XL"
    return t


def _sort_key(key: str):
    m = _RANGE_RE.match(key)
    if m:
        return (0, int(m.group(1)), int(m.group(2)))
    if key.isdigit():
        return (0, int(key), int(key))
    if key in LETTER_ORDER:
        return (1, LETTER_ORDER.index(key), 0)
    return (2, 0, 0)


def _find_dir(parent: str, name: str):
    """Case / extra-space tolerant folder lookup (Linux server case-sensitive)."""
    if not os.path.isdir(parent):
        return None
    for d in os.listdir(parent):
        if d.strip().lower() == name.strip().lower() and os.path.isdir(os.path.join(parent, d)):
            return os.path.join(parent, d)
    return None


def _scan_folders():
    """-> (root, index, paths)
    index = {folder: {size_key: filename}} ; paths = {folder: real folder path}.
    Folder names Baby / KIDS / MEN / WOMEN / OLDER — upper/lower case ba extra space hole-o cholbe."""
    root = _find_dir(TEMPLATES_DIR, ROOT_NAME)
    index, paths = {}, {}
    if not root:
        return None, index, paths
    canon = {k.lower(): k for k in PAD_FOR_FOLDER}
    for d in sorted(os.listdir(root)):
        path = os.path.join(root, d)
        folder = canon.get(d.strip().lower())
        if not folder or not os.path.isdir(path):
            continue
        paths[folder] = path
        index[folder] = {
            _key(os.path.splitext(f)[0]): f
            for f in os.listdir(path) if f.lower().endswith(".pdf")
        }
    return root, index, paths


# ----------------------------- MEN / WOMEN -----------------------------
def _gender(rows: list):
    """Item_name_English theke MEN / WOMEN. WOMEN age (WOMENS' er bhetore MEN ache).
    Na pele Dept column (MEN/WOMEN) fallback."""
    for r in rows:
        name = str(r.get("Item_name_English", "")).upper()
        if re.search(r"\bWOMEN", name):
            return "WOMEN"
        if re.search(r"\bMEN", name):
            return "MEN"
    for r in rows:
        dept = str(r.get("Dept", "")).strip().upper()
        if dept in ("MEN", "WOMEN"):
            return dept
    return None


# ----------------------------- Pad helpers -----------------------------
def _slot_rects(page) -> list:
    """Pad-er slot outline-gulo: shobcheye beshi bar ashe emon same-size rect group,
    top row -> bottom row, left -> right."""
    groups = {}
    for d in page.get_drawings():
        r = d["rect"]
        if 40 < r.width < 250 and 40 < r.height < 250:
            groups.setdefault((round(r.width, 1), round(r.height, 1)), {})[
                (round(r.x0), round(r.y0))] = r
    groups = {k: v for k, v in groups.items() if len(v) >= 2}
    if not groups:
        return []
    best = max(groups.items(), key=lambda kv: (len(kv[1]), kv[0][0] * kv[0][1]))[1]
    return sorted(best.values(), key=lambda r: (round(r.y0 / 20), r.x0))


def _artwork_rect(page) -> fitz.Rect:
    """Sticker-er asol artwork box (page theke 0.1-0.2pt bhetore thake)."""
    rect = None
    for d in page.get_drawings():
        rect = fitz.Rect(d["rect"]) if rect is None else rect | d["rect"]
    return rect if rect is not None and not rect.is_empty else fitz.Rect(page.rect)


def _place(page, slot: fitz.Rect, sticker_path: str):
    sticker = fitz.open(sticker_path)
    sp = sticker[0]
    sw, sh = sp.rect.width, sp.rect.height
    art = _artwork_rect(sp)
    if abs(art.width - slot.width) > 3 or abs(art.height - slot.height) > 3:
        art = fitz.Rect(sp.rect)          # artwork size slot-er sathe na mille page-ke center kori
    cx, cy = (slot.x0 + slot.x1) / 2, (slot.y0 + slot.y1) / 2
    dx, dy = cx - (art.x0 + art.x1) / 2, cy - (art.y0 + art.y1) / 2
    page.show_pdf_page(fitz.Rect(dx, dy, dx + sw, dy + sh), sticker, 0)
    sticker.close()


# ----------------------------- main -----------------------------
def generate_batch(rows: list) -> bytes:
    """rows = order-level rows (app._order_rows: 1 row, Sizes = shob size comma-joined)."""
    root, index, paths = _scan_folders()
    if not root:
        found = sorted(os.listdir(TEMPLATES_DIR)) if os.path.isdir(TEMPLATES_DIR) else "templates/ folder missing"
        raise BenefiteSizeError(
            f"Main Size Label: folder 'Main Size Label' not found inside {os.path.abspath(TEMPLATES_DIR)}. "
            f"Found there: {found}"
        )
    if not index:
        raise BenefiteSizeError(
            f"Main Size Label: no size folders (Baby, KIDS, MEN, WOMEN, OLDER) inside {os.path.abspath(root)}. "
            f"Found there: {sorted(os.listdir(root))}"
        )

    tokens = []
    for r in rows:
        for t in str(r.get("Sizes", "")).split(","):
            t = t.strip()
            if t and t not in tokens:
                tokens.append(t)
    if not tokens:
        raise BenefiteSizeError("Main Size Label: Sizes column is empty, no size to generate.")

    # token -> {folder: size_key}
    found, missing = {}, []
    for t in tokens:
        k = _key(t)
        hit = {f: k for f, files in index.items() if k in files}
        if not hit and k in CM_TO_KEY and CM_TO_KEY[k] in index.get("Baby", {}):
            hit = {"Baby": CM_TO_KEY[k]}
        if hit:
            found[t] = hit
        else:
            missing.append(t)
    if missing:
        raise BenefiteSizeError(
            f"Main Size Label: no sticker file for size(s): {', '.join(missing)}. "
            f"Upload the PDF (e.g. 9-10.pdf) into the matching folder under templates/Main Size Label/."
        )

    common = set.intersection(*(set(h) for h in found.values()))
    if not common:
        raise BenefiteSizeError(
            "Main Size Label: sizes belong to different categories ("
            + "; ".join(f"{t} -> {'/'.join(sorted(h))}" for t, h in found.items())
            + "). One PO must have only one category."
        )
    if len(common) > 1:  # MEN vs WOMEN (letter sizes)
        g = _gender(rows)
        if g not in common:
            raise BenefiteSizeError(
                "Main Size Label: MEN or WOMEN could not be detected. "
                "Write MEN or WOMEN in the Item_name_English column of the table."
            )
        folder = g
    else:
        folder = next(iter(common))

    pad_dir = _find_dir(root, "Pad")
    pad_path = os.path.join(pad_dir, PAD_FOR_FOLDER[folder]) if pad_dir else None
    if not pad_path or not os.path.exists(pad_path):
        raise BenefiteSizeError(
            f"Main Size Label: Pad template not found: {PAD_FOR_FOLDER[folder]} "
            f"(expected in {os.path.abspath(os.path.join(root, 'Pad'))})"
        )

    keys = sorted({found[t][folder] for t in tokens}, key=_sort_key)
    stickers = [os.path.join(paths[folder], index[folder][k]) for k in keys]

    tpl = fitz.open(pad_path)
    slots = _slot_rects(tpl[0])          # template-e outline thakle seta
    tpl.close()
    if not slots:                         # na thakle fixed position
        slots = [fitz.Rect(*r) for r in PAD_SLOTS.get(PAD_FOR_FOLDER[folder], [])]
    if not slots:
        raise BenefiteSizeError(f"Main Size Label: no sticker slots found in {PAD_FOR_FOLDER[folder]}.")

    field_config = _item_style_swapped(load_field_config())
    header_row = _without_sizes(rows[0])

    merged = fitz.open()
    for start in range(0, len(stickers), len(slots)):
        page_doc = fitz.open("pdf", fill_single_label(pad_path, header_row, field_config))
        for slot, sp in zip(slots, stickers[start:start + len(slots)]):
            _place(page_doc[0], slot, sp)
        merged.insert_pdf(page_doc)
        page_doc.close()
    out = merged.tobytes()
    merged.close()
    return out
