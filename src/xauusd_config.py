#!/usr/bin/env python3
"""
Hard Astrological, Elemental & Geomantic Entity Locks for Spot Gold (`XAUUSD-FUSION-SIGNAL`).

STRICT ARCHITECTURAL INVARIANTS:
- `DEG1_GOLD = 107`   -> `17° CANCER` (`WATER` — Cold & Moist — Intrinsic Gold Pole)
- `DEG2_XAUUSD = 147` -> `27° LEO`    (`FIRE`  — Hot & Dry   — Pair Volatility / Regulus Pole)
- `HOME_XAU_DEG = 77` -> `17° GEMINI` (`AIR`   — Hot & Moist — HOME Team = Bulls / UP Candle: Close > Open)
- `AWAY_USD_DEG = 70` -> `10° GEMINI` (`AIR`   — Hot & Moist — AWAY Team = Bears / DOWN Candle: Close < Open)
"""
from __future__ import annotations

import datetime
import math
import re
from typing import Any, Final

# ---------------------------------------------------------------------------
# 1. HARD ASTROLOGICAL & ENTITY LOCKS
# ---------------------------------------------------------------------------
DEG1_GOLD: Final[int] = 107     # 17° CANCER (WATER — Cold & Moist — Intrinsic Gold Pole)
DEG2_XAUUSD: Final[int] = 147   # 27° LEO    (FIRE  — Hot & Dry   — Pair Volatility / Regulus Pole)
HOME_XAU_DEG: Final[int] = 77   # 17° GEMINI (AIR   — Hot & Moist — HOME Team = Bulls / UP: Close > Open)
AWAY_USD_DEG: Final[int] = 70   # 10° GEMINI (AIR   — Hot & Moist — AWAY Team = Bears / DOWN: Close < Open)

HOME_TEAM: Final[str] = "XAU"
AWAY_TEAM: Final[str] = "USD"

ZODIAC_SIGNS_12: Final[tuple[str, ...]] = (
    "ARIES", "TAURUS", "GEMINI", "CANCER", "LEO", "VIRGO",
    "LIBRA", "SCORPIO", "SAGITTARIUS", "CAPRICORN", "AQUARIUS", "PISCES",
)

SIGN_ELEMENTS: Final[dict[str, str]] = {
    "ARIES": "FIRE", "LEO": "FIRE", "SAGITTARIUS": "FIRE",
    "TAURUS": "EARTH", "VIRGO": "EARTH", "CAPRICORN": "EARTH",
    "GEMINI": "AIR", "LIBRA": "AIR", "AQUARIUS": "AIR",
    "CANCER": "WATER", "SCORPIO": "WATER", "PISCES": "WATER",
}

ELEMENT_ORDER: Final[tuple[str, str, str, str]] = ("FIRE", "AIR", "WATER", "EARTH")
ELEMENT_INDEX: Final[dict[str, int]] = {"FIRE": 0, "AIR": 1, "WATER": 2, "EARTH": 3}

ELEMENT_QUALITIES: Final[dict[str, tuple[str, str]]] = {
    "Fire": ("HOT", "DRY"),
    "Earth": ("COLD", "DRY"),
    "Air": ("HOT", "MOIST"),
    "Water": ("COLD", "MOIST"),
    "FIRE": ("HOT", "DRY"),
    "EARTH": ("COLD", "DRY"),
    "AIR": ("HOT", "MOIST"),
    "WATER": ("COLD", "MOIST"),
}

ELEMENT_VECTORS: Final[dict[str, tuple[int, int]]] = {
    "Fire": (1, -1), "FIRE": (1, -1),
    "Earth": (-1, -1), "EARTH": (-1, -1),
    "Air": (1, 1), "AIR": (1, 1),
    "Water": (-1, 1), "WATER": (-1, 1),
}


def zodiac_from_deg(deg: int | float) -> tuple[str, str, int]:
    """Convert ecliptic longitude [0..360) to ('17° CANCER', 'WATER', sign_index_0)."""
    d = int(math.floor(float(deg))) % 360
    house_idx = d // 30
    within_deg = d % 30
    sign = ZODIAC_SIGNS_12[house_idx]
    return f"{within_deg}° {sign}", SIGN_ELEMENTS[sign], house_idx


def price_to_deg(price: float, mode: str = "floor") -> int:
    """Convert XAUUSD dollar price to [0..359] degree (`floor` = int(math.floor(P)) % 360, `round` = round(P) % 360)."""
    if mode == "round":
        return int(round(float(price))) % 360
    return int(math.floor(float(price))) % 360


# Compile-time assertions on foundational entity locks
assert zodiac_from_deg(DEG1_GOLD) == ("17° CANCER", "WATER", 3)
assert zodiac_from_deg(DEG2_XAUUSD) == ("27° LEO", "FIRE", 4)
assert zodiac_from_deg(HOME_XAU_DEG) == ("17° GEMINI", "AIR", 2)
assert zodiac_from_deg(AWAY_USD_DEG) == ("10° GEMINI", "AIR", 2)
assert price_to_deg(3583.45, "floor") == 343 and zodiac_from_deg(343) == ("13° PISCES", "WATER", 11)

# ---------------------------------------------------------------------------
# 2. GEOMANTIC & ELEMENTAL HELPER CONSTANTS (PORTED VERBATIM)
# ---------------------------------------------------------------------------
WEEKDAY_NUM: Final[dict[str, int]] = {
    "Monday": 9,
    "Tuesday": 5,
    "Wednesday": 8,
    "Thursday": 4,
    "Friday": 7,
    "Saturday": 6,
    "Sunday": 3,
}

