#!/usr/bin/env python3
"""
Zero-Leakage Multi-Month Signal Calendar Exporter (`2026-11-30` .. `2027-03-31`)
for `XAUUSD-FUSION-SIGNAL` (`v5.3.0` Sniper `S2R2-Raml` + `N0_PURE_POLE` Pre-Open Layer).

Generates:
1. Real market outcome reconciliation + exact live `[S2, R2]` `S2R2-Raml` Sniper & Quarter-Kelly sizing
   for all elapsed sessions (`<= latest_bar_date`, e.g. `2026-11-30 .. 2026-12-03`).
2. Price-Free Twin Signature (`GOOGLE_SHEET` through `2027-02-26` + `EPHEMERIS_FALLBACK` in `2027-03`)
   + Dual-Pole `18:00 ET` Ephemeris + Macro-Event Gematria + 16-Figure Raml (`Method A2_ASC [V3]`)
   + Price-Free `N0_PURE_POLE :: V82_V3_QUALITY` pre-open confluence preview (with `18:00 ET` live `S2R2` trigger note)
   for all upcoming sessions through `2027-03-31`.
3. Exports both `data/xauusd_signal_calendar_2026_11_to_2027_03.json` and
   `data/xauusd_signal_calendar_2026_11_to_2027_03.csv` (UTF-8-SIG for Excel/Sheets RTL compatibility).
"""
from __future__ import annotations

import csv
import datetime
import json
import math
import os
from typing import Any

import numpy as np

from src.astro_ephemeris_engine import (
    _vm6_score,
    anchor_jd_ut,
    compute_topocentric_snapshot,
    eval_astro_entity_v82,
    get_date_geomantic_context,
    score_degree_24_aspects,
)
from src.macro_event_gematria import get_macro_event_context
from src.twin_lock_engine import HistoricalTwinArchive, build_day_12col_signature
from src.xauusd_config import (
    ANCHOR_CANDIDATES,
    ARC_ELEMENT_IDX,
    AWAY_USD_DEG,
    DEG1_GOLD,
    DEG2_XAUUSD,
    ELEMENT_ORDER,
    HOME_XAU_DEG,
    evaluate_raml_s2r2_confluence,
    mod_arcanum,
)
from src.xauusd_gold_cba_engine import FrozenGoldCbaConfig

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_DIR = os.path.join(ROOT_DIR, "data")

CALENDAR_JSON_PATH = os.path.join(DATA_DIR, "xauusd_signal_calendar_2026_11_to_2027_03.json")
CALENDAR_CSV_PATH = os.path.join(DATA_DIR, "xauusd_signal_calendar_2026_11_to_2027_03.csv")

WEEKDAY_FA_MAP: dict[str, str] = {
    "Monday": "دوشنبه",
    "Tuesday": "سه‌شنبه",
    "Wednesday": "چهارشنبه",
    "Thursday": "پنج‌شنبه",
    "Friday": "جمعه",
}

MONTH_FA_LABELS: dict[str, str] = {
    "2026-11": "نوامبر ۲۰۲۶ (۳۰ نوامبر)",
    "2026-12": "دسامبر ۲۰۲۶ (December 2026)",
    "2027-01": "ژانویه ۲۰۲۷ (January 2027)",
    "2027-02": "فوریه ۲۰۲۷ (February 2027)",
    "2027-03": "مارچ ۲۰۲۷ (March 2027)",
}

GLOBAL_BULLION_HOLIDAYS: dict[str, str] = {
    "2026-12-25": "تعطیل رسمی بازار جهانی طلا (کریسمس — Christmas Day)",
    "2027-01-01": "تعطیل رسمی بازار جهانی طلا (سال نو میلادی — New Year's Day)",
    "2027-03-26": "تعطیل رسمی بازار جهانی طلا (جمعه نیک — Good Friday)",
}

US_EARLY_CLOSE_HOLIDAYS: dict[str, str] = {
    "2027-01-18": "تعطیلی فدرال آمریکا / بسته شدن زودهنگام COMEX (MLK Jr. Day)",
    "2027-02-15": "تعطیلی فدرال آمریکا / بسته شدن زودهنگام COMEX (Presidents' Day)",
}


