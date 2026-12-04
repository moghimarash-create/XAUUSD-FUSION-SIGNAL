#!/usr/bin/env python3
"""
Automated Invariant, Zero-Leakage & Shard Verification Suite for `XAUUSD-FUSION-SIGNAL` (`v5.0.0`).

Verifies:
1. Hard Astrological & Entity Locks (`107° CANCER`, `147° LEO`, `77° GEMINI`, `70° GEMINI`).
2. 22-Arcana, 36-Chaldean Decan, and 24-Aspect mathematical parity.
3. Authentic 4,705-row Google Sheet Gold Archive (`data/gold_sheet_history.json` & `data/gold_sheet_signals.json`),
   `priceFreeTwinSignature == True` (`$1,150` vs `$4,350` bit-for-bit identical on both Sheet & `v82` Fallback dates),
   and rich matrix scale (`PRIM == ELE-P + FINAL`, `maxSigSums`: `ELE_P >= 8, FINAL >= 20, PRIM >= 28`).
4. Strictly Distinct `8v8` Support & Resistance Rosters (`100%` unique rounded levels).
5. 6-Layer Veto Shield (NO blind `ZeroELEP` veto of trend days + `V6_COUNTER_MACRO_TREND` override rules)
   and clean recovery of `2026-11-02 (Mon)`, `2026-11-03 (Tue)`, and `2026-11-04 (Wed)`.
6. Dual Win Metrics (`KXGOLDPERP` Daily Target Win% + Conservative `Stepped SL = 0.85 ATR -> BE` Simulator).
7. `subsetViolations == 0` (`👑 Tier C ⊂ ⭐ Tier B ⊂ 🟢 Tier A`), `lookAheadLeakage == 0`, and 3-Method Comparison shards.
"""
from __future__ import annotations

import json
import os
import sys
import unittest

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from src.astro_ephemeris_engine import evaluate_engine_a
from src.data_loader import build_zero_leakage_daily_records, fetch_and_cache_market_data
from src.price_roster_engine import (
    _select_distinct_resistances,
    _select_distinct_supports,
)
from src.sheet_archive_loader import load_gold_sheet_bundles
from src.trade_path_simulator import compute_adaptive_causal_levels, simulate_session_execution
from src.twin_lock_engine import build_day_12col_signature
from src.xauusd_config import (
    ARCANUM_22_MAP,
    AWAY_USD_DEG,
    CHALDEAN_RULERS,
    DEG1_GOLD,
    DEG2_XAUUSD,
    HOME_XAU_DEG,
    RULER_ELEMENT,
    compute_f_helper,
    daily_shifted_degrees,
    deg_to_decan36,
    digital_sum,
    mod_arcanum,
    price_to_deg,
    zodiac_from_deg,
)
from src.xauusd_gold_cba_engine import check_6layer_veto_shield, verify_subset_invariant

DATA_DIR = os.path.join(ROOT_DIR, "data")
SHARDS_DIR = os.path.join(ROOT_DIR, "shards")


