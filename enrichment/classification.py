# ================================================================
#  swingtag_csv/classification.py
#  Item classification / collection niye helper function.
#  (Ported as-is from SS27 classification.py — shudhu import path
#  "constants" -> "enrichment.constants" e change kora hoyeche.)
# ================================================================
import re

from enrichment.constants import COLLECTION_MAPPING


def detect_gender_from_name(item_name_en):
    """Item name English theke Women / Mens bojha (shudhu 'Adult nightwear'-er jonno dorkar).
    'Women's' er bhitore 'men' ache, tai age Women check kora hoy + word boundary."""
    n = (item_name_en or "").lower()
    if re.search(r"\b(women|womens|woman|womans|ladies|lady)\b", n):
        return "Women"
    if re.search(r"\b(men|mens|man|male)\b", n):
        return "Mens"
    return None


def get_classification_type(item_class):
    """Determine class type key used in COLLECTION_MAPPING."""
    if not item_class:
        return None
    ic = item_class.lower()
    if 'younger girls outerwear' in ic:
        return 'yg'
    if 'older girls outerwear' in ic:
        return 'og'
    if 'younger boys outerwear' in ic:
        return 'yb'
    if 'older boys outerwear' in ic:
        return 'ob'
    if 'baby girls outerwear' in ic:
        return 'a'
    if 'baby boys outerwear' in ic:
        return 'b'
    if 'baby girls essentials' in ic:
        return 'd_girls'
    if 'baby boys essentials' in ic:
        return 'd'
    if 'ladies outerwear' in ic:
        return 'l'
    if 'mens outerwear' in ic:
        return 'm'
    return None


def map_item_class_to_dept_label(item_class, item_name_en=None):
    """Map item_class text to UI Department names."""
    if not item_class:
        return None
    ic = item_class.lower()
    if 'baby boys outerwear' in ic or 'baby boys essentials' in ic:
        return "Baby Boy"
    if 'baby girls outerwear' in ic or 'baby girls essentials' in ic:
        return "Baby Girl"

    # Boys: younger/older outerwear + nightwear
    if any(x in ic for x in [
        'younger boys outerwear',
        'older boys outerwear',
        'boys nightwear',
    ]):
        return "Boys"

    # Girls: younger/older outerwear + nightwear
    if any(x in ic for x in [
        'younger girls outerwear',
        'older girls outerwear',
        'girls nightwear',
    ]):
        return "Girls"

    if 'ladies outerwear' in ic:
        return "Women"
    if 'adult nightwear' in ic:
        # Men ba Women duitai hote pare — Item name English theke thik hobe
        return detect_gender_from_name(item_name_en)
    if 'mens outerwear' in ic:
        return "Mens"
    return None


def modify_collection(collection, item_class):
    """Append B/G based on gender groups."""
    if not item_class:
        return collection
    ic = item_class.lower()
    if any(x in ic for x in ['younger boys', 'older boys', 'boys nightwear']):
        return f"{collection} B"
    if any(x in ic for x in ['younger girls', 'older girls', 'girls nightwear']):
        return f"{collection} G"
    return collection


def map_collection_name(collection, item_class):
    """COLLECTION_MAPPING theke match kora notun collection name. Na pele ager ta."""
    class_type = get_classification_type(item_class)
    collection = str(collection)
    if class_type and class_type in COLLECTION_MAPPING:
        for orig, new in COLLECTION_MAPPING[class_type].items():
            if orig.upper() in collection.upper():
                return new
    return collection