def compute_price_free_engine_a(
    d_iso: str,
    anchor_key: str = "ANCHOR_DUAL_POLE_1800",
) -> dict[str, Any]:
    """
    Evaluate strictly price-free `18:00 ET` Dual-Pole Astronomical Ephemeris (`Engine A` without `open_deg` / `pclose_deg`):
      - LBMA London (`51.5142, -0.0885`) for `HOME_XAU (77°)` + `LBMA_ASC` + `F3_HOME` + `F1 (107°+f)`
      - COMEX New York (`40.7143, -74.0139`) for `AWAY_USD (70°)` + `COMEX_MC` + `F3_AWAY` + `F2 (147°+f)`
    """
    cfg = ANCHOR_CANDIDATES[anchor_key]
    jd_ut, utc_dt = anchor_jd_ut(d_iso, anchor_key)
    d_ctx = get_date_geomantic_context(d_iso)

    snap_xau = compute_topocentric_snapshot(jd_ut, cfg["xau_lat"], cfg["xau_lon"], "Europe/London")
    snap_usd = compute_topocentric_snapshot(jd_ut, cfg["usd_lat"], cfg["usd_lon"], "America/New_York")

    xau_pole = eval_astro_entity_v82(d_ctx, DEG1_GOLD, DEG2_XAUUSD, HOME_XAU_DEG, (1, 2, 1, 0), snap_xau["deg_tbl"])
    usd_pole = eval_astro_entity_v82(d_ctx, DEG1_GOLD, DEG2_XAUUSD, AWAY_USD_DEG, (0, 2, 0, 2), snap_usd["deg_tbl"])
    vm6_pole = _vm6_score(xau_pole, usd_pole)

    s_xau, _ = score_degree_24_aspects(HOME_XAU_DEG, snap_xau, need_hits=False)
    s_usd, _ = score_degree_24_aspects(AWAY_USD_DEG, snap_usd, need_hits=False)
    s_lbma_asc, _ = score_degree_24_aspects(int(round(snap_xau["asc"])) % 360, snap_xau, need_hits=False)
    s_comex_mc, _ = score_degree_24_aspects(int(round(snap_usd["mc"])) % 360, snap_usd, need_hits=False)
    s_f1, _ = score_degree_24_aspects(d_ctx["F1"] % 360, snap_xau, need_hits=False)
    s_f2, _ = score_degree_24_aspects(d_ctx["F2"] % 360, snap_xau, need_hits=False)
    s_fh, _ = score_degree_24_aspects(d_ctx["F3_HOME"] % 360, snap_xau, need_hits=False)
    s_fa, _ = score_degree_24_aspects(d_ctx["F3_AWAY"] % 360, snap_usd, need_hits=False)

    ph_ruler = snap_xau["planetary_hour_ruler"]
    ph_bonus = {
        "Sun": +0.40,
        "Jupiter": +0.35,
        "Venus": +0.28,
        "Moon": +0.18,
        "Mercury": +0.05,
        "Mars": -0.28,
        "Saturn": -0.40,
    }.get(ph_ruler, 0.0)

    xau_harm = 0.45 * s_xau + 0.30 * s_fh + 0.25 * s_lbma_asc
    usd_harm = 0.45 * s_usd + 0.30 * s_fa + 0.25 * s_comex_mc
    pole_balance_pf = 0.55 * (s_f1 - s_f2)
    vm6_exp_pf = -(2.0 * vm6_pole) / 3.5

    raw_score_a_pf = (
        0.38 * (xau_harm - usd_harm)
        + 0.44 * vm6_exp_pf
        + 0.10 * pole_balance_pf
        + 0.08 * ph_bonus
    )
    return {
        "jd_ut": jd_ut,
        "utc_iso": utc_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "anchor_key": anchor_key,
        "d_ctx": d_ctx,
        "snap_xau": snap_xau,
        "snap_usd": snap_usd,
        "xau_pole": xau_pole,
        "usd_pole": usd_pole,
        "score_a_pf": round(raw_score_a_pf, 4),
        "dir_a_pf": "XAU" if raw_score_a_pf >= 0.0 else "USD",
    }