DAY_CODE_MAP: Final[dict[str, str]] = {
    "SUNDAY": "0011",
    "MONDAY": "1111",
    "TUESDAY": "1101",
    "WEDNESDAY": "0110",
    "THURSDAY": "0101",
    "FRIDAY": "1011",
    "SATURDAY": "0001",
}


def _to_date(dt: datetime.date | datetime.datetime | str) -> datetime.date:
    if isinstance(dt, datetime.datetime):
        return dt.date()
    if isinstance(dt, datetime.date):
        return dt
    y, m, d = map(int, str(dt)[:10].split("-"))
    return datetime.date(y, m, d)


def digital_sum(dt: datetime.date | datetime.datetime | str) -> int:
    """Sum of digits of YYYYMMDD."""
    d = _to_date(dt)
    return sum(int(ch) for ch in f"{d.year:04d}{d.month:02d}{d.day:02d}")


def compute_f_helper(dt: datetime.date | datetime.datetime | str) -> int:
    """f_helper = WEEKDAY_NUM[weekday] + digital_sum(YYYYMMDD)."""
    d = _to_date(dt)
    wd = d.strftime("%A")
    return WEEKDAY_NUM[wd] + digital_sum(d)


def daily_shifted_degrees(dt: datetime.date | datetime.datetime | str) -> dict[str, int]:
    """Daily shifted label degrees F1, F2, F3_HOME, F3_AWAY."""
    fh = compute_f_helper(dt)
    return {
        "f_helper": fh,
        "F1": DEG1_GOLD + fh,
        "F2": DEG2_XAUUSD + fh,
        "F3_HOME": HOME_XAU_DEG + fh,
        "F3_AWAY": AWAY_USD_DEG + fh,
    }


def mod_arcanum(n: int | float) -> int:
    """22-Arcana cyclic reduction: ((int(n) - 1) % 22) + 1."""
    return ((int(n) - 1) % 22) + 1


ARCANUM_22_MAP: Final[dict[int, str]] = {
    1: "Scorpio-Water",
    2: "Leo-Fire",
    3: "Gemini-Air",
    4: "Aries-Fire",
    5: "Gemini-Air",
    6: "Gemini-Air",
    7: "Capricorn-Earth",
    8: "Libra-Air",
    9: "Capricorn-Earth",
    10: "Gemini-Air",
    11: "Taurus-Earth",
    12: "Cancer-Water",
    13: "Gemini-Air",
    14: "Leo-Fire",
    15: "Aries-Fire",
    16: "Gemini-Air",
    17: "Taurus-Earth",
    18: "Scorpio-Water",
    19: "Capricorn-Earth",
    20: "Leo-Fire",
    21: "Aquarius-Air",
    22: "Virgo-Earth",
}

ZOD_MAP: Final[dict[int, tuple[str, str, str]]] = {}
ARC_HC: Final[list[int]] = [0] * 23
ARC_MD: Final[list[int]] = [0] * 23
ARC_ELEMENT_IDX: Final[dict[int, int]] = {}

for _arc_idx, _arc_str in ARCANUM_22_MAP.items():
    _sign_part, _elem_part = _arc_str.split("-")
    _hc_q, _md_q = ELEMENT_QUALITIES[_elem_part]
    ZOD_MAP[_arc_idx] = (f"{_sign_part} - [{_elem_part}]", _hc_q, _md_q)
    ARC_HC[_arc_idx] = _arc_idx if _hc_q == "HOT" else -_arc_idx
    ARC_MD[_arc_idx] = _arc_idx if _md_q == "MOIST" else -_arc_idx
    ARC_ELEMENT_IDX[_arc_idx] = ELEMENT_INDEX[_elem_part.upper()]

# ---------------------------------------------------------------------------
# 3. 36 CHALDEAN DECANS (1..36) & RULERS
# ---------------------------------------------------------------------------
CHALDEAN_RULERS: Final[list[str]] = [
    "Mars", "Sun", "Venus", "Mercury", "Moon", "Saturn", "Jupiter",
]

RULER_ELEMENT: Final[dict[str, str]] = {
    "Mars": "Fire",
    "Sun": "Fire",
    "Venus": "Water",
    "Mercury": "Earth",
    "Moon": "Water",
    "Saturn": "Earth",
    "Jupiter": "Air",
}

_SIGNS_36_META: Final[list[tuple[str, str, str, str]]] = [
    ("Aries", "Fire", "Cardinal", "Wands"),
    ("Taurus", "Earth", "Fixed", "Pentacles"),
    ("Gemini", "Air", "Mutable", "Swords"),
    ("Cancer", "Water", "Cardinal", "Cups"),
    ("Leo", "Fire", "Fixed", "Wands"),
    ("Virgo", "Earth", "Mutable", "Pentacles"),
    ("Libra", "Air", "Cardinal", "Swords"),
    ("Scorpio", "Water", "Fixed", "Cups"),
    ("Sagittarius", "Fire", "Mutable", "Wands"),
    ("Capricorn", "Earth", "Cardinal", "Pentacles"),
    ("Aquarius", "Air", "Fixed", "Swords"),
    ("Pisces", "Water", "Mutable", "Cups"),
]


