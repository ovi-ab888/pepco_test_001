# ================================================================
#  swingtag_csv/translation.py
#  Multi-language product name (AL, ES, MK, etc) banano.
#  (Ported as-is from SS27 translation.py — import path adjusted.)
# ================================================================
import pandas as pd

from enrichment.composition_care import build_language_composition

# Sheet-er shob language column (EN + ei order-e product_name-e boshe)
LANGUAGE_ORDER = [
    'AL', 'BG', 'BiH', 'CZ', 'DE', 'EE',
    'ES', 'GR', 'HR', 'HU', 'IT', 'LT',
    'LV', 'MK', 'PL', 'PT', 'RO', 'RS',
    'SI', 'SK', 'UA'
]


def _is_blank(value) -> bool:
    """None / NaN / khali / 'nan' text -> True.
    (Pandas Series.get(key, default): key thakle-o cell khali hole NaN dey, default na —
    tai .get-er default-er upor bhorsha kora jay na.)"""
    if value is None:
        return True
    try:
        if pd.isna(value):
            return True
    except (TypeError, ValueError):
        pass
    return str(value).strip().lower() in ("", "nan", "none")


def _text(row, key, fallback) -> str:
    """row[key] jodi bhora thake seta, nahole fallback (English product name)."""
    value = row.get(key)
    return str(fallback) if _is_blank(value) else str(value).strip()


def missing_translations(translation_row) -> list:
    """Google Sheet-er ei row-te kon kon language-er cell khali (UI warning-er jonno)."""
    return [lang for lang in ['EN'] + LANGUAGE_ORDER if _is_blank(translation_row.get(lang))]


def format_product_translations(product_name, translation_row, composition_ctx=None):
    """Builds multilingual product description with material info."""
    formatted = []

    country_suffixes = {
        'BiH': " Sastav materijala na ušivenoj etiketi.",
        'RS': " Sastav materijala nalazi se na ušivenoj etiketi.",
        'UA': " Імпортер приймає претензії. Термін придатності – необмежений, якщо продукт використовується за призначенням (якщо на упаковці або продукті не вказано термін придатності). Умови зберігання – Зберігати в сухому місці при кімнатній температурі.",
    }

    en_text = _text(translation_row, 'EN', product_name)
    formatted.append(f"|EN| {en_text}")

    es_text = _text(translation_row, 'ES', product_name)
    combined_lang = {
        'ES': (
            f"{es_text} / {_text(translation_row, 'ES_CA', '')}"
            if not _is_blank(translation_row.get('ES_CA'))
            else es_text
        )
    }

    language_order = LANGUAGE_ORDER

    components_data = composition_ctx["components_data"] if composition_ctx else []

    for lang in language_order:
        if lang in combined_lang:
            text = combined_lang[lang]
        else:
            text = _text(translation_row, lang, product_name)   # khali hole English naam (NaN / crash noy)

        if components_data and lang in ['AL', 'MK']:
            comp_text = build_language_composition(
                components_data,
                composition_ctx["materials_df"],
                composition_ctx["comp_translations_df"],
                lang,
                composition_ctx["use_advanced_mode"],
            )
            if comp_text:
                text = f"{text}: {comp_text}"

        if lang in country_suffixes:
            if not text.endswith('.'):
                text += "."
            text += country_suffixes[lang]

        formatted.append(f"|{lang}| {text}")

    return " ".join(formatted)