def evaluate_price_free_future_session(
    dt_iso: str,
    weekday_en: str,
    archive_full: HistoricalTwinArchive,
    frozen_cfg: FrozenGoldCbaConfig,
    ref_atr14: float,
) -> dict[str, Any]:
    """
    Evaluate a future session (`dt_iso > latest_bar_date`) using ONLY 100% price-free inputs:
      - Price-Free 12-Col Signature (`GOOGLE_SHEET` or `EPHEMERIS_FALLBACK`)
      - 4-Method Smart Twin Selector (`LOCK3 / GEO / STEP / LOCK2`) on `hist_date < dt_iso`
      - Price-Free Dual-Pole `18:00 ET` Ephemeris (`z_a_pf`)
      - Pre-scheduled Macro-Event Gematria + Release-Minute Ephemeris + 16-Figure Raml (`Method A2_ASC [V3]`)
      - Separates Price-Free Vetoes (`V1`, `V2`, `V4`) from Live-Price Checks (`V3`, `V5`, `V6`, `8v8 Roster`, `P2`, `P3`).
    """
    ea_pf = compute_price_free_engine_a(dt_iso, "ANCHOR_DUAL_POLE_1800")
    sig = build_day_12col_signature(ea_pf)
    assert sig["price_free"], f"Non-price-free signature on {dt_iso}"

    ec = archive_full.evaluate_twin_and_gaussian(
        target_date=dt_iso,
        weekday_up=weekday_en.upper(),
        sig=sig,
        entry_open=3750.0,
        atr14=ref_atr14,
        s1=3720.0,
        r1=3780.0,
        fallback_dir=ea_pf["dir_a_pf"],
        s2=3700.0,
        r2=3800.0,
    )
    for tw in ec["matched_twins"]:
        assert tw["date"] < dt_iso, f"Look-ahead violation in calendar: {tw['date']} >= {dt_iso}"

    macro_ev = get_macro_event_context(dt_iso)
    z_a = (float(ea_pf["score_a_pf"]) - frozen_cfg.mean_a) / frozen_cfg.std_a

    twin_dir = str(ec.get("twin_dir", ec.get("dir_c", "XAU")))
    margin = int(ec.get("margin", 0))
    tw_pct = float(ec.get("tw_pct", 50.0))
    min_opp = int(ec.get("min_opp_votes", 0))
    n_twins = int(ec.get("twin_count", 0))
    all3_agree = bool(ec.get("all3_agree", False))
    all3_strong = bool(ec.get("all3_strong", False))
    lock3_peak = bool(ec.get("lock3_peak", False))
    deep_rev = bool(ec.get("deep_reversal_lock", False))
    hp_lock3 = bool(ec.get("high_purity_lock3_peak", False))
    decan_11 = bool(ec.get("decan_11", False))
    decan_00 = bool(ec.get("decan_00", False))
    trap_100 = bool(ec.get("trap_100", False))
    twin_win_prob = float(ec.get("twin_win_prob", 0.50))

    # 1. Price-Free Primary Direction
    if twin_dir in ("XAU", "USD") and (margin >= 1 or all3_strong or lock3_peak):
        orig_raw_dir = twin_dir
    else:
        orig_raw_dir = "XAU" if z_a >= 0.0 else "USD"

    f1_val = int(ea_pf["d_ctx"]["F1"])
    fh_val = int(ea_pf["d_ctx"]["F3_HOME"])
    fa_val = int(ea_pf["d_ctx"]["F3_AWAY"])
    f1_elem = ELEMENT_ORDER[ARC_ELEMENT_IDX[mod_arcanum(f1_val)]]
    fh_elem = ELEMENT_ORDER[ARC_ELEMENT_IDX[mod_arcanum(fh_val)]]
    fa_elem = ELEMENT_ORDER[ARC_ELEMENT_IDX[mod_arcanum(fa_val)]]

    raw_dir = orig_raw_dir
    polarity_flipped = False
    polarity_flip_code = ""
    polarity_flip_reason_fa = ""

    # P2a: Weak-pool Gold Water Pole alignment (price-free)
    if raw_dir == "USD" and f1_elem == "WATER" and not (all3_strong or lock3_peak or tw_pct >= 75.0):
        raw_dir = "XAU"
        polarity_flipped = True
        polarity_flip_code = "P2A_GOLD_WATER_POLE_CLASH"
        polarity_flip_reason_fa = "🔄 چرخش قطبیت هوشمند (P2A): هم‌نوایی استخر ضعیف با قطب ذاتی آب طلا (F1=WATER)"

    # 2. Price-Free Vetoes (V1, V2, V4 — 100% independent of spot price!)
    pf_vetoes: list[str] = []
    if margin == 0 and n_twins > 0:
        pf_vetoes.append("V1_TIE_5050_NOISE")
    if trap_100:
        pf_vetoes.append("V2_TRAP_100")
    if decan_00 and (not all3_strong):
        pf_vetoes.append("V4_DECAN_00_CONFLICT")

    pf_veto_clean = len(pf_vetoes) == 0
    hard_blocked_pf = ("V1_TIE_5050_NOISE" in pf_vetoes) or ("V2_TRAP_100" in pf_vetoes)

    # 3. Price-Free Structural Tier Qualification (before live 18:00 ET 8v8 S/R & EMA check)
    pf_is_c = bool(
        pf_veto_clean
        and (min_opp >= 1)
        and (margin >= 3)
        and (all3_strong or (lock3_peak and tw_pct >= 75.0))
    )
    pf_is_b = bool(
        pf_is_c
        or (
            pf_veto_clean
            and (min_opp >= 1)
            and (margin >= 3)
            and (tw_pct >= 70.0 or all3_strong)
        )
    )
    pf_is_a = bool(
        pf_is_b
        or (
            (not hard_blocked_pf)
            and (margin >= 1)
        )
    )

    sgn = 1.0 if raw_dir == "XAU" else -1.0
    za_s = z_a * sgn
    c_aligned = str(ec.get("dir_c")) == raw_dir
    base_prob_pct = max(tw_pct, twin_win_prob * 100.0) if c_aligned else 54.0
    ab_boost_pf = 4.5 * math.tanh(max(-0.5, 0.32 * za_s) * 0.65)
    tier_edge_pct = 4.0 if pf_is_c else (2.0 if pf_is_b else (0.5 if pf_is_a else -4.0))
    win_prob_pct = round(float(np.clip(base_prob_pct + ab_boost_pf + tier_edge_pct, 48.0, 89.5)), 1)

    # 4. Price-Free Post-Gate Polarity Rules (P1, M1, M2 + v5.2.1 Raml !Entering/Populus Shield)
    net_usd = float(ec.get("net_dollar_sum", 0.0))
    avg_up_usd = float(ec.get("avg_up_usd", 0.0))
    avg_dn_usd = float(ec.get("avg_dn_usd", 0.0))

    if pf_is_a and not (all3_agree and win_prob_pct >= 88.5):
        cond_p1 = (
            weekday_en == "Thursday"
            and (fh_elem == fa_elem)
            and (raw_dir == "USD")
            and (win_prob_pct < 88.5)
        )
        v6_bc_clean_pf = not pf_is_c
        cond_m1 = (
            (not polarity_flipped)
            and v6_bc_clean_pf
            and ("FOMC_DAY1" in macro_ev.get("allEventCodes", []))
            and (raw_dir == "XAU")
            and (not all3_agree)
        )
        rel_bias = str(macro_ev.get("releaseAstroBias", "NEUTRAL"))
        raml_entering_shield = bool(macro_ev.get("ramlIsEnteringOrPopulus", False))
        cond_m2_raw = (
            (not polarity_flipped)
            and v6_bc_clean_pf
            and bool(macro_ev.get("hasTier1Event", False))
            and (str(macro_ev.get("windowType", "")) == "MORNING_SHOCK_WINDOW")
            and (not bool(macro_ev.get("hasFomcDecisionOrMinutes", False)))
            and (not all3_agree)
            and (int(macro_ev.get("volatileVotes", 0)) >= 3)
            and (rel_bias in ("XAU", "USD"))
            and (rel_bias != raw_dir)
            and ((raw_dir == "XAU" and z_a < 0.0) or (raw_dir == "USD" and z_a > 0.0))
        )
        cond_m2 = cond_m2_raw and (not raml_entering_shield)

        if cond_p1:
            raw_dir = "XAU"
            polarity_flipped = True
            polarity_flip_code = "P1_THU_SAME_POLE_SWEEP"
            polarity_flip_reason_fa = f"🔄 چرخش قطبیت هوشمند (P1): هم‌قطبی پنج‌شنبه (FH=FA={fh_elem}) → خرید طلا"
        elif cond_m1:
            raw_dir = "USD"
            polarity_flipped = True
            polarity_flip_code = "M1_FOMC_DAY1_LIQUIDITY_SWEEP"
            polarity_flip_reason_fa = "📰🔄 چرخش قطبیت خبر (M1): جاروی نقدینگی خرید روز اول FOMC → فروش طلا"
            macro_ev["macroFlipApplied"] = True
            macro_ev["macroFlipRule"] = "M1_FOMC_DAY1_LIQUIDITY_SWEEP"
        elif cond_m2:
            raw_dir = rel_bias
            polarity_flipped = True
            polarity_flip_code = "M2_MORNING_SHOCK_ELEMENT_CLASH"
            polarity_flip_reason_fa = (
                f"📰🔄 چرخش قطبیت خبر + رمل (M2 • {macro_ev.get('ramlFigureFa', '')}): "
                f"همفازی با {'طلا' if rel_bias == 'XAU' else 'USD'}"
            )
            macro_ev["macroFlipApplied"] = True
            macro_ev["macroFlipRule"] = "M2_MORNING_SHOCK_ELEMENT_CLASH"
        elif cond_m2_raw and raml_entering_shield:
            macro_ev["ramlShieldBlockedM2"] = True

    if polarity_flipped and win_prob_pct >= 85.0:
        win_prob_pct = 84.5

    # 4B. v5.3.0 Price-Free Pure-Pole Raml Preview (`N0_PURE_POLE :: V82_V3_QUALITY`) before 18:00 ET [S2, R2] Open
    pure_pole_raml = evaluate_raml_s2r2_confluence(
        d_ctx=ea_pf["d_ctx"],
        entry_open=None,
        s2_level=None,
        r2_level=None,
        signal_dir=raw_dir,
    )
    pf_base_kelly = 1.20 if pf_is_c else (1.00 if pf_is_b else (0.80 if pf_is_a else 0.0))
    pf_conf_mult = float(pure_pole_raml["confluenceMultiplier"])
    pf_kelly_preview = round(pf_base_kelly * pf_conf_mult, 2) if (pf_is_a and pf_is_b) else pf_base_kelly

    # 5. Exact Live-Price Filter Checklist at 18:00 ET Session Open (`T_0`)
    live_checks: list[str] = []
    if not pf_is_a:
        live_status_fa = "⛔ وتوی قطعی مستقل از قیمت (V1/V2) — بدون ورود در هر قیمتی"
    else:
        if pf_is_c:
            if all3_strong:
                live_checks.append("تأیید Tier C در 18:00 ET: هم‌سویی روند EMA20/50 یا راستر ۸×۸ (zb >= +0.15)")
            else:
                live_checks.append("تأیید Tier C در 18:00 ET: هم‌سویی روند + راستر (zb >= +0.20) یا (zb >= +0.45 و za > 0)")
        elif pf_is_b:
            if deep_rev:
                live_checks.append("قفل عمیق (Deep Reversal): بی‌نیاز از حد آستانه zb برای Tier B")
            else:
                live_checks.append("تأیید Tier B در 18:00 ET: راستر ۸×۸ هم‌سو (zb >= +0.10) یا هم‌جهت روند کلان")
            live_checks.append(
                "اسنایپر گیت ۲ در 18:00 ET: در صورت تضاد S2R2 یا (تساوی S2R2 و تضاد TPO 2×1D+20D)، تنزل Tier B→A (0.52x)؛ در هم‌فازی S2R2 ضریب 1.30x"
            )
        elif margin == 1:
            live_checks.append("حاشیه ۱ رأی: نیازمند تأیید مرکب راستر ۸×۸ (comp_ab >= +0.18) و عدم فشردگی S/R (V5)")

        if pf_is_c:
            live_checks.append(
                "اسنایپر گیت ۱ در 18:00 ET: در صورت تضاد هم‌زمان S2R2 و زون عرضه/تقاضای ۲×۲ (Fresh+Major)، تنزل Tier C→B (0.65x)"
            )

        if not (all3_strong or deep_rev):
            live_checks.append("چک V3: عدم مخالفت شدید راستر ۸×۸ (zb > -0.72)")
        else:
            live_checks.append("ایمن از V3 (اجماع ۳ روش / قفل عمیق)")

        if deep_rev and (all3_strong or tw_pct >= 85.0 or za_s > -0.25):
            live_checks.append("ایمن از V6 (دارای مجوز شکست روند کلان)")
        elif hp_lock3 and za_s > 0.0 and decan_11:
            live_checks.append("ایمن از V6 (قفل خالص LOCK3 + دکان ۱/۱)")
        else:
            live_checks.append("چک V6: عدم تقابل مستقیم با روند قوی خلاف‌جهت EMA20/50")

        # Check whether P3 dollar-sum inversion is structurally primed
        p3_primed = (not polarity_flipped) and (not all3_agree) and (
            (orig_raw_dir == "XAU" and net_usd < 0.0 and avg_dn_usd >= 1.75 * max(0.01, avg_up_usd))
            or (orig_raw_dir == "USD" and net_usd > 0.0 and avg_up_usd >= 1.75 * max(0.01, avg_dn_usd))
        )
        if p3_primed:
            live_checks.append(f"هشدار P3: برآیند دلاری همزادها ({net_usd:+.1f}$) مخالف شمارش؛ در صورت تأیید zb چرخش جهت فعال می‌شود")
        if (not polarity_flipped) and (not all3_agree) and raw_dir == "XAU" and z_a < 0.0 and net_usd <= 15.0:
            live_checks.append("هشدار P2: در صورت قرارگیری قیمت بازگشایی روی درجه آتش (Open=FIRE) در رژیم خنثی، چرخش به SHORT فعال می‌شود")

        live_status_fa = " • ".join(live_checks)

    pf_tier = "C" if pf_is_c else ("B" if pf_is_b else ("A" if pf_is_a else "HOLD"))
    pf_tier_badge = (
        "👑 Tier C"
        if pf_is_c
        else ("⭐ Tier B" if pf_is_b else ("🟢 Tier A" if pf_is_a else "🛡️ HOLD/VETO"))
    )
    pf_action = "LONG XAU" if (pf_is_a and raw_dir == "XAU") else ("SHORT XAU" if (pf_is_a and raw_dir == "USD") else "HOLD / VETO")

    return {
        "sig": sig,
        "ec": ec,
        "macro_ev": macro_ev,
        "z_a_pf": round(z_a, 4),
        "f1_elem": f1_elem,
        "fh_elem": fh_elem,
        "fa_elem": fa_elem,
        "pf_tier": pf_tier,
        "pf_tier_badge": pf_tier_badge,
        "pf_is_c": pf_is_c,
        "pf_is_b": pf_is_b,
        "pf_is_a": pf_is_a,
        "pf_raw_dir": raw_dir,
        "pf_orig_dir": orig_raw_dir,
        "pf_action": pf_action,
        "pf_win_prob_pct": win_prob_pct,
        "pf_base_kelly": pf_base_kelly,
        "pf_conf_mult": pf_conf_mult,
        "pf_kelly_preview": pf_kelly_preview,
        "pure_pole_raml": pure_pole_raml,
        "pf_polarity_flipped": polarity_flipped,
        "pf_polarity_flip_code": polarity_flip_code,
        "pf_polarity_flip_reason_fa": polarity_flip_reason_fa,
        "pf_vetoes": pf_vetoes,
        "live_price_status_fa": live_status_fa,
    }


