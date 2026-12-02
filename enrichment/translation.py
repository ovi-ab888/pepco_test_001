# ================================================================
#  enrichment/translation.py
#  Multi-language product name (AL, ES, MK, etc) banano.
#
#  - format_product_translations(): "|EN| ... |AL| ... " string banay
#      * proti language-er shudhu PROTHOM okkhor capital (baki jemon ache)
#      * Sheet-er cell khali/NaN hole English name fallback hoy
#  - missing_translations(): kon kon language-er translation khali, tar list
# ================================================================
import pandas as pd

from enrichment.composition_care import build_language_composition

LANGUAGE_ORDER = [
    'AL', 'BG', 'BiH', 'CZ', 'DE', 'EE',
    'ES', 'GR', 'HR', 'HU', 'IT', 'LT',
    'LV', 'MK', 'PL', 'PT', 'RO', 'RS',
    'SI', 'SK', 'UA'
]

COUNTRY_SUFFIXES = {
    'BiH': " Sastav materijala na ušivenoj etiketi.",
    'RS': " Sastav materijala nalazi se na ušivenoj etiketi.",
    'UA': " Імпортер приймає претензії. Термін придатності – необмежений, якщо продукт використовується за призначенням (якщо на упаковці або продукті не вказано термін придатності). Умови зберігання – Зберігати в сухому місці при кімнатній температурі.",
}


def _is_valid(value):
    """True only for a non-empty string (NaN / None / numbers = not valid)."""
    return isinstance(value, str) and bool(value.strip())


def _cap_first(text):
    """Only the first letter becomes capital; the rest stays as it is."""
    text = str(text).strip()
    return text[:1].upper() + text[1:] if text else text


def missing_translations(translation_row):
    """Return the list of language codes whose translation cell is blank/NaN."""
    return [
        lang for lang in ['EN'] + LANGUAGE_ORDER
        if not _is_valid(translation_row.get(lang))
    ]


def format_product_translations(product_name, translation_row, composition_ctx=None):
    """Builds multilingual product description with material info."""
    formatted = []

    en_text = translation_row.get('EN')
    en_text = en_text if _is_valid(en_text) else str(product_name)
    en_text = _cap_first(en_text)
    formatted.append(f"|EN| {en_text}")

    # ES = ES / ES_CA (Catalan) jodi duitai thake
    es = translation_row.get('ES')
    es_ca = translation_row.get('ES_CA')
    if _is_valid(es) and _is_valid(es_ca):
        es_combined = f"{es.strip()} / {es_ca.strip()}"
    else:
        es_combined = es
    combined_lang = {'ES': es_combined}

    components_data = composition_ctx["components_data"] if composition_ctx else []

    for lang in LANGUAGE_ORDER:
        text = combined_lang[lang] if lang in combined_lang else translation_row.get(lang)

        # khali hole English name fallback
        if not _is_valid(text):
            text = en_text
        text = _cap_first(text)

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

        if lang in COUNTRY_SUFFIXES:
            if not text.endswith('.'):
                text += "."
            text += COUNTRY_SUFFIXES[lang]

        formatted.append(f"|{lang}| {text}")

    return " ".join(formatted)
