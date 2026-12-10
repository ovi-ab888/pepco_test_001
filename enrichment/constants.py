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
        "washing": "9",
        "care": [
            "Wash before use",
            "WASH SEPARATELY WITH SIMILAR COLOURS",
            "Wash and iron inside-out",
            "Appearance of fabric improves after ironing",
        ],
    },
    "Solid Denim Garments": {
        "washing": "9",
        "care": [
            "Wash before use",
            "WASH SEPARATELY WITH SIMILAR COLOURS",
            "Wash and iron inside-out",
            "Appearance of fabric improves after ironing",
            "TO AVOID PERMANENT COLOUR TRANSFER , AVOID CONTACT WITH LIGHT COLOURED FABRICS AND UPHOLSTERY",
        ],
    },
    "Placement Print and Embroidery Garments": {
        "washing": "9",
        "care": [
            "Wash before use",
            "WASH SEPARATELY WITH SIMILAR COLOURS",
            "Wash and iron inside-out",
            "Do not iron on print and applications",
            "Appearance of fabric improves after ironing",
        ],
    },
    "AOP Garments": {
        "washing": "9",
        "care": [
            "Wash before use",
            "WASH SEPARATELY WITH SIMILAR COLOURS",
            "Wash and iron inside-out",
            "Appearance of fabric improves after ironing",
        ],
    },
    "AOP Placement Print Garments": {
        "washing": "4",
        "care": [
            "Wash before use",
            "WASH SEPARATELY WITH SIMILAR COLOURS",
            "Wash and iron inside-out",
            "Do not iron on print and applications",
            "Appearance of fabric improves after ironing",
        ],

        },
    "Glitter, Sequins, Beads, Pearls, Decorative Garments": {
        "washing": "2",
        "care": [
            "Wash before use",
            "WASH SEPARATELY WITH SIMILAR COLOURS",
            "Wash and iron inside-out",
            "Do not iron on print and applications",
            "Appearance of fabric improves after ironing",
        ],
    },
    "Muslin Garments": {
        "washing": "16",
        "care": [
            "Wash before use",
            "WASH SEPARATELY WITH SIMILAR COLOURS",
            "Wash and iron inside-out",
        ],
    },
}
CAD_TYPE_OPTIONS = list(CAD_TYPE_MAPPING.keys())


# Key = classification type (classification.get_classification_type() er return)
# Value = { PDF-er collection name : notun collection name }
COLLECTION_MAPPING = {
    "a": {  # baby girls outerwear
        "XXXXX": "MODERN 1",
        "XXXXXX": "ROMANTIC 1",
        "XXXXX": "ROMANTIC 2",
    },
    "d_girls": {  # baby girls essentials
        "XXXXX": "MODERN 1",
        "XXXXX": "ROMANTIC 1",
    },
    "b": {  # baby boys outerwear
        "XXXXX": "MODERN 1",
        "XXXXX": "MODERN 2",
        "XXXXX": "MODERN 4",
        "XXXXX": "CLASSIC 1",
        "XXXXX": "CLASSIC 1",
    },
    "d": {  # baby boys essentials
        "DOGS FRIENDS": "CLASSIC 1",
        "FOREST STORY": "MODERN 1",
        "LITTLE DREAMER": "MODERN 1",
        "X-MAS": "CLASSIC 2",
    },
    "yg": {  # younger girls outerwear
        "XXXXX": "COLLECTION_1",
        "XXXXX": "COLLECTION_2",
        "XXXXX": "COLLECTION_3",
        "XXXXX": "COLLECTION_4",
        "XXXXX": "COLLECTION_5",
        "XXXXX": "COLLECTION_6",
        "XXXXX": "COLLECTION_7",
        "XXXXX": "COLLECTION_7",
    },
    "og": {  # older girls outerwear
        "XXXXX": "COLLECTION 1",
        "XXXXX": "COLLECTION 2",
        "XXXXX": "COLLECTION 3",
        "XXXXX": "COLLECTION 4",
        "CANDY": "COLLECTION 5",
        "XXXXX": "COLLECTION 6",
        "XXXXX": "COLLECTION 7",
        "xxxxx": "COLLECTION 0",
    },
    "yb": {  # younger boys outerwear
        "XXXXX": "COLLECTION_1",
        "XXXXX": "COLLECTION_2",
        "XXXXX": "COLLECTION_3",
        "XXXXX": "COLLECTION_4",
        "XXXXX": "COLLECTION_5",
        "XXXXX": "COLLECTION_6",
        "XXXXX": "COLLECTION_7",
        "XXXXX": "COLLECTION_8",
    },
    "ob": {  # older boys outerwear
        "XXXXX": "COLLECTION 1",
        "XXXXX": "COLLECTION 2",
        "XXXXX": "COLLECTION 3",
        "XXXXX": "COLLECTION 4",
        "XXXXX": "COLLECTION 5",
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
