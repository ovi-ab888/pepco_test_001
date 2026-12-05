# ================================================================
#  swingtag_csv/constants.py
#  CSV-export feature-er nijer constants — label engine-er
#  extractor/constants.py-r shathe kono conflict nai (alada namespace).
# ================================================================

WASHING_CODES = {
    '1': 'yjnst',
    '2': 'yjnpt',
    '3': 'djnst',
    '4': 'djnpt',
    '5': 'djnqt',
    '6': 'djnqu',
    '7': 'gjnpt',
    '8': 'gjnpu',
    '9': 'gjnqt',
    '10': 'gjnqu',
    '11': 'ijnst',
    '12': 'ijnsu',
    '13': 'ijnpu',
    '14': 'ijnsv',
    '15': 'djnstw',
    '16': 'gjnpt',
    '17': 'djnst',
    '18': 'djnpt',
    '19': 'yjnst',
    '20': 'cjnst',
}


# ================================================================
#  Garments Cad Type  ->  Care Instructions + Washing Code (ek-sathe)
#  UI-te Cad Type select korle ei duita-i auto-select hoy.
#
#  "care"    = Care Instructions sheet-er EN column-er HUBOHU text
#              (spelling/CAPS/full stop shob mile thakte hobe).
#  "washing" = WASHING_CODES-er key ('1'..'15'). None dile Washing Code
#              ager moto-i thake (change hoy na).
#  care khali [] thakle Care Instructions-o change hoy na.
#
#  NOTUN Cad Type add korte: shudhu niche notun ekta entry din.
# ================================================================
CAD_TYPE_MAPPING = {
    "Solid Garments": {
        "washing": "9",   # TODO: Solid-er sothik Washing Code key din
        "care": [
            "Wash before use",
            "WASH SEPARATELY WITH SIMILAR COLOURS",
            "Wash and iron inside-out",
            "Do not iron on print and applications",
        ],
    },
    "AOP Garments": {
        "washing": "9",   # TODO: AOP-er sothik Washing Code key din
        "care": [
            "Wash before use",
            "WASH SEPARATELY WITH SIMILAR COLOURS",
            "Do not dry in direct sunlight",
            "Appearance of fabric improves after ironing",
        ],
    },
    "Placement Print": {"washing": None, "care": []},   # pore add korben
    "Denim":           {"washing": None, "care": []},   # pore add korben
}
CAD_TYPE_OPTIONS = list(CAD_TYPE_MAPPING.keys())


# Key = classification type (classification.get_classification_type() er return)
# Value = { PDF-er collection name : notun collection name }
COLLECTION_MAPPING = {
    "a": {  # baby girls outerwear
        "CUTE BEAR": "MODERN 1",
        "SUMMER CHERRY": "ROMANTIC 1",
        "AUTUMN": "ROMANTIC 2",
    },
    "d_girls": {  # baby girls essentials
        "FLOWER MOUSE": "MODERN 1",
        "LITTEL FOREST": "ROMANTIC 1",
    },
    "b": {  # baby boys outerwear
        "DOGS&FRIENDS": "MODERN 1",
        "EXPOLORE THE MOUNTINE": "MODERN 2",
        "SUMMER FUN": "MODERN 4",
        "COOL TRIP": "CLASSIC 1",
        "COLLEGE BEARS": "CLASSIC 1",
    },
    "d": {  # baby boys essentials
        "DOGS FRIENDS": "CLASSIC 1",
        "FOREST STORY": "MODERN 1",
        "LITTLE DREAMER": "MODERN 1",
        "X-MAS": "CLASSIC 2",
    },
    "yg": {  # younger girls outerwear
        "BFF’S CLUB": "COLLECTION_1",
        "LOVELY GIRL": "COLLECTION_2",
        "MEADOWLANDS": "COLLECTION_3",
        "EASTER ELEGANT": "COLLECTION_4",
        "HOT_COUNTRIES_Santorini": "COLLECTION_5",
        "READ_FRUITS": "COLLECTION_6",
        "SEA_SHELLL": "COLLECTION_7",
        "WILD_FOREST": "COLLECTION_7",
    },
    "og": {  # older girls outerwear
        "TRANSITIONAL LUMINOUS BLUME": "COLLECTION 1",
        "VALENTINE": "COLLECTION 2",
        "SOUVENIRE SNACK": "COLLECTION 3",
        "MY FAVOURITE THINGS": "COLLECTION 4",
        "CANDY": "COLLECTION 5",
        "SEASIDE": "COLLECTION 6",
        "LE SOLEI": "COLLECTION 7",
        "xxxxx": "COLLECTION 0",
    },
    "yb": {  # younger boys outerwear
        "FUNDAY CLUB": "COLLECTION_1",
        "DISCOVER DINO": "COLLECTION_2",
        "DOUBLE-TAKE": "COLLECTION_3",
        "EASTER ELEGANT": "COLLECTION_4",
        "SPORT": "COLLECTION_5",
        "MARITIME": "COLLECTION_6",
        "JUNGLE VIBES": "COLLECTION_7",
        "SURFING": "COLLECTION_8",
    },
    "ob": {  # older boys outerwear
        "REBEL RIDER": "COLLECTION 1",
        "SKATE EPIC": "COLLECTION 2",
        "GAMER MODE": "COLLECTION 3",
        "SPORT": "COLLECTION 4",
        "SURFING": "COLLECTION 5",
    },
    "l": {  # ladies outerwear
        "XXXXX_1": "COLLECTION_1",
        "XXXXX_2": "COLLECTION_2",
        "XXXXX_3": "COLLECTION_3",
        "XXXXX_4": "COLLECTION_4",
        "XXXXX_5": "COLLECTION_5",
    },
    "m": {  # mens outerwear
        "XXXXX_1": "COLLECTION_1",
        "XXXXX_2": "COLLECTION_2",
        "XXXXX_3": "COLLECTION_3",
        "XXXXX_4": "COLLECTION_4",
        "XXXXX_5": "COLLECTION_5",
    },
}