def deg_to_decan36(deg: int | float) -> int:
    """Map ecliptic degree [0..360) to Chaldean Decan 1..36."""
    return int((float(deg) % 360.0) // 10.0) + 1


def decan36_info(d: int) -> dict[str, Any]:
    """Return full Chaldean Decan metadata for d in 1..36."""
    d_norm = ((int(d) - 1) % 36) + 1
    si, face = (d_norm - 1) // 3, ((d_norm - 1) % 3) + 1
    sign, sign_el, modality, suit = _SIGNS_36_META[si]
    card_num = (1 if modality == "Cardinal" else (4 if modality == "Fixed" else 7)) + face
    ruler = CHALDEAN_RULERS[(d_norm - 1) % 7]
    ruler_el = RULER_ELEMENT[ruler]
    s_hc, s_md = ELEMENT_VECTORS[sign_el]
    r_hc, r_md = ELEMENT_VECTORS[ruler_el]
    return {
        "decan": d_norm,
        "sign": sign,
        "face": face,
        "label": f"{sign} D{face}",
        "sign_element": sign_el.upper(),
        "modality": modality,
        "suit": suit,
        "card_num": card_num,
        "ruler": ruler,
        "ruler_element": ruler_el.upper(),
        "qdec_hc": d_norm * s_hc,
        "qdec_md": d_norm * s_md,
        "gd_hc": card_num * s_hc,
        "gd_md": card_num * s_md,
        "rul_hc": card_num * r_hc,
        "rul_md": card_num * r_md,
    }


DECAN_36_TABLE: Final[dict[int, tuple]] = {}
for _d in range(1, 37):
    _info = decan36_info(_d)
    DECAN_36_TABLE[_d] = (
        _d,
        _info["qdec_hc"], _info["qdec_md"],
        _info["gd_hc"], _info["gd_md"],
        _info["rul_hc"], _info["rul_md"],
        _info["label"],
        _info["sign_element"],
        _info["ruler"],
        _info["ruler_element"],
    )

# ---------------------------------------------------------------------------
# 4. 24-ASPECT SWISS EPHEMERIS HARMONIC TABLE
# ---------------------------------------------------------------------------
ASPECTS_24: Final[list[tuple[str, float, float]]] = [
    ("\u2609", 0.0,        9.0),   # Conjunction
    ("\u260D", 180.0,      9.0),   # Opposition
    ("\u25B3", 120.0,      9.0),   # Trine
    ("\u25A1", 90.0,       9.0),   # Square
    ("\u2217", 60.0,       6.0),   # Sextile
    ("\u26BB", 150.0,      3.0),   # Quincunx
    ("\u26BA", 30.0,       2.0),   # Semisextile
    ("\u2220", 45.0,       2.5),   # Semisquare
    ("\u26BC", 135.0,      2.5),   # Sesquisquare
    ("Q",      72.0,       2.5),   # Quintile
    ("bQ",     144.0,      2.5),   # Biquintile
    ("D",      36.0,       2.0),   # Decile
    ("D3",     108.0,      2.0),   # Tredecile
    ("S",      51.428571,  2.0),   # Septile
    ("S2",     102.857143, 2.0),   # Biseptile
    ("S3",     154.285714, 2.0),   # Triseptile
    ("N",      40.0,       2.0),   # Novile
    ("N2",     80.0,       2.0),   # Binovile
    ("N4",     160.0,      2.0),   # Quadnovile
    ("U",      32.727273,  2.0),   # Undecile
    ("U2",     65.454545,  2.0),   # Biundecile
    ("U3",     98.181818,  2.0),   # Triundecile
    ("U4",     130.909091, 2.0),   # Quadundecile
    ("U5",     163.636363, 2.0),   # Quinundecile
]

SUN_MOON_BODIES: Final[set[str]] = {"Sun", "Moon"}

ASPECT_DEG_MAP: Final[dict[str, int]] = {
    "\u2609": 0,
    "\u260D": 180,
    "\u25B3": 120,
    "\u25A1": 90,
    "\u2217": 60,
    "\u26BB": 150,
    "\u26BA": 30,
    "\u2220": 45,
    "\u26BC": 135,
    "Q": 72,
    "bQ": 144,
    "BQ": 144,
    "D": 36,
    "D3": 108,
    "S": 51,
    "S2": 103,
    "S3": 154,
    "N": 40,
    "N2": 80,
    "N4": 160,
    "U": 33,
    "U2": 65,
    "U3": 98,
    "U4": 131,
    "U5": 164,
}

# Harmonic polarity weights of the 24 aspects (+ = benefic/constructive, - = hard/tensional)
ASPECT_HARMONIC_WEIGHT: Final[dict[str, float]] = {
    "\u2609": +1.25,  # 0° Conjunction
    "\u25B3": +1.35,  # 120° Trine
    "\u2217": +1.00,  # 60° Sextile
    "Q":      +0.75,  # 72° Quintile
    "bQ":     +0.75,  # 144° Biquintile
    "D":      +0.45,  # 36° Decile
    "D3":     +0.45,  # 108° Tredecile
    "N":      +0.40,  # 40° Novile
    "N2":     +0.35,  # 80° Binovile
    "N4":     +0.30,  # 160° Quadnovile
    "\u26BA": +0.25,  # 30° Semisextile
    "\u260D": -1.30,  # 180° Opposition
    "\u25A1": -1.25,  # 90° Square
    "\u2220": -0.80,  # 45° Semisquare
    "\u26BC": -0.80,  # 135° Sesquisquare
    "\u26BB": -0.65,  # 150° Quincunx
    "S":      -0.25,  # 51.43° Septile
    "S2":     -0.25,
    "S3":     -0.25,
    "U":      +0.20,
    "U2":     +0.20,
    "U3":     +0.20,
    "U4":     +0.20,
    "U5":     +0.20,
}


def best_aspect(label_deg: float, planet_deg: float, planet_name: str = "") -> tuple[str | None, float]:
    """
    Find tightest matching aspect among the 24 aspects (+1.0° orb bonus for Sun/Moon).
    Returns (symbol_or_None, exactness_0_to_1).
    """
    orb_bonus = 1.0 if planet_name in SUN_MOON_BODIES else 0.0
    diff = abs((float(label_deg) % 360.0) - (float(planet_deg) % 360.0))
    if diff > 180.0:
        diff = 360.0 - diff
    best_sym: str | None = None
    best_d: float | None = None
    best_max_orb: float = 1.0
    for sym, ang, orb in ASPECTS_24:
        max_orb = orb + orb_bonus
        d = abs(diff - ang)
        if d <= max_orb:
            if best_d is None or d < best_d:
                best_d = d
                best_sym = sym
                best_max_orb = max_orb
    if best_sym is None or best_d is None:
        return None, 0.0
    exactness = max(0.05, 1.0 - (best_d / max(0.1, best_max_orb)))
    return best_sym, exactness


def zod_aspect_deg(aspect: Any) -> int | str:
    """Convert aspect symbol to canonical integer degree value (v82 exact mapping)."""
    if aspect is None or aspect == "":
        return ""
    raw = str(aspect).strip()
    if raw in ASPECT_DEG_MAP:
        return ASPECT_DEG_MAP[raw]
    code = re.sub(r"\s", "", raw.upper())
    if code in ASPECT_DEG_MAP:
        return ASPECT_DEG_MAP[code]
    return ""


# ---------------------------------------------------------------------------
# 5. 16 CLASSICAL GEOMANTIC FIGURES & 4-BIT PARITY MAPS
# ---------------------------------------------------------------------------
GEO_BITS_4: Final[dict[int, tuple[int, int, int, int]]] = {
    i: ((i >> 3) & 1, (i >> 2) & 1, (i >> 1) & 1, i & 1) for i in range(16)
}

GEOMANCY_FIGURES: Final[dict[str, str]] = {
    "0000": "Populus",
    "0001": "Tristitia",
    "0010": "Rubeus",
    "0011": "Fortuna_Major",
    "0100": "Albus",
    "0101": "Acquisitio",
    "0110": "Conjunctio",
    "0111": "Caput_Draconis",
    "1000": "Laetitia",
    "1001": "Carcer",
    "1010": "Amissio",
    "1011": "Puer",
    "1100": "Fortuna_Minor",
    "1101": "Puella",
    "1110": "Cauda_Draconis",
    "1111": "Via",
}

BULLISH_FIGURES: Final[set[str]] = {"Albus", "Acquisitio", "Laetitia", "Fortuna_Major"}
BEARISH_FIGURES: Final[set[str]] = {"Conjunctio", "Amissio", "Tristitia", "Cauda_Draconis", "Carcer"}

# ---------------------------------------------------------------------------
# 5B. v5.3.0 SCALE-INVARIANT S2R2-RAML & PURE-POLE V82_V3_QUALITY ENGINE
# ---------------------------------------------------------------------------
# 4-bit code order: (Fire, Air, Water, Earth) -> (Name_EN, Name_FA, GEO_SCORE = move * strength)
VBA_GEO_DATA: Final[dict[str, tuple[str, str, int]]] = {
    "0000": ("Populus",         "جماعت (Populus)",               0),
    "1000": ("Laetitia",        "حمره/فرح (Laetitia)",          +3),
    "0100": ("Rubeus",          "حمره (Rubeus)",                -3),
    "1100": ("Fortuna Minor",   "نصرت خارجه (Fortuna Minor)",   +1),
    "0010": ("Albus",           "بیاض (Albus)",                 +1),
    "1010": ("Amissio",         "قبض خارج (Amissio)",           -3),
    "0110": ("Conjunctio",      "اجتماع (Conjunctio)",           0),
    "1110": ("Cauda Draconis",  "ذنب (Cauda Draconis)",         -2),
    "0001": ("Tristitia",       "انکیس (Tristitia)",            -3),
    "1001": ("Carcer",          "عقله (Carcer)",                -2),
    "0101": ("Acquisitio",      "قبض داخل (Acquisitio)",        +3),
    "1101": ("Puer",            "نقی‌الخد (Puer)",              +2),
    "0011": ("Fortuna Major",   "نصرت داخله (Fortuna Major)",   +3),
    "1011": ("Puella",          "جودله (Puella)",               +1),
    "0111": ("Caput Draconis",  "رأس (Caput Draconis)",         +2),
    "1111": ("Via",             "طریق (Via)",                    0),
}

SIGN_RULER_ELEM: Final[dict[str, str]] = {
    "Aries": "FIRE",
    "Taurus": "WATER",
    "Gemini": "EARTH",
    "Cancer": "WATER",
    "Leo": "FIRE",
    "Virgo": "EARTH",
    "Libra": "WATER",
    "Scorpio": "FIRE",
    "Sagittarius": "AIR",
    "Capricorn": "EARTH",
    "Aquarius": "EARTH",
    "Pisces": "AIR",
}

V82_ARCANUM_3ELEM_MAP: Final[dict[int, tuple[str, str, str]]] = {
    _k: (_v.split("-")[1].upper(), SIGN_RULER_ELEM[_v.split("-")[0]], _v.split("-")[1].upper())
    for _k, _v in ARCANUM_22_MAP.items()
}

# Classical VBA Tarot 22-Arcana 3-Element Table `GetElementArray(1..22)` (`SrcB2_VBA_GD_Fix :: V2_AVG`)
VBA_GET_ELEMENT_ARRAY_GD: Final[dict[int, tuple[str, str, str]]] = {
    1:  ("AIR",   "AIR",   "EARTH"),
    2:  ("WATER", "WATER", "AIR"),
    3:  ("EARTH", "AIR",   "WATER"),
    4:  ("FIRE",  "FIRE",  "FIRE"),
    5:  ("EARTH", "EARTH", "WATER"),
    6:  ("AIR",   "AIR",   "EARTH"),
    7:  ("WATER", "WATER", "WATER"),
    8:  ("FIRE",  "FIRE",  "FIRE"),
    9:  ("EARTH", "EARTH", "AIR"),
    10: ("FIRE",  "AIR",   "WATER"),
    11: ("AIR",   "EARTH", "WATER"),
    12: ("WATER", "WATER", "WATER"),
    13: ("WATER", "WATER", "FIRE"),
    14: ("FIRE",  "FIRE",  "AIR"),
    15: ("EARTH", "EARTH", "EARTH"),
    16: ("FIRE",  "FIRE",  "EARTH"),
    17: ("AIR",   "AIR",   "EARTH"),
    18: ("WATER", "WATER", "AIR"),
    19: ("FIRE",  "FIRE",  "FIRE"),
    20: ("FIRE",  "FIRE",  "WATER"),
    21: ("EARTH", "EARTH", "AIR"),
    22: ("AIR",   "AIR",   "AIR"),
}

VBA_WEEKDAY_PLANET_ELEM: Final[dict[str, tuple[int, int, int, int]]] = {
    "MONDAY":    (0, 0, 2, 0),
    "TUESDAY":   (2, 0, 0, 0),
    "WEDNESDAY": (0, 1, 0, 1),
    "THURSDAY":  (1, 1, 0, 0),
    "FRIDAY":    (0, 0, 1, 1),
    "SATURDAY":  (0, 0, 0, 2),
    "SUNDAY":    (2, 0, 0, 0),
}


def compute_s2r2_relative_degree(entry_open: float, s2_level: float, r2_level: float) -> int:
    """
    Scale-invariant relative degree of `entry_open` inside the daily `[S2, R2]` 8v8 channel:
      `deg_s2r2 = floor(clip((open - S2) / max(0.01, R2 - S2), 0.0, 0.9999) * 360.0)` in `0..359`.
    """
    span = max(0.01, float(r2_level) - float(s2_level))
    pos = min(0.9999, max(0.0, (float(entry_open) - float(s2_level)) / span))
    return int(math.floor(pos * 360.0))


def _build_v82_degree_elem_vec(deg: int, f_helper: int) -> tuple[int, int, int, int]:
    d = int(deg) % 360
    p = d + int(f_helper)
    arc = mod_arcanum(p)
    out = [0, 0, 0, 0]
    for el in V82_ARCANUM_3ELEM_MAP[arc]:
        out[ELEMENT_INDEX[el]] += 1
    out[ELEMENT_INDEX[zodiac_from_deg(d)[1]]] += 1
    out[ELEMENT_INDEX[zodiac_from_deg(p)[1]]] += 1
    return (out[0], out[1], out[2], out[3])


def _build_gd_degree_elem_vec(deg: int, f_helper: int) -> tuple[int, int, int, int]:
    d = int(deg) % 360
    p = d + int(f_helper)
    arc = mod_arcanum(p)
    out = [0, 0, 0, 0]
    for el in VBA_GET_ELEMENT_ARRAY_GD[arc]:
        out[ELEMENT_INDEX[el]] += 1
    out[ELEMENT_INDEX[zodiac_from_deg(d)[1]]] += 1
    out[ELEMENT_INDEX[zodiac_from_deg(p)[1]]] += 1
    return (out[0], out[1], out[2], out[3])


def _add_elem_vec4(a: tuple[int, int, int, int], b: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2], a[3] + b[3])