def generate_signal_calendar_range(
    start_date_iso: str,
    end_date_iso: str,
    records_by_date: dict[str, dict[str, Any]],
    sorted_dates: list[str],
    history_by_date: dict[str, dict[str, Any]],
    archive_full: HistoricalTwinArchive,
    latest_rec: dict[str, Any],
    frozen_cfg: FrozenGoldCbaConfig,
    version: str = "5.3.2",
) -> dict[str, Any]:
    """
    Generate the complete weekday signal calendar from `start_date_iso` through `end_date_iso`,
    write JSON & UTF-8-SIG CSV files under `data/`, and return the structured payload + monthly summaries.
    """
    from src.run_pipeline import build_signal_by_date_payload

    start_dt = datetime.date.fromisoformat(start_date_iso)
    end_dt = datetime.date.fromisoformat(end_date_iso)
    latest_bar_iso = str(latest_rec["date"])
    ref_spot = round(float(latest_rec.get("_target_close", latest_rec["today_open"])), 2)
    ref_atr14 = float(latest_rec["atr14"])

    rows: list[dict[str, Any]] = []
    cur_dt = start_dt
    while cur_dt <= end_dt:
        if cur_dt.weekday() >= 5:
            cur_dt += datetime.timedelta(days=1)
            continue

        dt_iso = cur_dt.strftime("%Y-%m-%d")
        ym = dt_iso[:7]
        wd_en = cur_dt.strftime("%A")
        wd_fa = WEEKDAY_FA_MAP.get(wd_en, wd_en)

        holiday_note_fa = GLOBAL_BULLION_HOLIDAYS.get(dt_iso) or US_EARLY_CLOSE_HOLIDAYS.get(dt_iso) or ""
        is_global_holiday = dt_iso in GLOBAL_BULLION_HOLIDAYS

        if dt_iso <= latest_bar_iso and dt_iso in records_by_date:
            # Settled / Historical session with real market verification!
            by_dt_card = build_signal_by_date_payload(
                requested_date_str=dt_iso,
                records_by_date=records_by_date,
                sorted_dates=sorted_dates,
                history_by_date=history_by_date,
                archive_full=archive_full,
                latest_rec=latest_rec,
                frozen_cfg=frozen_cfg,
                live_spot=ref_spot,
            )
            tmc = by_dt_card["threeMethodComparison"]
            tc = by_dt_card["twinConsensus"]
            s12 = by_dt_card["signature12Col"]
            mev = by_dt_card["macroEvent"]
            hrow = history_by_date.get(dt_iso, {})
            rs2 = by_dt_card.get("ramlS2R2", {}) or {}
            pp_prev = rs2.get("purePolePreview", {}) or {}

            rows.append(
                {
                    "date": dt_iso,
                    "month": ym,
                    "weekday": wd_en,
                    "weekdayFa": wd_fa,
                    "sessionStatus": "HISTORICAL_SETTLED",
                    "isSettled": True,
                    "isGlobalBullionHoliday": False,
                    "marketHolidayNoteFa": holiday_note_fa,
                    "signatureSource": s12.get("source", "GOOGLE_SHEET"),
                    "tier": by_dt_card["tier"],
                    "tierBadge": by_dt_card["tierBadge"],
                    "isC": bool(by_dt_card["isC"]),
                    "isB": bool(by_dt_card["isB"]),
                    "isA": bool(by_dt_card["isA"]),
                    "signalDir": by_dt_card["biasDirection"],
                    "action": by_dt_card["direction"],
                    "winProbPct": by_dt_card["winProbPct"],
                    "baseKellyMultiplier": by_dt_card.get("baseKellyMultiplier", by_dt_card["kellyMultiplier"]),
                    "ramlConfluenceMult": by_dt_card.get("ramlConfluenceMult", 0.0),
                    "ramlSuggestedMult": by_dt_card.get("ramlSuggestedMult", 1.0),
                    "kellyMultiplier": by_dt_card["kellyMultiplier"],
                    "ramlS2R2Confluence": by_dt_card.get("ramlS2R2Confluence", "TIE"),
                    "ramlS2R2Deg": by_dt_card.get("ramlS2R2Deg"),
                    "ramlSdConfluence": by_dt_card.get("ramlSdConfluence", "TIE"),
                    "ramlTpoConfluence": by_dt_card.get("ramlTpoConfluence", "TIE"),
                    "ramlXauFigureFa": rs2.get("xauTeam", {}).get("figureFa", ""),
                    "ramlXauScore": rs2.get("xauTeam", {}).get("score", 0),
                    "ramlUsdFigureFa": rs2.get("usdTeam", {}).get("figureFa", ""),
                    "ramlUsdScore": rs2.get("usdTeam", {}).get("score", 0),
                    "purePoleConfluence": pp_prev.get("confluence", "TIE"),
                    "purePoleSuggestedMult": pp_prev.get("confluenceMultiplier", 1.0),
                    "sniperDemotedCToB": bool(by_dt_card.get("sniperDemotedCToB", False)),
                    "sniperDemotedBToA": bool(by_dt_card.get("sniperDemotedBToA", False)),
                    "sniperDemotionCode": by_dt_card.get("sniperDemotionCode", ""),
                    "ramlSummaryFa": rs2.get("summaryFa", ""),
                    "polarityFlipped": bool(by_dt_card.get("polarityFlipped", False)),
                    "polarityFlipCode": by_dt_card.get("polarityFlipCode", ""),
                    "polarityFlipReasonFa": by_dt_card.get("polarityFlipReasonFa", ""),
                    "selectedMethod": tc["selectedMethod"],
                    "selectedMethodFa": tc["selectedMethodFa"],
                    "all3Agree": bool(tc["all3Agree"]),
                    "consensusMode": int(tc["consensusMode"]),
                    "twinVotes": f"{tc['upTwins']} XAU - {tc['downTwins']} USD",
                    "twPct": tc["dispPct"],
                    "margin": tc["margin"],
                    "netDollarSum": round(sum(float(t["move_usd"]) for t in by_dt_card.get("matchedTwins", [])), 2),
                    "stepVotes": f"{tmc['step']['dir']} ({tmc['step']['votes']} • {tmc['step']['winPct']}%)",
                    "geoVotes": f"{tmc['geo']['dir']} ({tmc['geo']['votes']} • {tmc['geo']['winPct']}%)",
                    "lock3Votes": f"{tmc['lock3']['dir']} ({tmc['lock3']['votes']} • {tmc['lock3']['winPct']}%)",
                    "threeMethodComparison": tmc,
                    "geoFig": s12["GEO_FIG"],
                    "elePrim": s12["PRIM_FAWE"],
                    "eleFinal": s12["FINAL_FAWE"],
                    "eleP": s12["ELEP_FAWE"],
                    "priceFreeVetoes": [v for v in by_dt_card["vetoReasons"] if v in ("V1_TIE_5050_NOISE", "V2_TRAP_100", "V4_DECAN_00_CONFLICT")],
                    "livePriceVetoes": [v for v in by_dt_card["vetoReasons"] if v not in ("V1_TIE_5050_NOISE", "V2_TRAP_100", "V4_DECAN_00_CONFLICT")],
                    "livePriceStatusFa": "✓ سشن منقضی‌شده — قیمت واقعی، کانال [S2,R2] و گیت‌های دوگانه SD + TPO قطعی ثبت شد",
                    "spotProjectedTier": by_dt_card["tier"],
                    "spotProjectedAction": by_dt_card["direction"],
                    "hasTier1Event": bool(mev.get("hasTier1Event", False)),
                    "eventCode": mev.get("eventCode", "NONE"),
                    "eventNameFa": mev.get("eventNameFa", ""),
                    "releaseTimeEt": mev.get("releaseTimeEt", ""),
                    "hebrewGematria": int(mev.get("hebrewGematria", 0)),
                    "arcanaNumber": int(mev.get("arcanaNumber", 1)),
                    "releaseAstroBias": mev.get("releaseAstroBias", "NEUTRAL"),
                    "ramlFigureFa": mev.get("ramlFigureFa", ""),
                    "ramlDots": mev.get("ramlDots", ""),
                    "ramlMorphology": mev.get("ramlMorphology", ""),
                    "ramlMorphologyFa": mev.get("ramlMorphologyFa", ""),
                    "ramlBias": mev.get("ramlBias", "NEUTRAL"),
                    "ramlShieldBlockedM2": bool(mev.get("ramlShieldBlockedM2", False)),
                    "entryPrice": by_dt_card.get("actualOpen", by_dt_card["entryPrice"]),
                    "sl": by_dt_card["sl"],
                    "tp1": by_dt_card["tp1"],
                    "tp2": by_dt_card["tp2"],
                    "tp3": by_dt_card["tp3"],
                    "actualHigh": by_dt_card.get("actualHigh"),
                    "actualLow": by_dt_card.get("actualLow"),
                    "actualClose": by_dt_card.get("actualClose"),
                    "actualMove": by_dt_card.get("actualMove"),
                    "actualDir": by_dt_card.get("actualDir"),
                    "dailyTargetWin": hrow.get("dailyTargetWin", by_dt_card.get("dailyTargetWin")),
                    "dailyTargetPnl": hrow.get("dailyTargetPnl", by_dt_card.get("dailyTargetPnl")),
                    "execWin": hrow.get("execWin", by_dt_card.get("execWin")),
                    "execPnl": hrow.get("execPnl", by_dt_card.get("execPnl")),
                    "outcomeBadge": hrow.get("outcomeBadge", by_dt_card.get("hitOutcome", "")),
                }
            )
        else:
            # Future trading day (> latest_bar_iso): compute Price-Free Core + Pure-Pole Raml Preview + Spot-Anchored reference!
            pf = evaluate_price_free_future_session(
                dt_iso=dt_iso,
                weekday_en=wd_en,
                archive_full=archive_full,
                frozen_cfg=frozen_cfg,
                ref_atr14=ref_atr14,
            )
            spot_card = build_signal_by_date_payload(
                requested_date_str=dt_iso,
                records_by_date=records_by_date,
                sorted_dates=sorted_dates,
                history_by_date=history_by_date,
                archive_full=archive_full,
                latest_rec=latest_rec,
                frozen_cfg=frozen_cfg,
                live_spot=ref_spot,
            )
            ec = pf["ec"]
            sig = pf["sig"]
            tmc = ec["three_method_comparison"]
            mev = pf["macro_ev"]
            pp_raml = pf["pure_pole_raml"]

            sess_status = (
                "GLOBAL_BULLION_HOLIDAY"
                if is_global_holiday
                else ("US_EARLY_CLOSE_HOLIDAY" if dt_iso in US_EARLY_CLOSE_HOLIDAYS else "FUTURE_TRADING_DAY")
            )
            eff_tier = "HOLD" if is_global_holiday else pf["pf_tier"]
            eff_badge = "🏖️ تعطیل بازار جهانی" if is_global_holiday else pf["pf_tier_badge"]
            eff_action = "MARKET CLOSED (HOLIDAY)" if is_global_holiday else pf["pf_action"]
            eff_kelly = 0.0 if is_global_holiday else pf["pf_kelly_preview"]

            rows.append(
                {
                    "date": dt_iso,
                    "month": ym,
                    "weekday": wd_en,
                    "weekdayFa": wd_fa,
                    "sessionStatus": sess_status,
                    "isSettled": False,
                    "isGlobalBullionHoliday": is_global_holiday,
                    "marketHolidayNoteFa": holiday_note_fa,
                    "signatureSource": sig.get("source", "GOOGLE_SHEET"),
                    "tier": eff_tier,
                    "tierBadge": eff_badge,
                    "isC": (not is_global_holiday) and bool(pf["pf_is_c"]),
                    "isB": (not is_global_holiday) and bool(pf["pf_is_b"]),
                    "isA": (not is_global_holiday) and bool(pf["pf_is_a"]),
                    "signalDir": pf["pf_raw_dir"],
                    "action": eff_action,
                    "winProbPct": pf["pf_win_prob_pct"],
                    "baseKellyMultiplier": 0.0 if is_global_holiday else pf["pf_base_kelly"],
                    "ramlConfluenceMult": 0.0 if is_global_holiday else pf["pf_conf_mult"],
                    "ramlSuggestedMult": pf["pf_conf_mult"],
                    "kellyMultiplier": eff_kelly,
                    "ramlS2R2Confluence": "PENDING_1800_OPEN",
                    "ramlS2R2Deg": None,
                    "ramlSdConfluence": "PENDING_1800_OPEN",
                    "ramlTpoConfluence": "PENDING_1800_OPEN",
                    "ramlXauFigureFa": pp_raml["xauTeam"]["figureFa"],
                    "ramlXauScore": pp_raml["xauTeam"]["score"],
                    "ramlUsdFigureFa": pp_raml["usdTeam"]["figureFa"],
                    "ramlUsdScore": pp_raml["usdTeam"]["score"],
                    "purePoleConfluence": pp_raml["confluence"],
                    "purePoleSuggestedMult": pp_raml["confluenceMultiplier"],
                    "sniperDemotedCToB": False,
                    "sniperDemotedBToA": False,
                    "sniperDemotionCode": "",
                    "ramlSummaryFa": (
                        f"{pp_raml['summaryFa']} • در لحظه بازگشایی 18:00 ET لایه‌های S2R2 + SD 2v2 + TPO 2v2 اعمال می‌شوند"
                    ),
                    "polarityFlipped": bool(pf["pf_polarity_flipped"]),
                    "polarityFlipCode": pf["pf_polarity_flip_code"],
                    "polarityFlipReasonFa": pf["pf_polarity_flip_reason_fa"],
                    "selectedMethod": ec["selected_method"],
                    "selectedMethodFa": ec["selected_method_fa"],
                    "all3Agree": bool(ec["all3_agree"]),
                    "consensusMode": int(ec["consensus_mode"]),
                    "twinVotes": f"{ec['up_twins']} XAU - {ec['down_twins']} USD",
                    "twPct": ec["tw_pct"],
                    "margin": ec["margin"],
                    "netDollarSum": round(float(ec.get("net_dollar_sum", 0.0)), 2),
                    "stepVotes": f"{tmc['step']['dir']} ({tmc['step']['votes']} • {tmc['step']['winPct']}%)",
                    "geoVotes": f"{tmc['geo']['dir']} ({tmc['geo']['votes']} • {tmc['geo']['winPct']}%)",
                    "lock3Votes": f"{tmc['lock3']['dir']} ({tmc['lock3']['votes']} • {tmc['lock3']['winPct']}%)",
                    "threeMethodComparison": tmc,
                    "geoFig": f"{sig['geo_fig']} ({sig['geo_name']})",
                    "elePrim": list(sig["prim"]),
                    "eleFinal": list(sig["final"]),
                    "eleP": list(sig["elep"]),
                    "priceFreeVetoes": pf["pf_vetoes"],
                    "livePriceVetoes": [
                        v
                        for v in spot_card.get("vetoReasons", [])
                        if v not in ("V1_TIE_5050_NOISE", "V2_TRAP_100", "V4_DECAN_00_CONFLICT")
                    ],
                    "livePriceStatusFa": holiday_note_fa if is_global_holiday else pf["live_price_status_fa"],
                    "spotProjectedTier": spot_card["tier"],
                    "spotProjectedAction": spot_card["direction"],
                    "spotProjectedRamlConfluence": spot_card.get("ramlS2R2Confluence", "TIE"),
                    "spotProjectedSdConfluence": spot_card.get("ramlSdConfluence", "TIE"),
                    "spotProjectedTpoConfluence": spot_card.get("ramlTpoConfluence", "TIE"),
                    "hasTier1Event": bool(mev.get("hasTier1Event", False)),
                    "eventCode": mev.get("eventCode", "NONE"),
                    "eventNameFa": mev.get("eventNameFa", ""),
                    "releaseTimeEt": mev.get("releaseTimeEt", ""),
                    "hebrewGematria": int(mev.get("hebrewGematria", 0)),
                    "arcanaNumber": int(mev.get("arcanaNumber", 1)),
                    "releaseAstroBias": mev.get("releaseAstroBias", "NEUTRAL"),
                    "ramlFigureFa": mev.get("ramlFigureFa", ""),
                    "ramlDots": mev.get("ramlDots", ""),
                    "ramlMorphology": mev.get("ramlMorphology", ""),
                    "ramlMorphologyFa": mev.get("ramlMorphologyFa", ""),
                    "ramlBias": mev.get("ramlBias", "NEUTRAL"),
                    "ramlShieldBlockedM2": bool(mev.get("ramlShieldBlockedM2", False)),
                    "entryPrice": None,
                    "sl": None,
                    "tp1": None,
                    "tp2": None,
                    "tp3": None,
                    "actualHigh": None,
                    "actualLow": None,
                    "actualClose": None,
                    "actualMove": None,
                    "actualDir": None,
                    "dailyTargetWin": None,
                    "dailyTargetPnl": None,
                    "execWin": None,
                    "execPnl": None,
                    "outcomeBadge": "🏖️ تعطیل رسمی بازار" if is_global_holiday else "⏳ در انتظار سشن آتی",
                }
            )

        cur_dt += datetime.timedelta(days=1)

    # Monthly statistical summaries
    def _summarize_bucket(b_rows: list[dict[str, Any]], label_fa: str) -> dict[str, Any]:
        tradable = [r for r in b_rows if not r["isGlobalBullionHoliday"]]
        active_a = [r for r in tradable if r["isA"]]
        active_b = [r for r in tradable if r["isB"]]
        active_c = [r for r in tradable if r["isC"]]
        long_a = [r for r in active_a if r["signalDir"] == "XAU"]
        short_a = [r for r in active_a if r["signalDir"] == "USD"]
        long_bc = [r for r in active_b if r["signalDir"] == "XAU"]
        short_bc = [r for r in active_b if r["signalDir"] == "USD"]
        all3_cnt = sum(1 for r in active_a if r["all3Agree"])
        macro_cnt = sum(1 for r in tradable if r["hasTier1Event"])
        flip_cnt = sum(1 for r in active_a if r["polarityFlipped"])
        shield_cnt = sum(1 for r in tradable if r["ramlShieldBlockedM2"])
        pp_agree_cnt = sum(1 for r in active_a if r.get("purePoleConfluence") == "AGREE")
        pp_oppose_cnt = sum(1 for r in active_a if r.get("purePoleConfluence") == "OPPOSE")
        demoted_cnt = sum(1 for r in active_a if r.get("sniperDemotedBToA") or r.get("sniperDemotedCToB"))
        settled_act = [r for r in active_a if r["isSettled"] and r["actualDir"] in ("XAU", "USD")]
        settled_dw = sum(1 for r in settled_act if r["dailyTargetWin"])
        settled_ew = sum(1 for r in settled_act if r["execWin"])

        return {
            "labelFa": label_fa,
            "weekdaysTotal": len(b_rows),
            "holidaysCount": len(b_rows) - len(tradable),
            "tradingDaysCount": len(tradable),
            "tierCCount": len(active_c),
            "tierBTotalCount": len(active_b),
            "tierBOnlyCount": len(active_b) - len(active_c),
            "tierATotalCount": len(active_a),
            "tierAOnlyCount": len(active_a) - len(active_b),
            "holdVetoCount": len(tradable) - len(active_a),
            "activeLongXau": len(long_a),
            "activeShortXau": len(short_a),
            "tierBcLongXau": len(long_bc),
            "tierBcShortXau": len(short_bc),
            "all3AgreeActiveCount": all3_cnt,
            "tier1MacroDaysCount": macro_cnt,
            "polarityFlipsCount": flip_cnt,
            "ramlShieldSavesCount": shield_cnt,
            "purePoleAgreeActiveCount": pp_agree_cnt,
            "purePoleOpposeActiveCount": pp_oppose_cnt,
            "sniperDemotionsCount": demoted_cnt,
            "signatureSources": sorted({r["signatureSource"] for r in tradable}),
            "settledTradesCount": len(settled_act),
            "settledDailyWins": settled_dw,
            "settledExecWins": settled_ew,
        }

    months_order = sorted({r["month"] for r in rows})
    monthly_summary: dict[str, dict[str, Any]] = {}
    for ym in months_order:
        m_rows = [r for r in rows if r["month"] == ym]
        monthly_summary[ym] = _summarize_bucket(m_rows, MONTH_FA_LABELS.get(ym, ym))
    monthly_summary["TOTAL"] = _summarize_bucket(rows, "مجموع کل تقویم (۲۰۲۶/۱۱/۳۰ تا ۲۰۲۷/۰۳/۳۱)")

    now_iso = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    payload = {
        "service": "XAUUSD-FUSION-SIGNAL",
        "version": version,
        "generatedUtc": now_iso,
        "latestSettledBarDate": latest_bar_iso,
        "referenceSpotUsd": ref_spot,
        "referenceAtr14Usd": round(ref_atr14, 2),
        "ramlMethodologyNoteFa": (
            "در سشن‌های تسویه‌شده (<= آخرین کندل بسته)، معماری مکمل متعامد v5.3.2 شامل رمل کانال [S2, R2]، "
            "گیت اول اسنایپر شکست Tier C→B (C_DEMOTED_TO_B_SD_DUAL_OPPOSE با SD_L1) و گیت دوم اسنایپر تعادل Tier B→A "
            "(B_DEMOTED_TO_A_TPO_TIE_OPPOSE با TPO 2×1D+20D) در رأس 18:00 ET اعمال شده است. "
            "برای روزهای آینده پیش از بازگشایی 18:00 ET، پیش‌نمایش ۱۰۰٪ مستقل از قیمت قطب خالص گزارش می‌شود."
        ),
        "rangeStart": start_date_iso,
        "rangeEnd": end_date_iso,
        "totalWeekdays": len(rows),
        "monthlySummary": monthly_summary,
        "items": rows,
    }

    os.makedirs(DATA_DIR, exist_ok=True)
    with open(CALENDAR_JSON_PATH, "w", encoding="utf-8") as fj:
        json.dump(payload, fj, ensure_ascii=False, indent=2)

    csv_columns = [
        "date",
        "weekday",
        "weekdayFa",
        "sessionStatus",
        "signatureSource",
        "tier",
        "tierBadge",
        "action",
        "signalDir",
        "winProbPct",
        "kellyMultiplier",
        "ramlS2R2Confluence",
        "ramlSdConfluence",
        "ramlTpoConfluence",
        "purePoleConfluence",
        "ramlSuggestedMult",
        "sniperDemotedCToB",
        "sniperDemotedBToA",
        "sniperDemotionCode",
        "ramlXauFigureFa",
        "ramlXauScore",
        "ramlUsdFigureFa",
        "ramlUsdScore",
        "selectedMethod",
        "all3Agree",
        "twinVotes",
        "twPct",
        "netDollarSum",
        "stepVotes",
        "geoVotes",
        "lock3Votes",
        "geoFig",
        "polarityFlipped",
        "polarityFlipCode",
        "hasTier1Event",
        "eventCode",
        "releaseTimeEt",
        "releaseAstroBias",
        "ramlFigureFa",
        "ramlDots",
        "ramlMorphology",
        "ramlBias",
        "ramlShieldBlockedM2",
        "priceFreeVetoes",
        "spotProjectedTier",
        "spotProjectedAction",
        "actualMove",
        "dailyTargetWin",
        "execWin",
        "execPnl",
        "outcomeBadge",
        "ramlSummaryFa",
        "livePriceStatusFa",
    ]
    with open(CALENDAR_CSV_PATH, "w", encoding="utf-8-sig", newline="") as fc:
        writer = csv.writer(fc)
        writer.writerow(csv_columns)
        for r in rows:
            out_vals = []
            for col in csv_columns:
                val = r.get(col)
                if isinstance(val, list):
                    out_vals.append("|".join(str(x) for x in val))
                elif val is None:
                    out_vals.append("")
                else:
                    out_vals.append(val)
            writer.writerow(out_vals)

    return payload