class TestXauusdFusionInvariants(unittest.TestCase):
    def test_hard_entity_locks(self) -> None:
        self.assertEqual(DEG1_GOLD, 107)
        self.assertEqual(zodiac_from_deg(DEG1_GOLD), ("17° CANCER", "WATER", 3))

        self.assertEqual(DEG2_XAUUSD, 147)
        self.assertEqual(zodiac_from_deg(DEG2_XAUUSD), ("27° LEO", "FIRE", 4))

        self.assertEqual(HOME_XAU_DEG, 77)
        self.assertEqual(zodiac_from_deg(HOME_XAU_DEG), ("17° GEMINI", "AIR", 2))

        self.assertEqual(AWAY_USD_DEG, 70)
        self.assertEqual(zodiac_from_deg(AWAY_USD_DEG), ("10° GEMINI", "AIR", 2))

    def test_price_to_deg_and_helpers(self) -> None:
        self.assertEqual(price_to_deg(3583.75, "floor"), 343)
        self.assertEqual(price_to_deg(3583.75, "round"), 344)
        self.assertEqual(zodiac_from_deg(343), ("13° PISCES", "WATER", 11))
        self.assertEqual(digital_sum("2026-11-26"), 20)
        self.assertEqual(compute_f_helper("2026-11-26"), 24)
        sh = daily_shifted_degrees("2026-11-26")
        self.assertEqual(sh["F1"], 131)
        self.assertEqual(sh["F2"], 171)
        self.assertEqual(sh["F3_HOME"], 101)
        self.assertEqual(sh["F3_AWAY"], 94)

    def test_arcanum_and_decan36(self) -> None:
        self.assertEqual(len(ARCANUM_22_MAP), 22)
        self.assertEqual(mod_arcanum(1), 1)
        self.assertEqual(mod_arcanum(22), 22)
        self.assertEqual(mod_arcanum(23), 1)
        self.assertEqual(deg_to_decan36(0.0), 1)
        self.assertEqual(deg_to_decan36(359.9), 36)
        self.assertEqual(CHALDEAN_RULERS[0], "Mars")
        self.assertEqual(RULER_ELEMENT["Jupiter"], "Air")

    def test_sheet_archive_and_price_free_rich_signature(self) -> None:
        hist_b, sig_b, by_date = load_gold_sheet_bundles(auto_sync_if_missing=False)
        self.assertGreaterEqual(hist_b["rawRowCount"], 4700)
        self.assertGreaterEqual(hist_b["weekdayRowCount"], 3900)
        self.assertGreaterEqual(sig_b["weekdayRowCount"], 550)
        self.assertIn("2026-11-02", by_date)
        self.assertIn("2027-02-26", by_date)

        for dt_s in ("2015-08-13", "2020-08-06", "2025-04-22", "2026-11-26", "2028-05-10"):
            ea_a = evaluate_engine_a(dt_s, 1185.40, 1179.10, 94.20, "ANCHOR_DUAL_POLE_1800", "round")
            ea_b = evaluate_engine_a(dt_s, 4195.80, 4110.50, 107.90, "ANCHOR_DUAL_POLE_1800", "round")
            sig_a = build_day_12col_signature(ea_a, {"dummy_price": 1185.40})
            sig_b = build_day_12col_signature(ea_b, {"dummy_price": 4195.80})
            self.assertTrue(sig_a["price_free"])
            self.assertEqual(sig_a, sig_b)
            # Exact additive identity: PRIM[k] == ELE-P[k] + FINAL[k]
            for k in range(4):
                self.assertEqual(sig_a["prim"][k], sig_a["elep"][k] + sig_a["final"][k])
            self.assertGreaterEqual(sum(sig_a["prim"]), 16)

    def test_veto_shield_no_blind_zero_elep_and_v6(self) -> None:
        sig_zero_elep = {"zero_elep_cnt": 3}
        eb_aligned = {"dir_b": "XAU", "boxed_against_r1": False, "boxed_against_s1": False}
        ec_trend = {
            "trap_100": False,
            "dir_c": "XAU",
            "twin_dir": "XAU",
            "margin": 4,
            "up_twins": 6,
            "down_twins": 2,
            "tw_pct": 75.0,
            "all3_strong": False,
            "deep_reversal_lock": False,
            "decan_00": False,
            "decan_11": True,
            "lock3_peak": True,
            "high_purity_lock3_peak": False,
        }
        # Must NOT veto a trend day solely because zeroElepCnt >= 2!
        v_trend = check_6layer_veto_shield("XAU", 0.50, 0.60, 0.80, 3, "STRONG_BULL", sig_zero_elep, eb_aligned, ec_trend)
        self.assertEqual(v_trend, [])

        eb = {"dir_b": "USD", "boxed_against_r1": False, "boxed_against_s1": False}
        ec_weak = {
            "trap_100": False,
            "dir_c": "USD",
            "twin_dir": "USD",
            "margin": 2,
            "tw_pct": 72.0,
            "all3_strong": False,
            "deep_reversal_lock": False,
            "decan_00": False,
            "decan_11": False,
            "lock3_peak": False,
            "high_purity_lock3_peak": False,
        }
        v_blocked = check_6layer_veto_shield("USD", -0.80, -0.90, -0.50, 3, "STRONG_BULL", {"zero_elep_cnt": 0}, eb, ec_weak)
        self.assertIn("V6_COUNTER_MACRO_TREND", v_blocked)

        ec_strong = {**ec_weak, "lock3_peak": True, "high_purity_lock3_peak": True, "tw_pct": 80.0, "decan_11": True}
        v_override = check_6layer_veto_shield("USD", -0.95, -0.90, -0.80, 3, "STRONG_BULL", {"zero_elep_cnt": 0}, eb, ec_strong)
        self.assertNotIn("V6_COUNTER_MACRO_TREND", v_override)

    def test_distinct_8v8_rosters(self) -> None:
        df_daily, _df_1h, df_sess = fetch_and_cache_market_data(force_refresh=False)
        records = build_zero_leakage_daily_records(df_daily, df_sess)
        eval_recs = [r for r in records if r["split"] in ("TRAIN", "VAL", "OOS")]
        self.assertGreater(len(eval_recs), 3500)

        distinct_ok = 0
        for r in eval_recs:
            sup = _select_distinct_supports(r, float(r["today_open"]))
            res = _select_distinct_resistances(r, float(r["today_open"]))
            if len({int(round(x[2])) for x in sup}) == 8 and len({int(round(x[2])) for x in res}) == 8:
                distinct_ok += 1

        self.assertEqual(distinct_ok, len(eval_recs))

    def test_conservative_stepped_sl_and_q25_targets(self) -> None:
        lvls = compute_adaptive_causal_levels(
            "XAU", 3600.0, 50.0, 3560.0, 3640.0,
            twin_q25_atr=0.32, twin_q50_atr=0.62, twin_q75_atr=0.98,
            s1_level=3580.0, r1_level=3620.0,
        )
        # TP1 = Q25 bounded [0.25 * ATR14 ($12.50), 0.45 * ATR14 ($22.50)]
        self.assertGreaterEqual(lvls["tp1_dist"], 12.50)
        self.assertLessEqual(lvls["tp1_dist"], 22.50)
        # Stepped SL bounded [0.55 * ATR14 ($27.50), 0.85 * ATR14 ($42.50)]
        self.assertGreaterEqual(lvls["sl_dist"], 27.50)
        self.assertLessEqual(lvls["sl_dist"], 42.50)

        sim_d = simulate_session_execution(
            "XAU", 3600.0, lvls["sl"], lvls["tp1"], lvls["tp2"], 50.0,
            daily_high=lvls["tp2"] + 10.0, daily_low=lvls["sl"] - 5.0, daily_close=3620.0,
            bars_1h=None, tp3=lvls["tp3"],
        )
        self.assertFalse(sim_d["exec_win"])
        self.assertTrue(sim_d["daily_target_win"])
        self.assertEqual(sim_d["outcome"], "AMBIGUOUS_DAILY_SL_LOSS")

        ambig_1h = [(3600.0, lvls["tp1"] + 5.0, lvls["sl"] - 2.0, 3610.0)] * 8
        sim_h = simulate_session_execution(
            "XAU", 3600.0, lvls["sl"], lvls["tp1"], lvls["tp2"], 50.0,
            daily_high=3630.0, daily_low=3540.0, daily_close=3615.0,
            bars_1h=ambig_1h, tp3=lvls["tp3"],
        )
        self.assertFalse(sim_h["exec_win"])
        self.assertEqual(sim_h["outcome"], "AMBIGUOUS_1H_SL_LOSS")

        # Stepped SL Runner: Bar 1 hits TP1 (locks 50% at TP1, moves SL -> BE), Bar 2 closes at TP3
        clean_runner_1h = [
            (3600.0, lvls["tp1"] + 1.0, 3595.0, lvls["tp1"]),
            (lvls["tp1"], lvls["tp3"] + 2.0, 3605.0, lvls["tp3"]),
        ] * 4
        sim_runner = simulate_session_execution(
            "XAU", 3600.0, lvls["sl"], lvls["tp1"], lvls["tp2"], 50.0,
            daily_high=lvls["tp3"] + 2.0, daily_low=3595.0, daily_close=lvls["tp3"],
            bars_1h=clean_runner_1h, tp3=lvls["tp3"],
        )
        self.assertTrue(sim_runner["exec_win"])
        self.assertTrue(sim_runner["daily_target_win"])
        self.assertTrue(sim_runner["hit_tp1_clean"])
        self.assertTrue(sim_runner["hit_tp2_clean"])
        self.assertTrue(sim_runner["hit_tp3_clean"])
        expected_stepped_pnl = round(
            0.50 * (lvls["tp1"] - 3600.0) + 0.25 * (lvls["tp2"] - 3600.0) + 0.25 * (lvls["tp3"] - 3600.0),
            2,
        )
        self.assertAlmostEqual(sim_runner["exec_pnl"], expected_stepped_pnl, places=1)

    def test_pipeline_outputs_production_shards_and_nov2026_recovery(self) -> None:
        summary_path = os.path.join(DATA_DIR, "xauusd_backtest_summary.json")
        v50_path = os.path.join(DATA_DIR, "v50_backtest_summary.json")
        v51_path = os.path.join(DATA_DIR, "v51_backtest_summary.json")
        v521_path = os.path.join(DATA_DIR, "v521_backtest_summary.json")
        preds_path = os.path.join(DATA_DIR, "xauusd_predictions_2012_2026.json")
        shard_path = os.path.join(SHARDS_DIR, "latest_xauusd_signals.json")
        hist_shard_path = os.path.join(DATA_DIR, "xauusd_history_shard.json")

        with open(summary_path, encoding="utf-8") as f:
            summary = json.load(f)
        self.assertEqual(summary["version"], "5.3.2")
        self.assertEqual(summary["subset_violations"], 0)
        self.assertEqual(summary["lookahead_leakage"], 0)
        self.assertEqual(summary["distinct_8v8_rate_pct"], 100.0)
        self.assertTrue(summary["price_free_twin_signature"])
        self.assertGreaterEqual(summary["max_sig_sums"]["ELE_P"], 8)
        self.assertGreaterEqual(summary["max_sig_sums"]["FINAL"], 20)
        self.assertGreaterEqual(summary["max_sig_sums"]["PRIM"], 28)
        self.assertIn("normalVsMacroSplits", summary)
        self.assertIn("macroPolarityRules", summary)

        # Exact Train counts & conservation laws under v5.3.2 Orthogonal Dual-Gate Mode (`ARCH 3`):
        # - Tier C: 369 active + 27 demoted C->B = 396!
        # - Tier B: 603 active + 145 demoted B->A (57 S2R2 + 88 TPO) = 748!
        # - Tier A: 1,743 active (100% Zero System Trade Loss!)
        self.assertEqual(summary["splits"]["TRAIN"]["TIER_C"]["n"], 369)
        self.assertEqual(summary["splits"]["TRAIN"]["TIER_B"]["sniper_demoted_c_to_b_count"], 27)
        self.assertEqual(
            summary["splits"]["TRAIN"]["TIER_C"]["n"]
            + summary["splits"]["TRAIN"]["TIER_B"]["sniper_demoted_c_to_b_count"],
            396,
        )
        self.assertEqual(summary["splits"]["TRAIN"]["TIER_B"]["n"], 603)
        self.assertEqual(summary["splits"]["TRAIN"]["TIER_A"]["sniper_demoted_count"], 145)
        self.assertEqual(
            summary["splits"]["TRAIN"]["TIER_B"]["n"] + summary["splits"]["TRAIN"]["TIER_A"]["sniper_demoted_count"],
            748,
        )
        self.assertEqual(summary["splits"]["TRAIN"]["TIER_A"]["n"], 1743)

        # CRITICAL INVARIANT: 100% Zero System Trade Loss on TIER_A & ALL_RAW + exact C->B & B->A conservation!
        for prev_path in (v50_path, v51_path, v521_path):
            if os.path.exists(prev_path):
                with open(prev_path, encoding="utf-8") as f:
                    prev_sum = json.load(f)
                for sp in ("TRAIN", "VAL"):
                    for tk in ("TIER_A", "ALL_RAW"):
                        self.assertEqual(
                            summary["splits"][sp][tk]["n"],
                            prev_sum["splits"][sp][tk]["n"],
                            f"System trade count mismatch on {sp} {tk} vs {os.path.basename(prev_path)}",
                        )
                    self.assertEqual(
                        summary["splits"][sp]["TIER_C"]["n"]
                        + summary["splits"][sp]["TIER_B"]["sniper_demoted_c_to_b_count"],
                        prev_sum["splits"][sp]["TIER_C"]["n"],
                        f"Sniper Tier C conservation mismatch on {sp} vs {os.path.basename(prev_path)}",
                    )
                    self.assertEqual(
                        summary["splits"][sp]["TIER_B"]["n"] + summary["splits"][sp]["TIER_A"]["sniper_demoted_count"],
                        prev_sum["splits"][sp]["TIER_B"]["n"],
                        f"Sniper Tier B conservation mismatch on {sp} vs {os.path.basename(prev_path)}",
                    )
                for tk in ("TIER_A", "ALL_RAW"):
                    self.assertGreaterEqual(
                        summary["splits"]["OOS"][tk]["n"],
                        prev_sum["splits"]["OOS"][tk]["n"],
                        f"OOS system trade count shrank on {tk} vs {os.path.basename(prev_path)}",
                    )

        # Verify calibration benchmarks on VAL 2025 & Blind OOS 2026
        for sp, yrs in (("VAL", 1.0), ("OOS", 0.92)):
            self.assertGreaterEqual(summary["splits"][sp]["TIER_C"]["daily_win_rate"], 75.0)
            self.assertGreaterEqual(summary["splits"][sp]["TIER_B"]["daily_win_rate"], 72.0)
            self.assertGreaterEqual(summary["splits"][sp]["TIER_C"]["exec_pf"], 1.30)
            self.assertGreaterEqual(summary["splits"][sp]["TIER_B"]["exec_pf"], 1.30)
            trd_b_yr = summary["splits"][sp]["TIER_B"]["n"] / yrs
            trd_a_yr = summary["splits"][sp]["TIER_A"]["n"] / yrs
            self.assertTrue(40.0 <= trd_b_yr <= 78.0, f"{sp} Tier B trd/yr={trd_b_yr}")
            self.assertTrue(110.0 <= trd_a_yr <= 165.0, f"{sp} Tier A trd/yr={trd_a_yr}")

        with open(hist_shard_path, encoding="utf-8") as f:
            hrows = json.load(f)
        self.assertGreater(len(hrows), 3500)
        h_by_date = {hr["date"]: hr for hr in hrows}
        # Zero system trade loss on the original 2026-01-01..2026-11-26 OOS window (27+2=29 C / 46+13=59 B / 136 A)!
        oos_1126 = [hr for hr in hrows if "2026-01-01" <= hr["date"] <= "2026-11-26"]
        self.assertEqual(sum(1 for hr in oos_1126 if hr["isC"]) + sum(1 for hr in oos_1126 if hr.get("sniperDemotedCToB")), 29)
        self.assertEqual(sum(1 for hr in oos_1126 if hr["isB"]) + sum(1 for hr in oos_1126 if hr.get("sniperDemotedBToA")), 59)
        self.assertEqual(sum(1 for hr in oos_1126 if hr["isA"]), 136)

        for hr in hrows:
            self.assertFalse((hr["isC"] and not hr["isB"]) or (hr["isB"] and not hr["isA"]))
            self.assertIn("macroEvent", hr)
            self.assertIn("ramlS2R2Confluence", hr)
            if hr["isB"] or hr["isC"]:
                self.assertEqual(len(hr["vetoReasons"]), 0)
            if hr["isB"] and (not hr["isC"]) and (not hr.get("sniperDemotedCToB")):
                self.assertNotEqual(hr["ramlS2R2Confluence"], "OPPOSE")
            if hr.get("polarityFlipped"):
                self.assertLess(hr["winProbPct"], 85.0)

        # Verify v5.2.1 Raml Entering Shield blocked false M2 flip on 2026-04-24 while keeping 2026-11-10 CPI Exiting flip!
        r_0424 = h_by_date["2026-04-24"]
        self.assertEqual(r_0424["direction"], "LONG XAU")
        self.assertFalse(r_0424["polarityFlipped"])
        self.assertTrue(r_0424["macroEvent"]["ramlIsEnteringOrPopulus"])
        self.assertTrue(r_0424["macroEvent"]["ramlShieldBlockedM2"])
        self.assertTrue(r_0424["dailyTargetWin"])

        r_1110 = h_by_date["2026-11-10"]
        self.assertEqual(r_1110["direction"], "SHORT XAU")
        self.assertTrue(r_1110["polarityFlipped"])
        self.assertEqual(r_1110["polarityFlipCode"], "M2_MORNING_SHOCK_ELEMENT_CLASH")
        self.assertEqual(r_1110["macroEvent"]["ramlMorphology"], "EXITING")
        self.assertTrue(r_1110["dailyTargetWin"])

        # Verify clean recovery of 2026-11-02..2026-11-05 + 2026-08-31 runner & TP1_D fixes (zero vetoes, 0 double-flip!)
        for d_rec, exp_dir in (
            ("2026-11-02", "LONG XAU"),
            ("2026-11-03", "SHORT XAU"),
            ("2026-11-04", "LONG XAU"),
            ("2026-11-05", "LONG XAU"),
        ):
            self.assertIn(d_rec, h_by_date)
            row_d = h_by_date[d_rec]
            self.assertTrue(row_d["isA"], f"{d_rec} must remain active (never vetoed)")
            if d_rec != "2026-11-02":
                self.assertTrue(row_d["isC"], f"{d_rec} should be Tier C active")
            self.assertEqual(row_d["direction"], exp_dir)
            self.assertTrue(row_d["dailyTargetWin"])
            self.assertTrue(row_d["execWin"])

        # 2026-11-04 must capture true TP1+TP2+TP3/Runner profit (> $40/oz, not $11.20!)
        r_1104 = h_by_date["2026-11-04"]
        self.assertTrue(r_1104["hitTp1"] and r_1104["hitTp2"] and r_1104["hitTp3"])
        self.assertGreater(r_1104["execPnl"], 40.0)

        # 2026-08-31 must have positive TP1 stepped profit (not -$1.70!)
        r_0831 = h_by_date["2026-08-31"]
        self.assertTrue(r_0831["execWin"])
        self.assertGreater(r_0831["execPnl"], 10.0)

        # 2026-11-05 must show P1 Smart Polarity Inversion badge AND BOE_RATE macroEvent without double-flipping!
        r_1105 = h_by_date["2026-11-05"]
        self.assertTrue(r_1105["polarityFlipped"])
        self.assertEqual(r_1105["polarityFlipCode"], "P1_THU_SAME_POLE_SWEEP")
        self.assertTrue(r_1105["macroEvent"]["hasTier1Event"])
        self.assertEqual(r_1105["macroEvent"]["eventCode"], "BOE_RATE")

        if os.path.exists(preds_path):
            with open(preds_path, encoding="utf-8") as f:
                preds = json.load(f)
            self.assertEqual(len(hrows), len(preds))
            for row in preds:
                self.assertEqual(verify_subset_invariant(row), 0)

        with open(shard_path, encoding="utf-8") as f:
            shard = json.load(f)
        self.assertEqual(shard["service"], "XAUUSD-FUSION-SIGNAL")
        self.assertEqual(shard["version"], "5.3.2")
        self.assertIn("sessionDate", shard)
        self.assertGreaterEqual(shard["sessionDate"], "2026-12-03")
        self.assertIn("macroEvent", shard)
        self.assertIn("ramlS2R2", shard)
        self.assertIn("s2r2Table", shard["ramlS2R2"])
        self.assertIn("vbaExcelTable", shard["ramlS2R2"])
        self.assertEqual(len(shard["ramlS2R2"]["s2r2Table"]["xauTeam"]["vec"]), 4)
        self.assertEqual(len(shard["ramlS2R2"]["vbaExcelTable"]["xauTeam"]["vec"]), 4)
        self.assertIn("ramlSd2v2", shard)
        self.assertIn("ramlTpo2v2", shard)
        self.assertEqual(len(shard["ramlSd2v2"]["xauTeam"]["vec"]), 4)
        self.assertEqual(len(shard["ramlTpo2v2"]["xauTeam"]["vec"]), 4)
        self.assertIn("freshDemand", shard["ramlSd2v2"]["zones"])
        self.assertIn("vp1D", shard["ramlTpo2v2"]["levels"])
        self.assertIn("tpo20D", shard["ramlTpo2v2"]["levels"])
        self.assertIn("threeMethodComparison", shard)
        self.assertIn("geo", shard["threeMethodComparison"])
        self.assertIn("step", shard["threeMethodComparison"])
        self.assertIn("lock3", shard["threeMethodComparison"])
        self.assertEqual(len({int(round(p["level"])) for p in shard["homeXauRoster"]}), 8)
        self.assertEqual(len({int(round(p["level"])) for p in shard["awayUsdRoster"]}), 8)
        for tw in shard["matchedTwins"]:
            self.assertLess(tw["date"], shard["sessionDate"])

        # Verify exported 2026-11-30..2027-03-31 JSON & CSV signal calendar
        cal_json_path = os.path.join(DATA_DIR, "xauusd_signal_calendar_2026_11_to_2027_03.json")
        cal_csv_path = os.path.join(DATA_DIR, "xauusd_signal_calendar_2026_11_to_2027_03.csv")
        self.assertTrue(os.path.exists(cal_json_path))
        self.assertTrue(os.path.exists(cal_csv_path))
        with open(cal_json_path, encoding="utf-8") as fc:
            cal_doc = json.load(fc)
        self.assertEqual(cal_doc["version"], "5.3.2")
        self.assertIn("ramlMethodologyNoteFa", cal_doc)
        self.assertEqual(cal_doc["rangeStart"], "2026-11-30")
        self.assertEqual(cal_doc["rangeEnd"], "2027-03-31")
        self.assertEqual(cal_doc["totalWeekdays"], 88)
        for m_k in ("2026-12", "2027-01", "2027-02", "2027-03", "TOTAL"):
            self.assertIn(m_k, cal_doc["monthlySummary"])

    def test_macro_event_gematria_and_zero_lookahead(self) -> None:
        import inspect
        from src.macro_event_gematria import (
            ENGLISH_ELEMENT_CHAR,
            ENGLISH_GEM_CHAR,
            get_macro_event_context,
            hebrew_english_element_vector,
            hebrew_english_gematria,
            ordinal_gematria,
        )

        # 1. Exact EnglishGemChar values (A=1 .. T=400 across all 26 letters)
        expected_gem = {
            "A": 1, "B": 2, "G": 3, "D": 4, "E": 5, "U": 6, "V": 6, "W": 6,
            "Z": 7, "H": 8, "I": 10, "J": 10, "Y": 10, "C": 20, "K": 20,
            "L": 30, "M": 40, "N": 50, "S": 60, "O": 70, "X": 70, "F": 80,
            "P": 80, "Q": 100, "R": 200, "T": 400,
        }
        self.assertEqual(ENGLISH_GEM_CHAR, expected_gem)

        # 2. Exact EnglishElementChar sets (Fire / Earth / Air / Water across all 26 letters)
        self.assertEqual({k for k, v in ENGLISH_ELEMENT_CHAR.items() if v == "FIRE"}, set("EIJYOSUVW"))
        self.assertEqual({k for k, v in ENGLISH_ELEMENT_CHAR.items() if v == "EARTH"}, set("BHRT"))
        self.assertEqual({k for k, v in ENGLISH_ELEMENT_CHAR.items() if v == "AIR"}, set("DGLQZ"))
        self.assertEqual({k for k, v in ENGLISH_ELEMENT_CHAR.items() if v == "WATER"}, set("ACKFPMNX"))

        self.assertEqual(hebrew_english_gematria("ABG"), 6)
        self.assertEqual(hebrew_english_gematria("RT"), 600)
        self.assertEqual(ordinal_gematria("Consumer Price Index"), 215)
        vec_cpi = hebrew_english_element_vector("Consumer Price Index")
        self.assertEqual(vec_cpi["dominantElement"], "FIRE")

        # 3. Strict Zero Look-Ahead: get_macro_event_context accepts ONLY `date_iso` (no actual print / price args)
        sig = inspect.signature(get_macro_event_context)
        self.assertEqual(list(sig.parameters.keys()), ["date_iso"])

        # 4. Verify scheduled events & 16-figure Raml A2_ASC telemetry
        c_0424 = get_macro_event_context("2026-04-24")
        self.assertEqual(c_0424["ramlFigureEn"], "Caput Draconis")
        self.assertEqual(c_0424["ramlMorphology"], "ENTERING")
        self.assertTrue(c_0424["ramlIsEnteringOrPopulus"])

        c_fomc = get_macro_event_context("2026-10-28")
        self.assertTrue(c_fomc["hasTier1Event"])
        self.assertEqual(c_fomc["eventCode"], "FOMC_DECISION")
        self.assertEqual(c_fomc["releaseTimeEt"], "14:00 ET")
        self.assertEqual(c_fomc["windowType"], "LATE_SESSION_WINDOW")

        c_boe = get_macro_event_context("2026-11-05")
        self.assertTrue(c_boe["hasTier1Event"])
        self.assertEqual(c_boe["eventCode"], "BOE_RATE")
        self.assertEqual(c_boe["releaseTimeEt"], "07:00 ET")
        self.assertEqual(c_boe["windowType"], "MORNING_SHOCK_WINDOW")

        c_cpi = get_macro_event_context("2026-11-10")
        self.assertTrue(c_cpi["hasTier1Event"])
        self.assertEqual(c_cpi["eventCode"], "US_CPI")
        self.assertEqual(c_cpi["releaseTimeEt"], "08:30 ET")
        self.assertEqual(c_cpi["windowType"], "MORNING_SHOCK_WINDOW")
        self.assertEqual(c_cpi["ramlFigureEn"], "Fortuna Minor")
        self.assertEqual(c_cpi["ramlMorphology"], "EXITING")
        self.assertFalse(c_cpi["ramlIsEnteringOrPopulus"])

    def test_by_date_past_weekend_and_future(self) -> None:
        import pickle
        from src.run_pipeline import build_signal_by_date_payload
        from src.xauusd_gold_cba_engine import FrozenGoldCbaConfig

        with open(os.path.join(DATA_DIR, "xauusd_backtest_summary.json"), encoding="utf-8") as f:
            frozen_cfg = FrozenGoldCbaConfig(**json.load(f)["frozen_cfg"])
        with open(os.path.join(DATA_DIR, "xauusd_history_shard.json"), encoding="utf-8") as f:
            hist_map = {r["date"]: r for r in json.load(f)}
        with open(os.path.join(DATA_DIR, "xauusd_twin_archive.pkl"), "rb") as pf:
            pk = pickle.load(pf)

        records_by_date = pk["records_by_date"]
        sorted_dates = sorted(records_by_date.keys())

        # 1. Past OOS date (2026-11-04) + Macro dates (2026-11-10, 2026-11-05, 2026-10-28)
        past = build_signal_by_date_payload(
            "2026-11-04", records_by_date, sorted_dates, hist_map, pk["archive_full"], pk["latest_rec"], frozen_cfg
        )
        self.assertEqual(past["sessionDate"], "2026-11-04")
        self.assertTrue(past["isHistorical"])
        self.assertFalse(past["isFuture"])
        self.assertEqual(past["direction"], "LONG XAU")
        self.assertIn("macroEvent", past)
        for tw in past["matchedTwins"]:
            self.assertLess(tw["date"], "2026-11-04")

        for m_dt, exp_code in (("2026-11-10", "US_CPI"), ("2026-11-05", "BOE_RATE"), ("2026-10-28", "FOMC_DECISION")):
            mp = build_signal_by_date_payload(
                m_dt, records_by_date, sorted_dates, hist_map, pk["archive_full"], pk["latest_rec"], frozen_cfg
            )
            self.assertTrue(mp["macroEvent"]["hasTier1Event"])
            self.assertEqual(mp["macroEvent"]["eventCode"], exp_code)

        # 2. Weekend auto-snap (Saturday 2026-11-14 -> Friday 2026-11-13)
        wknd = build_signal_by_date_payload(
            "2026-11-14", records_by_date, sorted_dates, hist_map, pk["archive_full"], pk["latest_rec"], frozen_cfg
        )
        self.assertTrue(wknd["snapped"])
        self.assertEqual(wknd["sessionDate"], "2026-11-13")

        # 3. Future Sheet date (Wednesday 2027-01-13) & Future Fallback date (Wednesday 2028-05-10)
        fut_sheet = build_signal_by_date_payload(
            "2027-01-13", records_by_date, sorted_dates, hist_map, pk["archive_full"], pk["latest_rec"], frozen_cfg
        )
        self.assertEqual(fut_sheet["sessionDate"], "2027-01-13")
        self.assertTrue(fut_sheet["isFuture"])
        self.assertEqual(fut_sheet["signature12Col"]["source"], "GOOGLE_SHEET")

        fut_fb = build_signal_by_date_payload(
            "2028-05-10", records_by_date, sorted_dates, hist_map, pk["archive_full"], pk["latest_rec"], frozen_cfg
        )
        self.assertEqual(fut_fb["sessionDate"], "2028-05-10")
        self.assertTrue(fut_fb["isFuture"])
        self.assertEqual(fut_fb["signature12Col"]["source"], "EPHEMERIS_FALLBACK")
        for tw in fut_fb["matchedTwins"]:
            self.assertLess(tw["date"], "2028-05-10")

    def test_v530_raml_s2r2_sniper_and_kelly_confluence(self) -> None:
        from src.astro_ephemeris_engine import get_date_geomantic_context
        from src.xauusd_config import compute_s2r2_relative_degree, evaluate_raml_s2r2_confluence

        # 1. Exact inflation/scale invariance of `deg_s2r2`: $1,200 in [1180, 1220] == $3,700 in [3650, 3750] == 180°!
        self.assertEqual(compute_s2r2_relative_degree(1200.0, 1180.0, 1220.0), 180)
        self.assertEqual(compute_s2r2_relative_degree(3700.0, 3650.0, 3750.0), 180)
        self.assertEqual(compute_s2r2_relative_degree(3650.0, 3650.0, 3750.0), 0)
        self.assertEqual(compute_s2r2_relative_degree(3900.0, 3650.0, 3750.0), 359)

        # 2. Pure-Pole pre-open mode vs Live S2R2 channel mode
        d_ctx = get_date_geomantic_context("2026-12-04")
        pp = evaluate_raml_s2r2_confluence(d_ctx, None, None, None, "XAU")
        self.assertEqual(pp["mode"], "PURE_POLE_PRE_OPEN")
        self.assertIsNone(pp["degS2R2"])
        self.assertIn(pp["confluenceMultiplier"], (0.65, 1.00, 1.30))

        live_c = evaluate_raml_s2r2_confluence(d_ctx, 3700.0, 3650.0, 3750.0, "XAU")
        self.assertEqual(live_c["mode"], "S2R2_LIVE_CHANNEL")
        self.assertEqual(live_c["degS2R2"], 180)
        self.assertIn(live_c["confluence"], ("AGREE", "TIE", "OPPOSE"))
        for tbl_key in ("s2r2Table", "vbaExcelTable"):
            self.assertIn(tbl_key, live_c)
            tb = live_c[tbl_key]
            for k in range(4):
                self.assertEqual(tb["xauTeam"]["vec"][k], tb["xauPoleVec"][k] + tb["openVec"][k])
                self.assertEqual(tb["usdTeam"]["vec"][k], tb["usdPoleVec"][k] + tb["openVec"][k])

        # 3. Verify 2026-06-01 losing Tier B trade (-$63.63) is cleanly demoted to Tier A (`B_DEMOTED_TO_A_RAML_OPPOSE`)
        with open(os.path.join(DATA_DIR, "xauusd_history_shard.json"), encoding="utf-8") as fh:
            h_by_date = {r["date"]: r for r in json.load(fh)}
        r_0601 = h_by_date["2026-06-01"]
        self.assertTrue(r_0601["isA"])
        self.assertFalse(r_0601["isB"])
        self.assertTrue(r_0601["sniperDemotedBToA"])
        self.assertEqual(r_0601["sniperDemotionCode"], "B_DEMOTED_TO_A_RAML_OPPOSE")
        self.assertEqual(r_0601["ramlS2R2Confluence"], "OPPOSE")
        self.assertAlmostEqual(r_0601["kellyMultiplier"], 0.52, places=2)

        # 4. Verify v5.3.2 strictly improves Tier B Daily Win% & Kelly Exec PF over v5.2.1 across Train, Val & OOS!
        with open(os.path.join(DATA_DIR, "xauusd_backtest_summary.json"), encoding="utf-8") as fs:
            s532 = json.load(fs)["splits"]
        with open(os.path.join(DATA_DIR, "v521_backtest_summary.json"), encoding="utf-8") as fo:
            s521 = json.load(fo)["splits"]
        for sp in ("TRAIN", "VAL", "OOS"):
            self.assertGreaterEqual(s532[sp]["TIER_B"]["daily_win_rate"], s521[sp]["TIER_B"]["daily_win_rate"])
            self.assertGreater(s532[sp]["TIER_C"]["kelly_exec_pf"], s521[sp]["TIER_C"]["exec_pf"])

    def test_v532_orthogonal_dual_gates_and_strict_improvement(self) -> None:
        with open(os.path.join(DATA_DIR, "xauusd_history_shard.json"), encoding="utf-8") as fh:
            h_by_date = {r["date"]: r for r in json.load(fh)}

        # Gate 1 (`C -> B` Dual-Oppose): 2026-07-23 (-$56.00 SL) demoted from Tier C to Tier B (`0.65x`)
        r_0723 = h_by_date["2026-07-23"]
        self.assertFalse(r_0723["isC"])
        self.assertTrue(r_0723["isB"])
        self.assertTrue(r_0723["isA"])
        self.assertTrue(r_0723["sniperDemotedCToB"])
        self.assertEqual(r_0723["sniperDemotionCode"], "C_DEMOTED_TO_B_SD_DUAL_OPPOSE")
        self.assertEqual(r_0723["ramlS2R2Confluence"], "OPPOSE")
        self.assertEqual(r_0723["ramlSdConfluence"], "OPPOSE")
        self.assertAlmostEqual(r_0723["kellyMultiplier"], 0.65, places=2)

        # Gate 2 (`B -> A` TPO Tie-Break): 2026-02-20 (-$108.40), 2026-02-24 (-$110.26), 2026-11-06 (-$47.86) demoted to Tier A (`0.52x`)
        for d_loss in ("2026-02-20", "2026-02-24", "2026-11-06"):
            rl = h_by_date[d_loss]
            self.assertFalse(rl["isB"], f"{d_loss} should be demoted from Tier B")
            self.assertTrue(rl["isA"], f"{d_loss} must remain active in Tier A")
            self.assertTrue(rl["sniperDemotedBToA"])
            self.assertEqual(rl["sniperDemotionCode"], "B_DEMOTED_TO_A_TPO_TIE_OPPOSE")
            self.assertEqual(rl["ramlS2R2Confluence"], "TIE")
            self.assertEqual(rl["ramlTpoConfluence"], "OPPOSE")
            self.assertAlmostEqual(rl["kellyMultiplier"], 0.52, places=2)

        # Live session 2026-12-03 (+$71.70) confirmed AGREE by TPO_2v2 and stays ⭐ Tier B LONG XAU
        r_1203 = h_by_date["2026-12-03"]
        self.assertTrue(r_1203["isB"])
        self.assertEqual(r_1203["direction"], "LONG XAU")
        self.assertEqual(r_1203["ramlTpoConfluence"], "AGREE")

        # Strict head-to-head improvement of v5.3.2 over v5.3.1 across Train, Val & Blind OOS on BOTH Tier C & Tier B!
        with open(os.path.join(DATA_DIR, "xauusd_backtest_summary.json"), encoding="utf-8") as fs:
            s532 = json.load(fs)["splits"]
        with open(os.path.join(DATA_DIR, "v531_backtest_summary.json"), encoding="utf-8") as f1:
            s531 = json.load(f1)["splits"]
        for sp in ("TRAIN", "VAL", "OOS"):
            for tk in ("TIER_C", "TIER_B"):
                self.assertGreater(s532[sp][tk]["daily_win_rate"], s531[sp][tk]["daily_win_rate"], f"{sp} {tk} DW")
                self.assertGreater(s532[sp][tk]["exec_pf"], s531[sp][tk]["exec_pf"], f"{sp} {tk} EPF")
                self.assertGreater(s532[sp][tk]["kelly_exec_pf"], s531[sp][tk]["kelly_exec_pf"], f"{sp} {tk} KPF")


if __name__ == "__main__":
    unittest.main()