def eval_v82_v3_quality_figure(vec: tuple[int, int, int, int]) -> dict[str, Any]:
    """
    Convert 4-element team vector `(Fire, Air, Water, Earth)` via `V3_QUALITY` (`Hot/Cold × Dry/Moist`)
    into a 16-figure Raml code and `VBA_GEO_DATA` score (`-3..+3`).
    """
    f, a, w, e = int(vec[0]), int(vec[1]), int(vec[2]), int(vec[3])
    hot, cold = f + a, w + e
    dry, moist = f + e, a + w
    b1 = 1 if (hot > cold and dry > moist) else 0
    b2 = 1 if (hot > cold and moist >= dry) else 0
    b3 = 1 if (cold >= hot and moist > dry) else 0
    b4 = 1 if (cold > hot and dry >= moist) else 0
    bit_code = f"{b1}{b2}{b3}{b4}"
    fig_en, fig_fa, score = VBA_GEO_DATA[bit_code]
    dots = " / ".join("•" if ch == "1" else "••" for ch in bit_code)
    return {
        "vec": [f, a, w, e],
        "sum4": f + a + w + e,
        "hot": hot,
        "cold": cold,
        "dry": dry,
        "moist": moist,
        "bitCode": bit_code,
        "dots": dots,
        "figureEn": fig_en,
        "figureFa": fig_fa,
        "score": int(score),
    }


