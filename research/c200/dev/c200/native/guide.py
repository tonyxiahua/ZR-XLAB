"""Exact UI labels for OCR, from Nikon ZR setup chapters (09-06).

Keys identify guide editions. They do not enumerate firmware languages or
grant permission to change any setting. Values are Tesseract model, native
language name, language row (not listed in the Japanese edition), version row.
Source per edition: https://onlinemanual.nikonimglib.com/zr/{edition}/09-06.html
"""

import re
import unicodedata
from itertools import pairwise

TITLES = {
    "ar": ("ara", "عربي", "اللغة (Language)", "نسخة البرنامج الثابت"),
    "bg": ("bul", "Български", "Език", "Версия на фърмуера"),
    "cs": ("ces", "Čeština", "Jazyk", "Verze firmwaru"),
    "da": ("dan", "Dansk", "Sprog", "Firmwareversion"),
    "de": ("deu", "Deutsch", "Sprache (Language)", "Firmware-Version"),
    "el": ("ell", "Ελληνικά", "Γλώσσα", "Έκδοση υλικολογισμικού"),
    "en": ("eng", "English", "Language", "Firmware version"),
    "es": ("spa", "Español", "Idioma (Language)", "Versión del firmware"),
    "et": ("est", "Eesti", "Keel", "Püsivara versioon"),
    "fi": ("fin", "Suomi", "Kieli", "Laiteohjelmistoversio"),
    "fr": ("fra", "Français", "Langue (Language)", "Version du firmware"),
    "hu": ("hun", "Magyar", "Nyelv", "Firmware verzió"),
    "id": ("ind", "Indonesia", "Bahasa (Language)", "Versi firmware"),
    "it": ("ita", "Italiano", "Lingua", "Versione del firmware"),
    "ja": ("jpn", "日本語", None, "ファームウェアバージョン"),
    "kk": ("kaz", "Қазақ", "Тіл", "Микробағдарлама нұсқасы"),
    "ko": ("kor", "한글", "언어(Language)", "펌웨어 버전 정보"),
    "lt": ("lit", "Lietuvių", "Kalba", "Programinės įrangos versija"),
    "lv": ("lav", "Latviski", "Valoda", "Programmatūras versija"),
    "nl": ("nld", "Nederlands", "Taal", "Firmwareversie"),
    "no": ("nor", "Norsk", "Språk", "Fastvareversjon"),
    "pl": ("pol", "Polski", "Język", "Wersja oprogramowania sprzętowego"),
    "pt": ("por", "Português", "Linguagem", "Versão do firmware"),
    "ro": ("ron", "Română", "Limbă", "Versiune firmware"),
    "ru": ("rus", "Русский", "Язык", "Версия прошивки"),
    "sk": ("slk", "Slovenčina", "Jazyk", "Verzia firmvéru"),
    "sl": ("slv", "Slovenščina", "Jezik", "Različica vdelane programske opreme"),
    "sr": ("srp", "Српски", "Језик", "Верзија фирмвера"),
    "sv": ("swe", "Svenska", "Språk", "Firmware-version"),
    "tr": ("tur", "Türkçe", "Dil", "Yazılım sürümü"),
    "zh-cn-prc": ("chi_sim", "简体中文", "语言(Language)", "固件版本"),
    "zh-cn": ("chi_sim", "简体中文", "语言(Language)", "固件版本"),
    "zh-tw": ("chi_tra", "繁體中文", "語言(Language)", "韌體版本"),
}


def normalize(text):
    value = unicodedata.normalize("NFKC", text).casefold()
    return re.sub(r"[\s\u200e\u200f\u202a-\u202e]+", "", value).strip("»>‹›✕·•|")


OCR = {
    k: model if model == "eng" else model + "+eng" for k, (model, *_) in TITLES.items()
}
VERSIONS = frozenset(normalize(row[3]) for row in TITLES.values())
LANGUAGE = frozenset(normalize(row[2]) for row in TITLES.values() if row[2]) | {
    "language(言語)",
    "言語(language)",
    "言語",
    "(language)اللغة",  # Mixed Arabic/English title in visual order.
    "语言",
    "語言",
}
# The two simplified Chinese manuals do not prove two device menu options.
ENDONYMS = {
    normalize(row[1]): ("zh-cn" if code == "zh-cn-prc" else code)
    for code, row in TITLES.items()
}
ENDONYMS.update(
    {
        "中文(简体)": "zh-cn",
        "中文(繁體)": "zh-tw",
        "한국어": "ko",
        "العربية": "ar",
        "bahasaindonesia": "id",
        "қазақтілі": "kk",
    }
)


def candidates(tsv):
    """Use a title and separate full lines in one local OCR pass only.

    Never treat an ordinary setup row and its current setting as a list.
    Only report candidate codes. Do not keep unrecognized text or pixels.
    """
    return _from_rows(box_rows(tsv))


def box_rows(tsv):
    rows = {}
    for item in tsv.splitlines():
        parts = item.split("\t", 11)
        if len(parts) != 12 or parts[0] != "5" or not parts[11].strip():
            continue
        x, y, w, h = map(int, parts[6:10])
        if not (
            x >= 0 and y >= 0 and w > 0 and h > 0 and x + w <= 1280 and y + h <= 800
        ):
            return []
        rows.setdefault(tuple(parts[1:5]), []).append(
            (x, y + h / 2, float(parts[10]), parts[11])
        )
    return list(rows.values())


def vision_candidates(words):
    """Vision already supplies complete lines. Do not mix passes or engines."""
    rows = []
    for w in words:
        if not 0 <= w["x"] < 1280 or not 0 <= w["y"] < 800:
            return []
        rows.append([(w["x"], w["y"], 100 * w["confidence"], w["text"])])
    return _from_rows(rows)


def grid(rows, *, title=True):
    """Physical rows in a single full-screen pass. None retains an unread slot."""
    if not 3 <= len(rows) <= 8:
        return ()
    slots = {}
    for tokens in rows:
        high, low = min(t[1] for t in tokens), max(t[1] for t in tokens)
        if low - high > 30:
            return ()
        confident = all(60 <= t[2] <= 100 for t in tokens)
        name = normalize(" ".join(t[3] for t in tokens))
        if low < 96:
            if title and (not confident or name not in LANGUAGE):
                return ()
            index = -1
        else:
            index = round((high - 144) / 96)
            center = 144 + 96 * index
            if not 0 <= index <= 6 or high < center - 36 or low > center + 36:
                return ()
        if index in slots:
            return ()
        slots[index] = ENDONYMS.get(name) if confident else None
    if set(slots) != set(range(-1, len(rows) - 1)):
        return ()
    return tuple(slots[i] for i in range(len(rows) - 1))


def _from_rows(rows):
    titles = 0
    found = []
    for tokens in rows:
        if not all(60 <= t[2] <= 100 for t in tokens):
            continue
        word = normalize(" ".join(t[3] for t in tokens))
        high, low = min(t[1] for t in tokens), max(t[1] for t in tokens)
        if low - high > 30:
            continue
        if low < 96 and word in LANGUAGE:
            titles += 1
        elif 96 <= high and low < 775 and word in ENDONYMS:
            found.append((high, ENDONYMS[word]))
    if titles != 1 or len(found) < 2 or len({name for _, name in found}) != len(found):
        return []
    found.sort()
    if any(b[0] - a[0] < 40 for a, b in pairwise(found)):
        return []
    return sorted({name for _, name in found})