def eval_vba_v2_avg_figure(vec: tuple[int, int, int, int]) -> dict[str, Any]:
    """
    Convert 4-element team vector `(Fire, Air, Water, Earth)` via `ELEM_FIGURE_AVG` (`n > avg`)
    into a 16-figure Raml code and `VBA_GEO_DATA` score (`-3..+3`) — exact Excel `SrcB2_VBA_GD_Fix :: V2_AVG`.
    """
    f, a, w, e = int(vec[0]), int(vec[1]), int(vec[2]), int(vec[3])
    s4 = f + a + w + e
    avg = s4 / 4.0
    bits = [1 if f > avg else 0, 1 if a > avg else 0, 1 if w > avg else 0, 1 if e > avg else 0]
    bit_code = f"{bits[0]}{bits[1]}{bits[2]}{bits[3]}"
    fig_en, fig_fa, score = VBA_GEO_DATA[bit_code]
    dots = " / ".join("•" if ch == "1" else "••" for ch in bit_code)
    return {
        "vec": [f, a, w, e],
        "sum4": s4,
        "avg": round(avg, 2),
        "cmpBits": bits,
        "bitCode": bit_code,
        "dots": dots,
        "figureEn": fig_en,
        "figureFa": fig_fa,
        "score": int(score),
    }


def evaluate_raml_s2r2_confluence(
    d_ctx: dict[str, Any],
    entry_open: float | None,
    s2_level: float | None,
    r2_level: float | None,
    signal_dir: str,
) -> dict[str, Any]:
    """
    Evaluate `v5.3.1` Dual Elemental-Raml Telemetry (zero change to `v5.3.0` core trading logic!):
      1. Core 15-Year Official Engine (`s2r2Table`): Scale-Invariant `S2R2-Raml` (`N2a_SR_S2R2 :: V82_V3_QUALITY`)
         + Price-Free `Pure Pole` (`N0_PURE_POLE :: V82_V3_QUALITY`) fallback when pre-open.
      2. Complementary 100-Day Excel Telemetry (`vbaExcelTable`): Pure VBA `Fix(Open) % 360 + GD + V2_AVG`
         (`SrcB2_VBA_GD_Fix :: V2_AVG`).
    """
    fh = int(d_ctx["f_helper"])
    wd_up = str(d_ctx.get("weekday_up", "MONDAY")).upper()
    raw_day_sum = d_ctx.get("ele_date_sum", (0, 0, 0, 0))
    day_vec = (int(raw_day_sum[0]), int(raw_day_sum[1]), int(raw_day_sum[2]), int(raw_day_sum[3]))

    v_gold = _build_v82_degree_elem_vec(DEG1_GOLD, fh)
    v_pair = _build_v82_degree_elem_vec(DEG2_XAUUSD, fh)
    v_home = _build_v82_degree_elem_vec(HOME_XAU_DEG, fh)
    v_away = _build_v82_degree_elem_vec(AWAY_USD_DEG, fh)

    xau_pole_vec = _add_elem_vec4(_add_elem_vec4(_add_elem_vec4(v_gold, v_pair), v_home), day_vec)
    usd_pole_vec = _add_elem_vec4(_add_elem_vec4(_add_elem_vec4(v_gold, v_pair), v_away), day_vec)

    # Pure Excel VBA GD Pole vectors (`SrcB2_VBA_GD_Fix :: V2_AVG`)
    gd_day_bits = tuple(int(c) for c in DAY_CODE_MAP.get(wd_up, "0101"))
    gd_day_vec = _add_elem_vec4(
        (gd_day_bits[0], gd_day_bits[1], gd_day_bits[2], gd_day_bits[3]),
        VBA_WEEKDAY_PLANET_ELEM.get(wd_up, (0, 0, 0, 0)),
    )
    gd_xau_pole = _add_elem_vec4(
        _add_elem_vec4(
            _add_elem_vec4(_build_gd_degree_elem_vec(DEG1_GOLD, fh), _build_gd_degree_elem_vec(DEG2_XAUUSD, fh)),
            _build_gd_degree_elem_vec(HOME_XAU_DEG, fh),
        ),
        gd_day_vec,
    )
    gd_usd_pole = _add_elem_vec4(
        _add_elem_vec4(
            _add_elem_vec4(_build_gd_degree_elem_vec(DEG1_GOLD, fh), _build_gd_degree_elem_vec(DEG2_XAUUSD, fh)),
            _build_gd_degree_elem_vec(AWAY_USD_DEG, fh),
        ),
        gd_day_vec,
    )

    # 1. Price-Free Pure Pole (`N0_PURE_POLE :: V82_V3_QUALITY`) — known months in advance!
    pp_xau = eval_v82_v3_quality_figure(xau_pole_vec)
    pp_usd = eval_v82_v3_quality_figure(usd_pole_vec)
    if pp_xau["score"] > pp_usd["score"]:
        pp_dir = "XAU"
    elif pp_usd["score"] > pp_xau["score"]:
        pp_dir = "USD"
    else:
        pp_dir = "TIE"

    if pp_dir == "TIE" or signal_dir not in ("XAU", "USD"):
        pp_conf = "TIE"
    elif pp_dir == signal_dir:
        pp_conf = "AGREE"
    else:
        pp_conf = "OPPOSE"
    pp_mult = 1.30 if pp_conf == "AGREE" else (1.00 if pp_conf == "TIE" else 0.65)
    pp_badge_fa = (
        "🎯 هم‌فاز قطب خالص (1.30x)"
        if pp_conf == "AGREE"
        else ("⚖️ مساوی قطب خالص (1.00x)" if pp_conf == "TIE" else "⚠️ تضاد قطب خالص (0.65x)")
    )
    pure_pole_preview = {
        "ramlDir": pp_dir,
        "confluence": pp_conf,
        "confluenceMultiplier": pp_mult,
        "badgeFa": pp_badge_fa,
        "xauTeam": pp_xau,
        "usdTeam": pp_usd,
        "summaryFa": (
            f"قطب خالص: طلا {pp_xau['figureFa']} ({pp_xau['score']:+d}) در برابر "
            f"دلار {pp_usd['figureFa']} ({pp_usd['score']:+d}) → {pp_badge_fa}"
        ),
    }

    # 2. Pre-open fallback when `entry_open` is not available yet
    if entry_open is None or s2_level is None or r2_level is None:
        gd_pp_xau = eval_vba_v2_avg_figure(gd_xau_pole)
        gd_pp_usd = eval_vba_v2_avg_figure(gd_usd_pole)
        gd_pp_dir = "XAU" if gd_pp_xau["score"] > gd_pp_usd["score"] else ("USD" if gd_pp_usd["score"] > gd_pp_xau["score"] else "TIE")
        gd_pp_conf = "TIE" if (gd_pp_dir == "TIE" or signal_dir not in ("XAU", "USD")) else ("AGREE" if gd_pp_dir == signal_dir else "OPPOSE")
        return {
            "mode": "PURE_POLE_PRE_OPEN",
            "degS2R2": None,
            "decanS2R2": None,
            "channelPosPct": None,
            "xauTeam": pp_xau,
            "usdTeam": pp_usd,
            "ramlDir": pp_dir,
            "confluence": pp_conf,
            "confluenceMultiplier": pp_mult,
            "confluenceBadgeFa": pp_badge_fa,
            "summaryFa": pure_pole_preview["summaryFa"],
            "purePolePreview": pure_pole_preview,
            "s2r2Table": {
                "mode": "PURE_POLE_PRE_OPEN",
                "fHelper": fh,
                "xauPoleVec": list(xau_pole_vec),
                "usdPoleVec": list(usd_pole_vec),
                "openVec": [0, 0, 0, 0],
                "entryOpen": None,
                "s2Level": None,
                "r2Level": None,
                "degS2R2": None,
                "decanS2R2": None,
                "decanLabel": "در انتظار 18:00 ET",
                "zodiacLabel": "—",
                "channelPosPct": None,
                "xauTeam": pp_xau,
                "usdTeam": pp_usd,
                "ramlDir": pp_dir,
                "winnerAction": "LONG XAU" if pp_dir == "XAU" else ("SHORT XAU" if pp_dir == "USD" else "TIE"),
                "confluence": pp_conf,
                "confluenceMultiplier": pp_mult,
                "confluenceBadgeFa": pp_badge_fa,
            },
            "vbaExcelTable": {
                "mode": "PURE_POLE_PRE_OPEN",
                "fHelper": fh,
                "xauPoleVec": list(gd_xau_pole),
                "usdPoleVec": list(gd_usd_pole),
                "openVec": [0, 0, 0, 0],
                "entryOpen": None,
                "openFixDeg": None,
                "openFixDecan": None,
                "openFixZodiac": "در انتظار 18:00 ET",
                "xauTeam": gd_pp_xau,
                "usdTeam": gd_pp_usd,
                "ramlDir": gd_pp_dir,
                "winnerAction": "LONG XAU" if gd_pp_dir == "XAU" else ("SHORT XAU" if gd_pp_dir == "USD" else "TIE"),
                "confluence": gd_pp_conf,
            },
        }

    # 3. Live Scale-Invariant `[S2, R2]` Channel `S2R2-Raml` (`N2a_SR_S2R2 :: V82_V3_QUALITY`)
    deg_s2r2 = compute_s2r2_relative_degree(entry_open, s2_level, r2_level)
    decan_s2r2 = deg_to_decan36(deg_s2r2)
    decan_s2r2_lbl = decan36_info(decan_s2r2)["label"]
    zod_s2r2_lbl = zodiac_from_deg(deg_s2r2)[0]
    span = max(0.01, float(r2_level) - float(s2_level))
    pos_pct = round(min(99.99, max(0.0, (float(entry_open) - float(s2_level)) / span * 100.0)), 1)

    v_s2r2 = _build_v82_degree_elem_vec(deg_s2r2, fh)
    xau_team = eval_v82_v3_quality_figure(_add_elem_vec4(xau_pole_vec, v_s2r2))
    usd_team = eval_v82_v3_quality_figure(_add_elem_vec4(usd_pole_vec, v_s2r2))

    if xau_team["score"] > usd_team["score"]:
        raml_dir = "XAU"
    elif usd_team["score"] > xau_team["score"]:
        raml_dir = "USD"
    else:
        raml_dir = "TIE"

    if raml_dir == "TIE" or signal_dir not in ("XAU", "USD"):
        conf = "TIE"
    elif raml_dir == signal_dir:
        conf = "AGREE"
    else:
        conf = "OPPOSE"

    conf_mult = 1.30 if conf == "AGREE" else (1.00 if conf == "TIE" else 0.65)
    badge_fa = (
        "🎯 هم‌فاز رمل کانال S2R2 (1.30x)"
        if conf == "AGREE"
        else ("⚖️ خنثی/مساوی رمل کانال (1.00x)" if conf == "TIE" else "⚠️ تضاد رمل کانال S2R2 (0.65x)")
    )
    summary_fa = (
        f"رمل کانال [S2,R2] (درجه نسبی {deg_s2r2}° • دکان {decan_s2r2}): "
        f"طلا {xau_team['figureFa']} ({xau_team['score']:+d}) در برابر "
        f"دلار {usd_team['figureFa']} ({usd_team['score']:+d}) → {badge_fa}"
    )

    # 4. Complementary Pure Excel VBA `Fix(Open) % 360 + GD + V2_AVG` (`SrcB2_VBA_GD_Fix :: V2_AVG`)
    deg_fix = int(math.trunc(float(entry_open))) % 360
    dec_fix = deg_to_decan36(deg_fix)
    zod_fix_lbl = zodiac_from_deg(deg_fix)[0]
    v_gd_open = _build_gd_degree_elem_vec(deg_fix, fh)
    gd_xau_team = eval_vba_v2_avg_figure(_add_elem_vec4(gd_xau_pole, v_gd_open))
    gd_usd_team = eval_vba_v2_avg_figure(_add_elem_vec4(gd_usd_pole, v_gd_open))

    if gd_xau_team["score"] > gd_usd_team["score"]:
        gd_dir = "XAU"
    elif gd_usd_team["score"] > gd_xau_team["score"]:
        gd_dir = "USD"
    else:
        gd_dir = "TIE"

    if gd_dir == "TIE" or signal_dir not in ("XAU", "USD"):
        gd_conf = "TIE"
    elif gd_dir == signal_dir:
        gd_conf = "AGREE"
    else:
        gd_conf = "OPPOSE"
    gd_badge_fa = (
        "✓ هم‌جهت با سیگنال اصلی"
        if gd_conf == "AGREE"
        else ("⚖️ مساوی / بدون رأی" if gd_conf == "TIE" else "⚠️ مخالف سیگنال اصلی")
    )

    return {
        "mode": "S2R2_LIVE_CHANNEL",
        "degS2R2": deg_s2r2,
        "decanS2R2": decan_s2r2,
        "channelPosPct": pos_pct,
        "xauTeam": xau_team,
        "usdTeam": usd_team,
        "ramlDir": raml_dir,
        "confluence": conf,
        "confluenceMultiplier": conf_mult,
        "confluenceBadgeFa": badge_fa,
        "summaryFa": summary_fa,
        "purePolePreview": pure_pole_preview,
        "s2r2Table": {
            "mode": "S2R2_LIVE_CHANNEL",
            "fHelper": fh,
            "xauPoleVec": list(xau_pole_vec),
            "usdPoleVec": list(usd_pole_vec),
            "openVec": list(v_s2r2),
            "entryOpen": round(float(entry_open), 2),
            "s2Level": round(float(s2_level), 2),
            "r2Level": round(float(r2_level), 2),
            "degS2R2": deg_s2r2,
            "decanS2R2": decan_s2r2,
            "decanLabel": decan_s2r2_lbl,
            "zodiacLabel": zod_s2r2_lbl,
            "channelPosPct": pos_pct,
            "xauTeam": xau_team,
            "usdTeam": usd_team,
            "ramlDir": raml_dir,
            "winnerAction": "LONG XAU" if raml_dir == "XAU" else ("SHORT XAU" if raml_dir == "USD" else "TIE"),
            "confluence": conf,
            "confluenceMultiplier": conf_mult,
            "confluenceBadgeFa": badge_fa,
        },
        "vbaExcelTable": {
            "mode": "VBA_GD_FIX_V2_AVG",
            "fHelper": fh,
            "xauPoleVec": list(gd_xau_pole),
            "usdPoleVec": list(gd_usd_pole),
            "openVec": list(v_gd_open),
            "entryOpen": round(float(entry_open), 2),
            "openFixDeg": deg_fix,
            "openFixDecan": dec_fix,
            "openFixZodiac": zod_fix_lbl,
            "xauTeam": gd_xau_team,
            "usdTeam": gd_usd_team,
            "ramlDir": gd_dir,
            "winnerAction": "LONG XAU" if gd_dir == "XAU" else ("SHORT XAU" if gd_dir == "USD" else "TIE"),
            "confluence": gd_conf,
            "badgeFa": gd_badge_fa,
        },
    }

# ---------------------------------------------------------------------------
# 6. SPATIO-TEMPORAL ANCHOR DEFINITIONS & ZERO-LEAKAGE SPLITS
# ---------------------------------------------------------------------------
COMEX_NY: Final[dict[str, Any]] = {
    "name": "COMEX New York",
    "lat": 40.7143,
    "lon": -74.0139,
    "alt": 0.0,
    "tz": "America/New_York",
}

LBMA_LONDON: Final[dict[str, Any]] = {
    "name": "LBMA London",
    "lat": 51.5142,
    "lon": -0.0885,
    "alt": 0.0,
    "tz": "Europe/London",
}

ANCHOR_CANDIDATES: Final[dict[str, dict[str, Any]]] = {
    "ANCHOR_A_NY_1800": {
        "label": "Anchor A (18:00 NY D-1 Globex/Spot Candle Birth @ COMEX NY)",
        "day_offset": -1,
        "hour": 18,
        "minute": 0,
        "tz": "America/New_York",
        "lat": COMEX_NY["lat"],
        "lon": COMEX_NY["lon"],
        "dual_pole": False,
    },
    "ANCHOR_B_LONDON_0800": {
        "label": "Anchor B (08:00 London D Bullion Open @ LBMA London)",
        "day_offset": 0,
        "hour": 8,
        "minute": 0,
        "tz": "Europe/London",
        "lat": LBMA_LONDON["lat"],
        "lon": LBMA_LONDON["lon"],
        "dual_pole": False,
    },
    "ANCHOR_C_NY_0820": {
        "label": "Anchor C (08:20 NY D COMEX Pit Open @ COMEX NY)",
        "day_offset": 0,
        "hour": 8,
        "minute": 20,
        "tz": "America/New_York",
        "lat": COMEX_NY["lat"],
        "lon": COMEX_NY["lon"],
        "dual_pole": False,
    },
    "ANCHOR_DUAL_POLE_1800": {
        "label": "Dual-Pole Fusion (18:00 NY D-1 Candle Birth: XAU @ LBMA London vs USD @ COMEX NY)",
        "day_offset": -1,
        "hour": 18,
        "minute": 0,
        "tz": "America/New_York",
        "lat": COMEX_NY["lat"],
        "lon": COMEX_NY["lon"],
        "xau_lat": LBMA_LONDON["lat"],
        "xau_lon": LBMA_LONDON["lon"],
        "usd_lat": COMEX_NY["lat"],
        "usd_lon": COMEX_NY["lon"],
        "dual_pole": True,
    },
}

TRAIN_START: Final[str] = "2012-01-01"
TRAIN_END: Final[str] = "2024-12-31"
VAL_START: Final[str] = "2025-01-01"
VAL_END: Final[str] = "2025-12-31"
OOS_START: Final[str] = "2026-01-01"
OOS_END: Final[str] = "2026-12-31"


def split_label(d_iso: str) -> str:
    if d_iso < TRAIN_START:
        return "WARMUP"
    if d_iso <= TRAIN_END:
        return "TRAIN"
    if d_iso <= VAL_END:
        return "VAL"
    return "OOS"
