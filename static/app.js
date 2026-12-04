(() => {
  "use strict";

  const ELEM_META = {
    FIRE: { fa: "آتش", icon: "🔥", code: "FIRE" },
    AIR: { fa: "هوا", icon: "💨", code: "AIR" },
    WATER: { fa: "💧 آب".replace("💧 ", ""), icon: "💧", code: "WATER" },
    EARTH: { fa: "خاک", icon: "🌍", code: "EARTH" },
  };

  const WEEKDAY_FA = {
    Monday: "دوشنبه",
    Tuesday: "سه‌شنبه",
    Wednesday: "چهارشنبه",
    Thursday: "پنج‌شنبه",
    Friday: "جمعه",
    Saturday: "شنبه",
    Sunday: "یک‌شنبه",
  };

  const REGIME_FA = {
    STRONG_BULL: "روند صعودی قوی (STRONG_BULL)",
    STRONG_BEAR: "روند نزولی قوی (STRONG_BEAR)",
    NEUTRAL: "تعادل / رنج (NEUTRAL)",
  };

  const state = {
    todayPayload: null,
    summaryPayload: null,
    activeCard: null,
    liveDate: "",
    nextPreviewDate: "",
    prevNavDate: "",
    nextNavDate: "",
    twinsExpanded: true,
    ledgerTier: "ALL",
    ledgerSplit: "VAL_OOS",
    ledgerDay: "ALL",
    ledgerQuery: "",
    searchDebounce: null,
  };

  const $ = (id) => document.getElementById(id);

  function fmtUsd(val) {
    if (val === null || val === undefined || Number.isNaN(Number(val))) return "$--";
    return "$" + Number(val).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }

  function fmtSignedUsd(val) {
    if (val === null || val === undefined || Number.isNaN(Number(val))) return "$0.00";
    const n = Number(val);
    const sign = n > 0 ? "+" : n < 0 ? "-" : "";
    return `${sign}$${Math.abs(n).toFixed(2)}`;
  }

  function showToast(msg) {
    const el = $("toast-banner");
    if (!el) return;
    el.textContent = msg;
    el.classList.remove("hidden");
    window.clearTimeout(el._timer);
    el._timer = window.setTimeout(() => el.classList.add("hidden"), 4800);
  }

  function syncHeaderSelectionUI(card) {
    if (!card) return;
    const curDate = card.sessionDate || "";
    const picker = $("session-date-picker");
    if (picker && curDate) {
      picker.value = curDate;
    }

    state.prevNavDate = card.prevSessionDate || "";
    state.nextNavDate = card.nextSessionDate || "";

    const tabLive = $("tab-live-session");
    const tabNext = $("tab-next-session");
    const isLive = curDate === state.liveDate && !card.isFuture;
    const isNextPreview = curDate === state.nextPreviewDate && Boolean(card.isFuture);

    tabLive.classList.toggle("active", isLive);
    tabLive.setAttribute("aria-selected", String(isLive));
    tabNext.classList.toggle("active", isNextPreview);
    tabNext.setAttribute("aria-selected", String(isNextPreview));

    // Highlight matching row in History Ledger if visible
    document.querySelectorAll("#tbody-history-ledger tr.clickable-ledger-row").forEach((tr) => {
      tr.classList.toggle("selected-ledger-row", tr.dataset.date === curDate);
    });
  }

  function renderBenchmarkStrip(summary) {
    if (!summary || !summary.splits) return;

    const fillCard = (containerId, splitObj) => {
      const container = $(containerId);
      if (!container || !splitObj) return;
      const tiers = [
        ["TIER_C", "👑 Tier C"],
        ["TIER_B", "⭐ Tier B"],
        ["TIER_A", "🟢 Tier A"],
      ];
      container.innerHTML = tiers
        .map(([tk, label]) => {
          const m = splitObj[tk] || {};
          const dWr = Number(m.daily_win_rate ?? m.win_rate ?? 0).toFixed(1);
          const sWr = Number(m.exec_win_rate ?? 0).toFixed(1);
          const dPf = Number(m.daily_pf ?? m.pf ?? 0).toFixed(2);
          const sPf = Number(m.exec_pf ?? 0).toFixed(2);
          const n = m.n ?? 0;
          const exp = fmtSignedUsd(m.exec_exp_usd ?? m.expectancy_usd ?? 0);
          return `
            <div class="bench-tier-cell">
              <span class="bt-lbl ltr-num">${label} (n=${n})</span>
              <div class="bt-dual-row">
                <strong class="bt-daily-wr ltr-num" title="برد هدف روزانه بدون استاپ تنگ (KXGOLDPERP)">${dWr}%</strong>
                <span class="bt-step-wr ltr-num" title="برد اجرایی با استاپ پله‌ای 0.85 ATR">SL: ${sWr}%</span>
              </div>
              <span class="bt-meta ltr-num">PF ${dPf}/${sPf} • ${exp}</span>
            </div>
          `;
        })
        .join("");
    };

    fillCard("bench-oos-grid", summary.splits.OOS);
    fillCard("bench-val-grid", summary.splits.VAL);
    fillCard("bench-train-grid", summary.splits.TRAIN);

    $("inv-subset").textContent = `✓ سلسله‌مراتب C ⊂ B ⊂ A (خطا: ${summary.subsetViolations ?? 0})`;
    $("inv-leakage").textContent = `✓ نشت داده آینده: ${summary.lookAheadLeakage ?? 0} (Zero-Leakage)`;
    $("inv-distinct").textContent = `✓ تمایز راستر ۸×۸: ${summary.distinct8v8RosterPct ?? 100}٪`;
    const ms = summary.max_sig_sums || {};
    $("inv-pricefree").textContent = summary.priceFreeTwinSignature
      ? `✓ ماتریس غنی شیت ۱۲ ستونی (PRIM ${ms.PRIM ?? 32} / FINAL ${ms.FINAL ?? 24} / ELE-P ${ms.ELE_P ?? 10})`
      : "⚠ بررسی امضای ۱۲ ستونی";
  }

  function renderOutcomeOrFutureBanner(card) {
    const banner = $("hero-outcome-banner");
    if (!banner || !card) return;

    banner.className = "hero-outcome-banner";
    if (card.isFuture) {
      banner.classList.add("future-banner");
      const note =
        card.futureProjectionNoteFa ||
        `پیشبینی تاریخ آتی (${card.sessionDate}) — ماتریس ۱۲ ستونی شیت طلا و انتخابگر هوشمند ۳ روشه برای این تاریخ محاسبه شده‌اند.`;
      banner.innerHTML = `
        <div class="outcome-banner-main">
          <strong>🔮 پیشبینی تاریخ آتی</strong>
          <span>${note}</span>
        </div>
      `;
      return;
    }

    if (card.isHistorical && card.hitOutcome) {
      const isActionable = Boolean(card.isA);
      const isDailyWin = Boolean(card.dailyTargetWin);
      const isExecWin = Boolean(card.execWin);
      banner.classList.add(!isActionable ? "hold-banner" : isDailyWin ? "win-banner" : "loss-banner");
      const chipCls = !isActionable ? "hold" : isExecWin ? "win" : "loss";
      const dailyChip = !isActionable
        ? `<span class="outcome-chip hold">HOLD</span>`
        : isDailyWin
        ? `<span class="outcome-chip win">✓ برد روزانه (${fmtSignedUsd(card.dailyTargetPnl ?? card.rawClosePnl ?? 0)})</span>`
        : `<span class="outcome-chip loss">✗ باخت روزانه (${fmtSignedUsd(card.dailyTargetPnl ?? card.rawClosePnl ?? 0)})</span>`;
      const execPnlStr =
        isActionable && card.execPnl !== null && card.execPnl !== undefined
          ? fmtSignedUsd(card.execPnl)
          : "بدون ورود ($0.00)";
      const moveStr =
        card.actualMove !== null && card.actualMove !== undefined
          ? `${fmtSignedUsd(card.actualMove)} (${card.actualDir || "FLAT"})`
          : "—";
      const rangeStr =
        card.actualHigh !== undefined && card.actualLow !== undefined
          ? `High ${fmtUsd(card.actualHigh)} / Low ${fmtUsd(card.actualLow)} / Close ${fmtUsd(card.actualClose)}`
          : "";

      banner.innerHTML = `
        <div class="outcome-banner-main">
          <strong>نتیجه واقعی سشن (${card.sessionDate}):</strong>
          ${dailyChip}
          <span class="outcome-chip ${chipCls}">پله‌ای: ${card.hitOutcome}</span>
          <span>سود/زیان استاپ پله‌ای: <strong class="ltr-num ${!isActionable ? "" : isExecWin ? "pos-res" : "neg-res"}">${execPnlStr}</strong></span>
        </div>
        <div class="outcome-banner-details">
          <span>حرکت واقعی بازار: <strong class="ltr-num">${moveStr}</strong></span>
          ${rangeStr ? `<span class="ltr-num">${rangeStr}</span>` : ""}
        </div>
      `;
      return;
    }

    banner.classList.add("hidden");
  }

  function renderMacroEventRow(card) {
    const rowEl = $("hero-macro-event-row");
    const txtEl = $("hero-macro-event-text");
    const bdgEl = $("hero-macro-event-badges");
    if (!rowEl || !txtEl || !bdgEl) return;

    const mev = card.macroEvent || {};
    rowEl.classList.remove("regular", "tier1", "macro-flipped");

    if (!mev.hasTier1Event) {
      rowEl.classList.add("regular");
      txtEl.textContent =
        mev.phaseAlignmentFa ||
        "📅 تقویم کلان: روز عادی بازار (بدون شوک خبری درجه ۱ — رژیم خالص همزادها)";
      bdgEl.innerHTML = `<span class="macro-pill calm">بدون خبر درجه ۱</span>`;
      return;
    }

    const isMacroFlip = Boolean(mev.macroFlipApplied) || String(card.polarityFlipCode || "").startsWith("M");
    rowEl.classList.add(isMacroFlip ? "macro-flipped" : "tier1");

    const bias = mev.releaseAstroBias || "NEUTRAL";
    const statusFa =
      mev.statusFa ||
      (bias === "XAU" ? "همفاز با طلا" : bias === "USD" ? "همفاز با USD" : "متعادل / خنثی");
    const domMeta = ELEM_META[mev.hebrewDominantElement] || { icon: "✨", fa: mev.hebrewDominantElement || "" };
    const arcMeta = ELEM_META[mev.arcanaElement] || { icon: "🔮", fa: mev.arcanaElement || "" };

    const ramlSeg = mev.ramlFigureFa
      ? ` • شکل رمل: <strong>${mev.ramlFigureFa}</strong> (<span class="ltr-num">${mev.ramlDots || ""}</span> • ${mev.ramlMorphologyFa || mev.ramlMorphology || ""})`
      : "";

    txtEl.innerHTML =
      `📅 رویداد کلان امروز: <strong>${mev.eventNameFa || mev.eventNameEn}</strong> ` +
      `(<span class="ltr-num">${mev.releaseTimeEt || ""}</span>) • ` +
      `جماتریای عبری: <strong class="ltr-num">${mev.hebrewGematria ?? 0}</strong> (${domMeta.icon} ${domMeta.fa}) / ` +
      `ابجد آرکانا: <strong class="ltr-num">${mev.ordinalGematria ?? 0} → #${mev.arcanaNumber ?? 1}</strong> (${arcMeta.icon} ${arcMeta.fa})` +
      `${ramlSeg} • ` +
      `وضعیت: <strong>${statusFa}</strong>`;

    const chips = [
      `<span class="macro-pill code ltr-num">📰 ${mev.eventCode}</span>`,
      `<span class="macro-pill bias-${bias.toLowerCase()}">${statusFa}</span>`,
    ];
    if (mev.ramlFigureFa) {
      chips.push(`<span class="macro-pill calm">🎲 ${mev.ramlFigureFa}</span>`);
    }
    if (mev.ramlShieldBlockedM2) {
      chips.unshift(`<span class="macro-pill bias-xau">🛡️ سپر داخله رمل فعال (حفظ جهت اصلی)</span>`);
    }
    if (isMacroFlip) {
      const ruleTag = mev.macroFlipRule || card.polarityFlipCode || "";
      chips.unshift(
        `<span class="macro-pill flip">📰🔄 چرخش قطبیت خبر + رمل <span class="ltr-num">(${ruleTag})</span></span>`
      );
    }
    bdgEl.innerHTML = chips.join("");
  }

  function renderHeroAndCard(card) {
    if (!card) return;

    const modeBadge = $("hero-session-mode-badge");
    modeBadge.className = "meta-badge";
    if (card.isFuture) {
      modeBadge.classList.add("future-mode");
      modeBadge.textContent = card.modeBadgeFa || "پیشبینی تاریخ آتی";
    } else if (card.isLiveSession) {
      modeBadge.textContent = "سشن زنده فعلی (Live Session)";
    } else {
      modeBadge.classList.add("hist-mode");
      modeBadge.textContent = card.modeBadgeFa || "بازبینی سشن تاریخی";
    }

    const wdFa = WEEKDAY_FA[card.weekday] || card.weekday;
    $("hero-session-date").textContent = `${card.sessionDate} • ${wdFa} (${card.weekday})`;
    $("hero-candle-utc").textContent = `T₀ UTC: ${card.candleOpenUtc}`;

    renderOutcomeOrFutureBanner(card);
    renderMacroEventRow(card);

    const dir = card.direction || "HOLD / VETO";
    const bias = card.biasDirection || "XAU";
    const vbox = $("hero-verdict-box");
    const vdir = $("hero-direction-fa");
    vbox.classList.remove("bull-glow", "bear-glow", "hold-glow");
    vdir.classList.remove("bull", "bear", "hold");

    if (dir === "LONG XAU") {
      vbox.classList.add("bull-glow");
      vdir.classList.add("bull");
      vdir.textContent = "خرید طلا — LONG XAU 🟢";
    } else if (dir === "SHORT XAU") {
      vbox.classList.add("bear-glow");
      vdir.classList.add("bear");
      vdir.textContent = "فروش طلا — SHORT XAU 🔴";
    } else {
      vbox.classList.add("hold-glow");
      vdir.classList.add("hold");
      const biasFa = bias === "XAU" ? "سوگیری خام صعودی" : "سوگیری خام نزولی";
      vdir.textContent = `عدم ورود (سپر محافظ فعال • ${biasFa})`;
    }

    $("hero-tier-badge").textContent = card.tierBadge || "🛡️ HOLD/VETO";
    const effK = Number(card.kellyMultiplier || 0).toFixed(2);
    const ramlMult = Number(card.ramlSuggestedMult || 1).toFixed(2);
    const ramlConf = card.ramlS2R2Confluence || "TIE";
    $("hero-kelly-pill").textContent =
      card.isA && Number(card.ramlConfluenceMult || 0) > 0
        ? `Quarter-Kelly: ${effK}x (${ramlConf} ${ramlMult}x)`
        : `Quarter-Kelly: ${effK}x`;
    $("hero-direction-en").textContent = `${dir} • Bias: ${bias === "XAU" ? "LONG XAU (77°)" : "SHORT XAU / USD (70°)"}`;

    const flipEl = $("hero-polarity-flip");
    if (flipEl) {
      if (card.polarityFlipped) {
        flipEl.classList.remove("hidden");
        flipEl.textContent = card.polarityFlipReasonFa || card.polarityFlipBadgeFa || "🔄 چرخش قطبیت هوشمند";
      } else {
        flipEl.classList.add("hidden");
      }
    }

    const ramlEl = $("hero-raml-s2r2");
    if (ramlEl) {
      const rs2 = card.ramlS2R2 || {};
      if (rs2 && rs2.summaryFa) {
        ramlEl.classList.remove("hidden");
        ramlEl.textContent =
          card.sniperDemotionCode === "B_DEMOTED_TO_A_RAML_OPPOSE"
            ? `${card.sniperDemotionReasonFa} • ${rs2.summaryFa}`
            : `🎲 ${rs2.summaryFa}`;
      } else {
        ramlEl.classList.add("hidden");
      }
    }

    const v532El = $("hero-sniper-v532");
    if (v532El) {
      const rsd = card.ramlSd2v2 || {};
      const rtpo = card.ramlTpo2v2 || {};
      if (card.sniperDemotedCToB || card.sniperDemotionCode === "B_DEMOTED_TO_A_TPO_TIE_OPPOSE") {
        v532El.classList.remove("hidden");
        v532El.textContent = card.sniperDemotionReasonFa;
      } else if (rsd.mode === "SD_2V2_LIVE" || rtpo.mode === "TPO_2V2_LIVE") {
        v532El.classList.remove("hidden");
        const sdTag = rsd.xauTeam
          ? `عرضه/تقاضا ۲×۲: ${rsd.winnerAction} (${rsd.confluence})`
          : `عرضه/تقاضا: ${card.ramlSdConfluence || "TIE"}`;
        const tpoTag = rtpo.xauTeam
          ? `حراج TPO ۲×۱D+۲۰D: ${rtpo.winnerAction} (${rtpo.confluence})`
          : `حراج TPO: ${card.ramlTpoConfluence || "TIE"}`;
        v532El.textContent = `🎯 گیت‌های متعامد v5.3.2 • ${sdTag} | ${tpoTag}`;
      } else {
        v532El.classList.add("hidden");
      }
    }

    const wp = Number(card.winProbPct || 50);
    $("hero-win-prob").textContent = `${wp.toFixed(1)}%`;
    $("hero-prob-fill").style.width = `${Math.max(15, Math.min(100, wp))}%`;

    $("hero-spot-price").textContent = fmtUsd(card.spotPrice);
    $("hero-atr14").textContent = fmtUsd(card.atr14);
    $("hero-rr").textContent = `${Number(card.rrRatio || 0).toFixed(2)} R`;
    $("hero-macro-regime").textContent = REGIME_FA[card.macroRegime] || card.macroRegime;

    // Causal Price Ladder
    const entry = Number(card.entryPrice || 0);
    const atr = Math.max(1, Number(card.atr14 || 1));
    const fmtDelta = (target) => {
      const diff = Number(target) - entry;
      const atrMult = Math.abs(diff) / atr;
      return `${fmtSignedUsd(diff)} (${atrMult.toFixed(2)} ATR)`;
    };

    $("lvl-entry").textContent = fmtUsd(entry);
    $("lvl-sl").textContent = fmtUsd(card.sl);
    $("lvl-sl-delta").textContent = fmtDelta(card.sl);
    $("lvl-tp1").textContent = fmtUsd(card.tp1);
    $("lvl-tp1-delta").textContent = fmtDelta(card.tp1);
    $("lvl-tp2").textContent = fmtUsd(card.tp2);
    $("lvl-tp2-delta").textContent = fmtDelta(card.tp2);
    $("lvl-tp3").textContent = fmtUsd(card.tp3);
    $("lvl-tp3-delta").textContent = fmtDelta(card.tp3);

    // Kalshi Bracket
    const kb = card.kalshiBracket || {};
    $("kalshi-contract").textContent = kb.recommendedContract || "--";
    $("kalshi-band").textContent = kb.coreRangeBand || "--";
    $("kalshi-prob").textContent = `${Number(kb.impliedAboveOpenProbPct ?? 50).toFixed(1)}%`;

    // Sky Ephemeris Strip
    const ep = card.ephemeris || {};
    $("sky-asc-mc").textContent = `ASC ${ep.asc || "--"} | MC ${ep.mc || "--"}`;
    $("sky-pof-ph").textContent = `POF ${ep.pof || "--"} • ${ep.planetary_hour_ruler || "--"} (${ep.planetary_hour_element || "--"})`;

    // 6-Layer Veto Shield
    const shieldList = card.vetoShield6 || [];
    const activeCount = (card.vetoReasons || []).length;
    const sumBadge = $("veto-summary-badge");
    sumBadge.className = "veto-summary-badge " + (activeCount === 0 ? "clean" : "blocked");
    sumBadge.textContent =
      activeCount === 0
        ? "✓ تمام ۶ لایه ایمن (۰ وتو فعال)"
        : `⛔ ${activeCount} لایه محافظ فعال شده است`;

    $("hero-veto-grid").innerHTML = shieldList
      .map((v) => {
        const cls = v.triggered ? "triggered" : "safe";
        return `
          <div class="veto-card ${cls}">
            <div class="veto-card-top">
              <span class="veto-title">${v.titleFa}</span>
              <span class="veto-pill ${cls}">${v.statusFa}</span>
            </div>
            <span class="veto-desc">${v.descFa}</span>
          </div>
        `;
      })
      .join("");
  }

  function renderRosters(card) {
    if (!card) return;
    const homePlayers = card.homeXauRoster || [];
    const awayPlayers = card.awayUsdRoster || [];
    const hm = card.homeTeamMeta || {};
    const am = card.awayTeamMeta || {};

    const hmDom = ELEM_META[hm.domElement] || ELEM_META.FIRE;
    const amDom = ELEM_META[am.domElement] || ELEM_META.EARTH;

    $("home-dom-summary").textContent = `عنصر غالب: ${hmDom.icon} ${hmDom.fa} • برتری ستونی: ${hm.elemLeads ?? 0}/4`;
    $("away-dom-summary").textContent = `عنصر غالب: ${amDom.icon} ${amDom.fa} • برتری ستونی: ${am.elemLeads ?? 0}/4`;
    $("home-res-pill").textContent = `Resonance: ${Number(hm.resonanceNorm ?? 0) >= 0 ? "+" : ""}${Number(hm.resonanceNorm ?? 0).toFixed(3)}`;
    $("away-res-pill").textContent = `Resonance: ${Number(am.resonanceNorm ?? 0) >= 0 ? "+" : ""}${Number(am.resonanceNorm ?? 0).toFixed(3)}`;

    const elemKeys = ["FIRE", "AIR", "WATER", "EARTH"];
    const hw = hm.wFawe || [1, 1, 1, 1];
    const aw = am.wFawe || [1, 1, 1, 1];
    $("elem-dominance-bars").innerHTML = elemKeys
      .map((ek, idx) => {
        const meta = ELEM_META[ek];
        const hv = Number(hw[idx] || 0);
        const av = Number(aw[idx] || 0);
        const tot = Math.max(0.01, hv + av);
        const hPct = ((hv / tot) * 100).toFixed(1);
        const aPct = (100 - Number(hPct)).toFixed(1);
        return `
          <div class="elem-comp-cell">
            <div class="elem-comp-top">
              <span>${meta.icon} ${meta.fa} (<span class="ltr-num">${ek}</span>)</span>
              <span class="ltr-num">${hv.toFixed(2)} vs ${av.toFixed(2)}</span>
            </div>
            <div class="dual-bar">
              <div class="home-seg" style="width:${hPct}%" title="HOME XAU: ${hv.toFixed(2)}"></div>
              <div class="away-seg" style="width:${aPct}%" title="AWAY USD: ${av.toFixed(2)}"></div>
            </div>
          </div>
        `;
      })
      .join("");

    const buildRows = (players) =>
      players
        .map((p) => {
          const el = ELEM_META[p.element] || ELEM_META.FIRE;
          const effPct = Math.min(100, Math.round((Number(p.eff_w || 0) / 1.3) * 100));
          const uRes = Number(p.unit_resonance || 0);
          const resCls = uRes >= 0 ? "pos-res" : "neg-res";
          const resTxt = `${uRes >= 0 ? "+" : ""}${uRes.toFixed(3)}`;
          const aspects = p.aspect_hits && p.aspect_hits.length > 0 ? p.aspect_hits.join(" • ") : "—";
          return `
            <tr class="${p.starter ? "starter-row" : "bench-row"}">
              <td><span class="pos-badge ${p.starter ? "starter" : ""}">${p.pos}</span></td>
              <td><span class="ltr-num">${p.role}</span></td>
              <td><strong class="ltr-num">${fmtUsd(p.level)}</strong></td>
              <td class="effw-cell">
                <span class="ltr-num">${Number(p.eff_w).toFixed(3)}</span>
                <div class="effw-bar"><div class="effw-fill" style="width:${effPct}%"></div></div>
              </td>
              <td><span class="ltr-num">${p.deg}° (${p.zodiac})</span></td>
              <td><span class="elem-badge ${el.code}">${el.icon} ${el.fa}</span></td>
              <td><span class="ltr-num">D${String(p.decan).padStart(2, "0")} ${p.decan_label} (${p.decan_ruler})</span></td>
              <td><span class="ltr-num ${resCls}">${resTxt}</span></td>
              <td><span class="ltr-num">${aspects}</span></td>
            </tr>
          `;
        })
        .join("");

    $("tbody-home-roster").innerHTML = buildRows(homePlayers);
    $("tbody-away-roster").innerHTML = buildRows(awayPlayers);
  }

  function renderThreeMethodBar(card) {
    if (!card) return;
    const tc = card.twinConsensus || {};
    const m3 = card.threeMethodComparison || tc.threeMethodComparison || {};
    const modeNum = Number(m3.consensusMode || tc.consensusMode || 3);

    const modePill = $("m3-mode-pill");
    if (modePill) {
      modePill.className = `m3-mode-pill mode-${modeNum}`;
      modePill.textContent = m3.consensusBadgeFa || tc.consensusBadgeFa || "حالت ۳: انتخاب هوشمند قفل غالب";
    }

    const selPill = $("m3-selected-pill");
    if (selPill) {
      selPill.textContent = `روش منتخب: ${m3.selectedLabelFa || tc.selectedMethodFa || "🔒 قفل سه‌لایه"}`;
    }

    const reasonEl = $("m3-rule-reason");
    if (reasonEl) {
      reasonEl.textContent = m3.ruleReasonFa || tc.ruleReasonFa || "";
    }

    const grid = $("method3-cards-grid");
    if (!grid) return;

    const methodItems = [
      ["geo", m3.geo || { method: "GEO", labelFa: "اول GEO", n: 0, ups: 0, dns: 0, winPct: 50, dir: "TIE" }],
      ["step", m3.step || { method: "STEP", labelFa: "گام‌به‌گام", n: 0, ups: 0, dns: 0, winPct: 50, dir: "TIE" }],
      ["lock3", m3.lock3 || { method: "LOCK3", labelFa: "🔒 قفل سه‌لایه", n: 0, ups: 0, dns: 0, winPct: 50, dir: "TIE" }],
    ];

    grid.innerHTML = methodItems
      .map(([, mr]) => {
        const isSel = Boolean(mr.selected);
        const ups = Number(mr.ups || 0);
        const dns = Number(mr.dns || 0);
        const tot = Math.max(1, ups + dns);
        const upPct = ((ups / tot) * 100).toFixed(1);
        const dnPct = (100 - Number(upPct)).toFixed(1);
        const dirCls = mr.dir === "XAU" ? "bull" : mr.dir === "USD" ? "bear" : "tie";
        const dirLbl =
          mr.dir === "XAU" ? "▲ صعودی (LONG XAU)" : mr.dir === "USD" ? "▼ نزولی (SHORT XAU)" : "⚖ تساوی (TIE)";

        let extraMeta = `حاشیه: ${mr.margin ?? 0}`;
        if (mr.lockElem) {
          const em = ELEM_META[mr.lockElem] || ELEM_META.FIRE;
          extraMeta = `ستون: ${em.icon} ${em.fa} • لایه مثبت: ${mr.posLayers ?? 0}/3`;
        } else if (mr.realPfSteps !== undefined) {
          extraMeta = `حاشیه: ${mr.margin ?? 0} • گام اصلی: ${mr.realPfSteps}`;
        }

        return `
          <div class="m3-card ${isSel ? "selected-method" : ""}">
            <div class="m3-card-top">
              <span class="m3-card-title">${mr.labelFa || mr.method}</span>
              ${isSel ? `<span class="m3-pick-badge">✓ روش منتخب</span>` : `<span class="ltr-num" style="font-size:0.72rem;color:var(--text-muted)">${mr.method}</span>`}
            </div>
            <div class="m3-card-mid">
              <span class="m3-dir ${dirCls}">${dirLbl}</span>
              <strong class="m3-wp ltr-num">${Number(mr.winPct || 50).toFixed(1)}%</strong>
            </div>
            <div class="m3-bar">
              <div class="m3-bar-up" style="width:${upPct}%"></div>
              <div class="m3-bar-dn" style="width:${dnPct}%"></div>
            </div>
            <div class="m3-card-foot">
              <span class="ltr-num">${ups} XAU - ${dns} USD (n=${mr.n ?? 0})</span>
              <span>${extraMeta}</span>
            </div>
          </div>
        `;
      })
      .join("");
  }

  function renderTwinsExplorer(card) {
    if (!card) return;
    const sig = card.signature12Col || {};
    const tc = card.twinConsensus || {};
    const twins = card.matchedTwins || [];

    const lockCols = new Set(tc.lock3Cols || []);
    const elemOrder = ["FIRE", "AIR", "WATER", "EARTH"];

    const badges = [];
    if (tc.all3Agree) {
      badges.push(`<span class="tw-badge emerald">✨ حالت ۱: اجماع کامل هر ۳ روش</span>`);
    }
    if (tc.lock3Peak) {
      badges.push(`<span class="tw-badge gold">🔒 LOCK3_PEAK فعال (${(tc.lock3Cols || []).join(", ")})</span>`);
    } else if (tc.hasLock3) {
      badges.push(`<span class="tw-badge gold">🔒 قفل ستونی (${(tc.lock3Cols || []).join(", ")})</span>`);
    }
    if (tc.inGoldenZone) {
      badges.push(`<span class="tw-badge emerald">✨ ناحیه طلایی (≥66%)</span>`);
    }
    if (tc.decan11) {
      badges.push(`<span class="tw-badge emerald">✓ هم‌فازی دکان و حاکم (1/1)</span>`);
    }
    if (tc.decan00) {
      badges.push(`<span class="tw-badge">⚠ تضاد دکان (0/0)</span>`);
    }
    $("twin-header-badges").innerHTML = badges.join("") || `<span class="tw-badge">پالایش پیش‌رونده ۱۲ ستونی</span>`;

    const srcLbl = $("sig-source-lbl");
    if (srcLbl) {
      srcLbl.textContent =
        sig.source === "GOOGLE_SHEET" ? "شیت رسمی ۲۰۱۲–۲۰۲۷" : "محاسبه نجومی ۱۲ سیاره (Fallback)";
    }
    $("sig-zero-elep").textContent = `zeroElepCnt: ${sig.zeroElepCnt ?? 0}`;

    const selTag = $("tw-selected-tag");
    if (selTag) {
      selTag.textContent = `${tc.selectedMethodFa || tc.selectedMethod || "LOCK3"} (${tc.selectedMethod || "LOCK3"})`;
    }

    const prim = sig.PRIM_FAWE || [0, 0, 0, 0];
    const fin = sig.FINAL_FAWE || [0, 0, 0, 0];
    const elep = sig.ELEP_FAWE || [0, 0, 0, 0];

    let matHtml = `<div class="m12-head">لایه / عنصر</div>`;
    elemOrder.forEach((ek) => {
      const em = ELEM_META[ek];
      const locked = lockCols.has(ek) ? "🔒 " : "";
      matHtml += `<div class="m12-head">${locked}${em.icon} ${em.fa}</div>`;
    });

    const addMatrixRow = (rowTitle, arr) => {
      matHtml += `<div class="m12-row-lbl">${rowTitle}</div>`;
      arr.forEach((val, idx) => {
        const isLocked = lockCols.has(elemOrder[idx]);
        matHtml += `<div class="m12-cell ${isLocked ? "locked-col" : ""}">${val}</div>`;
      });
    };
    addMatrixRow("PRIM (1..4)", prim);
    addMatrixRow("FINAL (1..4)", fin);
    addMatrixRow("ELE-P (1..4)", elep);
    $("matrix-12col").innerHTML = matHtml;

    const geoCode = String(sig.geoCode || "0000");
    $("geo-fig-dots").innerHTML = geoCode
      .split("")
      .map((bit) => `<span>${bit === "1" ? "●" : "●   ●"}</span>`)
      .join("");
    $("sig-geo-fig").textContent = sig.GEO_FIG || "--";
    $("sig-dec-geo").textContent = sig.DEC_GEO || "--";
    $("sig-ruler-geo").textContent = sig.RULER_GEO || "--";

    $("sig-celestial-tags").innerHTML = (sig.celestialDecanTags || [])
      .map((t) => `<span class="mini-chip">${t}</span>`)
      .join("");
    $("sig-step3-hits").innerHTML = (sig.step3Hits || [])
      .map((t) => `<span class="mini-chip">${t}</span>`)
      .join("");

    const upN = Number(tc.upTwins || 0);
    const dnN = Number(tc.downTwins || 0);
    const totN = Math.max(1, upN + dnN);
    const upBarPct = ((upN / totN) * 100).toFixed(1);
    const dnBarPct = (100 - Number(upBarPct)).toFixed(1);

    $("tw-up-count").textContent = String(upN);
    $("tw-dn-count").textContent = String(dnN);
    $("tw-raw-pct").textContent = `${Number(tc.dispPct || 50).toFixed(1)}%`;
    $("tw-bar-up").style.width = `${upBarPct}%`;
    $("tw-bar-dn").style.width = `${dnBarPct}%`;

    $("tw-weighted-pct").textContent = `${Number(tc.weightedDispPct || 50).toFixed(1)}%`;
    $("tw-final-prob").textContent = `${Number(tc.twinWinProbPct || 50).toFixed(1)}%`;
    $("tw-maj-atr").textContent = `${Number(tc.majAvgAtrMove || 0).toFixed(2)}x ATR`;
    $("tw-min-atr").textContent = `${Number(tc.minAvgAtrMove || 0).toFixed(2)}x ATR`;
    $("tw-dom-flag").textContent = tc.strongAvgDominance ? "✓ بله (قوی)" : "خیر (معمولی)";
    $("tw-gauss-score").textContent = `${Number(tc.gaussScore || 0) >= 0 ? "+" : ""}${Number(tc.gaussScore || 0).toFixed(4)}`;
    $("tw-count-inline").textContent = String(twins.length);

    $("tbody-matched-twins").innerHTML = twins
      .map((tw, i) => {
        const isUp = tw.direction === "XAU";
        const dirBadge = isUp
          ? `<span class="outcome-chip win">▲ UP (XAU)</span>`
          : `<span class="outcome-chip loss">▼ DOWN (USD)</span>`;
        const wdFa = WEEKDAY_FA[tw.weekday] || tw.weekday;
        return `
          <tr>
            <td class="ltr-num">${i + 1}</td>
            <td><strong class="ltr-num">${tw.date}</strong></td>
            <td>${wdFa} (<span class="ltr-num">${tw.weekday}</span>)</td>
            <td>${dirBadge}</td>
            <td><span class="ltr-num ${isUp ? "pos-res" : "neg-res"}">${fmtSignedUsd(tw.move_usd)}</span></td>
            <td class="ltr-num">${Number(tw.move_atr).toFixed(2)}x ATR</td>
            <td class="ltr-num">${tw.col12_matches} / 12</td>
            <td class="ltr-num">${Number(tw.decan_sim).toFixed(2)}</td>
            <td><strong class="ltr-num">${Number(tw.weight).toFixed(3)}</strong></td>
          </tr>
        `;
      })
      .join("");
  }

  function renderVbaRamlMatrixBox(card) {
    if (!card) return;
    const rs2 = card.ramlS2R2 || {};
    const t1 = rs2.s2r2Table || null;
    const t2 = rs2.vbaExcelTable || null;

    const fmtScoreBadge = (sc) => {
      const n = Number(sc || 0);
      const cls = n > 0 ? "pos" : n < 0 ? "neg" : "zero";
      const sgn = n > 0 ? "+" : "";
      return `<span class="geo-score-badge ${cls}">${sgn}${n}</span>`;
    };

    const fmtWinnerHtml = (act) => {
      if (act === "LONG XAU") return `<strong class="pos-res ltr-num">▲ LONG XAU</strong>`;
      if (act === "SHORT XAU") return `<strong class="neg-res ltr-num">▼ SHORT XAU</strong>`;
      return `<strong class="ltr-num" style="color:var(--text-secondary)">⚖️ TIE (مساوی)</strong>`;
    };

    // Header summary pills on the outer box
    const topPillsEl = $("raml-box-top-pills");
    if (topPillsEl) {
      const p1 = t1
        ? `<span class="macro-pill ${t1.confluence === "AGREE" ? "bias-xau" : t1.confluence === "OPPOSE" ? "bias-usd" : "calm"}">S2R2: ${t1.winnerAction} (${t1.confluence} ${Number(t1.confluenceMultiplier || 1).toFixed(2)}x)</span>`
        : "";
      const p2 = t2
        ? `<span class="macro-pill ${t2.confluence === "AGREE" ? "bias-xau" : t2.confluence === "OPPOSE" ? "bias-usd" : "calm"}">VBA Fix: ${t2.winnerAction} (${t2.confluence})</span>`
        : "";
      topPillsEl.innerHTML = `${p1}${p2}`;
    }

    // 1. Render Table 1: Core 15-Year Scale-Invariant [S2, R2] V82_V3_QUALITY
    const tbody1 = $("tbody-raml-s2r2");
    const verdict1 = $("verdict-raml-s2r2");
    const chip1 = $("s2r2-channel-chip");
    if (tbody1 && t1) {
      const xp = t1.xauPoleVec || [0, 0, 0, 0];
      const up = t1.usdPoleVec || [0, 0, 0, 0];
      const ov = t1.openVec || [0, 0, 0, 0];
      const xt = t1.xauTeam || { vec: [0, 0, 0, 0], hot: 0, cold: 0, dry: 0, moist: 0, bitCode: "0000", dots: "", figureFa: "--", figureEn: "--", score: 0 };
      const ut = t1.usdTeam || { vec: [0, 0, 0, 0], hot: 0, cold: 0, dry: 0, moist: 0, bitCode: "0000", dots: "", figureFa: "--", figureEn: "--", score: 0 };

      if (chip1) {
        chip1.textContent =
          t1.degS2R2 !== null && t1.degS2R2 !== undefined
            ? `S2=${fmtUsd(t1.s2Level)} .. R2=${fmtUsd(t1.r2Level)} • deg=${t1.degS2R2}° (D${t1.decanS2R2})`
            : "پیش از بازگشایی 18:00 ET (قطب خالص)";
      }

      const sumArr = (a) => a.reduce((acc, v) => acc + Number(v || 0), 0);
      const openRowTitle =
        t1.degS2R2 !== null && t1.degS2R2 !== undefined
          ? `ردیف ۳: اوپن در کانال <span class="ltr-num">[S2, R2]</span> (<span class="ltr-num">deg=${t1.degS2R2}° • ${t1.decanLabel}</span>)`
          : `ردیف ۳: اوپن در کانال <span class="ltr-num">[S2, R2]</span> (در انتظار 18:00 ET)`;
      const openMetaTxt =
        t1.degS2R2 !== null && t1.degS2R2 !== undefined
          ? `Open ${fmtUsd(t1.entryOpen)} (${t1.channelPosPct}% کانال) • Σ=${sumArr(ov)}`
          : "بردار صفر پیش از اوپن";

      tbody1.innerHTML = `
        <tr class="comp-row">
          <td>ردیف ۱: بردار میزبان طلا (<span class="ltr-num">HOME XAU 77° + f=${t1.fHelper}</span>)</td>
          <td class="excel-num-cell">${xp[0]}</td>
          <td class="excel-num-cell">${xp[1]}</td>
          <td class="excel-num-cell">${xp[2]}</td>
          <td class="excel-num-cell">${xp[3]}</td>
          <td class="ltr-num">Σ = ${sumArr(xp)}</td>
          <td class="ltr-num">—</td>
          <td>قطب پایه طلا</td>
        </tr>
        <tr class="comp-row">
          <td>ردیف ۲: بردار مهمان دلار (<span class="ltr-num">AWAY USD 70° + f=${t1.fHelper}</span>)</td>
          <td class="excel-num-cell">${up[0]}</td>
          <td class="excel-num-cell">${up[1]}</td>
          <td class="excel-num-cell">${up[2]}</td>
          <td class="excel-num-cell">${up[3]}</td>
          <td class="ltr-num">Σ = ${sumArr(up)}</td>
          <td class="ltr-num">—</td>
          <td>قطب پایه دلار</td>
        </tr>
        <tr class="open-row">
          <td>${openRowTitle}</td>
          <td class="excel-num-cell">${ov[0]}</td>
          <td class="excel-num-cell">${ov[1]}</td>
          <td class="excel-num-cell">${ov[2]}</td>
          <td class="excel-num-cell">${ov[3]}</td>
          <td class="ltr-num">${openMetaTxt}</td>
          <td class="ltr-num">—</td>
          <td>بردار مشترک اوپن</td>
        </tr>
        <tr class="sum-xau-row">
          <td>🟢 ردیف ۴: <strong>تیم طلا = میزبان + اوپن</strong></td>
          <td class="excel-num-cell">${xt.vec[0]}</td>
          <td class="excel-num-cell">${xt.vec[1]}</td>
          <td class="excel-num-cell">${xt.vec[2]}</td>
          <td class="excel-num-cell">${xt.vec[3]}</td>
          <td class="ltr-num">Hot=${xt.hot ?? (xt.vec[0] + xt.vec[1])}, Cold=${xt.cold ?? (xt.vec[2] + xt.vec[3])} | Dry=${xt.dry ?? (xt.vec[0] + xt.vec[3])}, Moist=${xt.moist ?? (xt.vec[1] + xt.vec[2])}</td>
          <td><span class="raml-bit-pill">${xt.bitCode} • ${xt.dots}</span></td>
          <td>${fmtScoreBadge(xt.score)} <strong>${xt.figureFa}</strong></td>
        </tr>
        <tr class="sum-usd-row">
          <td>🔴 ردیف ۵: <strong>تیم دلار = مهمان + اوپن</strong></td>
          <td class="excel-num-cell">${ut.vec[0]}</td>
          <td class="excel-num-cell">${ut.vec[1]}</td>
          <td class="excel-num-cell">${ut.vec[2]}</td>
          <td class="excel-num-cell">${ut.vec[3]}</td>
          <td class="ltr-num">Hot=${ut.hot ?? (ut.vec[0] + ut.vec[1])}, Cold=${ut.cold ?? (ut.vec[2] + ut.vec[3])} | Dry=${ut.dry ?? (ut.vec[0] + ut.vec[3])}, Moist=${ut.moist ?? (ut.vec[1] + ut.vec[2])}</td>
          <td><span class="raml-bit-pill">${ut.bitCode} • ${ut.dots}</span></td>
          <td>${fmtScoreBadge(ut.score)} <strong>${ut.figureFa}</strong></td>
        </tr>
      `;

      if (verdict1) {
        const sniperNote =
          card.sniperDemotionCode === "B_DEMOTED_TO_A_RAML_OPPOSE"
            ? `<span class="macro-pill flip">🎯 اسنایپر فعال: تنزل Tier B → Tier A (B_DEMOTED_TO_A_RAML_OPPOSE)</span>`
            : `<span class="macro-pill ${t1.confluence === "AGREE" ? "bias-xau" : t1.confluence === "OPPOSE" ? "bias-usd" : "calm"}">${t1.confluenceBadgeFa || t1.confluence}</span>`;
        verdict1.innerHTML = `
          <div>حکم مقایسه رمل کانال <span class="ltr-num">[S2, R2]</span>: ${fmtWinnerHtml(t1.winnerAction)} <span class="ltr-num">(XAU ${xt.score >= 0 ? "+" : ""}${xt.score} vs USD ${ut.score >= 0 ? "+" : ""}${ut.score})</span></div>
          <div>وضعیت هم‌فازی با سیگنال اصلی (${card.direction}): ${sniperNote}</div>
        `;
      }
    }

    // 2. Render Table 2: Pure Excel VBA Fix(Open)%360 + GD + V2_AVG (`SrcB2_VBA_GD_Fix :: V2_AVG`)
    const tbody2 = $("tbody-raml-vba");
    const verdict2 = $("verdict-raml-vba");
    const chip2 = $("vba-fix-chip");
    if (tbody2 && t2) {
      const xp = t2.xauPoleVec || [0, 0, 0, 0];
      const up = t2.usdPoleVec || [0, 0, 0, 0];
      const ov = t2.openVec || [0, 0, 0, 0];
      const xt = t2.xauTeam || { vec: [0, 0, 0, 0], avg: 0, cmpBits: [0, 0, 0, 0], bitCode: "0000", dots: "", figureFa: "--", score: 0 };
      const ut = t2.usdTeam || { vec: [0, 0, 0, 0], avg: 0, cmpBits: [0, 0, 0, 0], bitCode: "0000", dots: "", figureFa: "--", score: 0 };

      if (chip2) {
        chip2.textContent =
          t2.openFixDeg !== null && t2.openFixDeg !== undefined
            ? `Fix(${fmtUsd(t2.entryOpen)}) % 360 = ${t2.openFixDeg}° (${t2.openFixZodiac} • D${t2.openFixDecan})`
            : "پیش از بازگشایی 18:00 ET";
      }

      const sumArr = (a) => a.reduce((acc, v) => acc + Number(v || 0), 0);
      const cellAvgCls = (val, avgVal) => (Number(val) > Number(avgVal) ? "excel-num-cell above-avg" : "excel-num-cell");
      const openFixTitle =
        t2.openFixDeg !== null && t2.openFixDeg !== undefined
          ? `ردیف ۳: بردار اوپن خام اکسل (<span class="ltr-num">Fix(Open)%360 = ${t2.openFixDeg}° • ${t2.openFixZodiac}</span>)`
          : `ردیف ۳: بردار اوپن خام اکسل (در انتظار 18:00 ET)`;

      tbody2.innerHTML = `
        <tr class="comp-row">
          <td>ردیف ۱: بردار میزبان طلا (<span class="ltr-num">HOME XAU 77° • VBA GD + f=${t2.fHelper}</span>)</td>
          <td class="excel-num-cell">${xp[0]}</td>
          <td class="excel-num-cell">${xp[1]}</td>
          <td class="excel-num-cell">${xp[2]}</td>
          <td class="excel-num-cell">${xp[3]}</td>
          <td class="ltr-num">Σ = ${sumArr(xp)}</td>
          <td class="ltr-num">—</td>
          <td>قطب پایه طلا (GD)</td>
        </tr>
        <tr class="comp-row">
          <td>ردیف ۲: بردار مهمان دلار (<span class="ltr-num">AWAY USD 70° • VBA GD + f=${t2.fHelper}</span>)</td>
          <td class="excel-num-cell">${up[0]}</td>
          <td class="excel-num-cell">${up[1]}</td>
          <td class="excel-num-cell">${up[2]}</td>
          <td class="excel-num-cell">${up[3]}</td>
          <td class="ltr-num">Σ = ${sumArr(up)}</td>
          <td class="ltr-num">—</td>
          <td>قطب پایه دلار (GD)</td>
        </tr>
        <tr class="open-row">
          <td>${openFixTitle}</td>
          <td class="excel-num-cell">${ov[0]}</td>
          <td class="excel-num-cell">${ov[1]}</td>
          <td class="excel-num-cell">${ov[2]}</td>
          <td class="excel-num-cell">${ov[3]}</td>
          <td class="ltr-num">Σ = ${sumArr(ov)}</td>
          <td class="ltr-num">—</td>
          <td>بردار مشترک Fix(Open)</td>
        </tr>
        <tr class="sum-xau-row">
          <td>🟢 ردیف ۴: <strong>تیم طلا = میزبان + اوپن</strong></td>
          <td class="${cellAvgCls(xt.vec[0], xt.avg)}" title="${xt.vec[0]} ${xt.vec[0] > xt.avg ? ">" : "<="} ${xt.avg}">${xt.vec[0]}</td>
          <td class="${cellAvgCls(xt.vec[1], xt.avg)}" title="${xt.vec[1]} ${xt.vec[1] > xt.avg ? ">" : "<="} ${xt.avg}">${xt.vec[1]}</td>
          <td class="${cellAvgCls(xt.vec[2], xt.avg)}" title="${xt.vec[2]} ${xt.vec[2] > xt.avg ? ">" : "<="} ${xt.avg}">${xt.vec[2]}</td>
          <td class="${cellAvgCls(xt.vec[3], xt.avg)}" title="${xt.vec[3]} ${xt.vec[3] > xt.avg ? ">" : "<="} ${xt.avg}">${xt.vec[3]}</td>
          <td class="ltr-num">Σ=${xt.sum4 ?? sumArr(xt.vec)} • avg=${Number(xt.avg || 0).toFixed(2)} → (${(xt.cmpBits || []).join(",")})</td>
          <td><span class="raml-bit-pill">${xt.bitCode} • ${xt.dots}</span></td>
          <td>${fmtScoreBadge(xt.score)} <strong>${xt.figureFa}</strong></td>
        </tr>
        <tr class="sum-usd-row">
          <td>🔴 ردیف ۵: <strong>تیم دلار = مهمان + اوپن</strong></td>
          <td class="${cellAvgCls(ut.vec[0], ut.avg)}" title="${ut.vec[0]} ${ut.vec[0] > ut.avg ? ">" : "<="} ${ut.avg}">${ut.vec[0]}</td>
          <td class="${cellAvgCls(ut.vec[1], ut.avg)}" title="${ut.vec[1]} ${ut.vec[1] > ut.avg ? ">" : "<="} ${ut.avg}">${ut.vec[1]}</td>
          <td class="${cellAvgCls(ut.vec[2], ut.avg)}" title="${ut.vec[2]} ${ut.vec[2] > ut.avg ? ">" : "<="} ${ut.avg}">${ut.vec[2]}</td>
          <td class="${cellAvgCls(ut.vec[3], ut.avg)}" title="${ut.vec[3]} ${ut.vec[3] > ut.avg ? ">" : "<="} ${ut.avg}">${ut.vec[3]}</td>
          <td class="ltr-num">Σ=${ut.sum4 ?? sumArr(ut.vec)} • avg=${Number(ut.avg || 0).toFixed(2)} → (${(ut.cmpBits || []).join(",")})</td>
          <td><span class="raml-bit-pill">${ut.bitCode} • ${ut.dots}</span></td>
          <td>${fmtScoreBadge(ut.score)} <strong>${ut.figureFa}</strong></td>
        </tr>
      `;

      if (verdict2) {
        const vCls = t2.confluence === "AGREE" ? "bias-xau" : t2.confluence === "OPPOSE" ? "bias-usd" : "calm";
        verdict2.innerHTML = `
          <div>برنده فرمول مستقیم اکسل (<span class="ltr-num">Fix(Open)%360 + V2_AVG</span>): ${fmtWinnerHtml(t2.winnerAction)} <span class="ltr-num">(XAU ${xt.score >= 0 ? "+" : ""}${xt.score} vs USD ${ut.score >= 0 ? "+" : ""}${ut.score})</span></div>
          <div>مقایسه تله‌متری با سیگنال اصلی: <span class="macro-pill ${vCls}">${t2.badgeFa || t2.confluence}</span></div>
        `;
      }
    }
  }

  function renderSdAndTpoDualBox(card) {
    if (!card) return;
    const sd = card.ramlSd2v2 || {};
    const tpo = card.ramlTpo2v2 || {};

    const sumArr = (a) => (a || [0, 0, 0, 0]).reduce((acc, v) => acc + Number(v || 0), 0);
    const cellAvgCls = (val, avgVal) => (Number(val) > Number(avgVal) ? "excel-num-cell above-avg" : "excel-num-cell");
    const fmtScoreBadge = (sc) => {
      const n = Number(sc || 0);
      const cls = n > 0 ? "pos" : n < 0 ? "neg" : "zero";
      const sgn = n > 0 ? "+" : "";
      return `<span class="geo-score-badge ${cls}">${sgn}${n}</span>`;
    };
    const fmtWinnerHtml = (act) => {
      if (act === "LONG XAU") return `<strong class="pos-res ltr-num">▲ LONG XAU</strong>`;
      if (act === "SHORT XAU") return `<strong class="neg-res ltr-num">▼ SHORT XAU</strong>`;
      return `<strong class="ltr-num" style="color:var(--text-secondary)">⚖️ TIE (مساوی)</strong>`;
    };

    const topPills = $("sd-tpo-top-pills");
    if (topPills) {
      const sdCls = card.sniperDemotedCToB
        ? "flip"
        : sd.confluence === "AGREE"
        ? "bias-xau"
        : sd.confluence === "OPPOSE"
        ? "bias-usd"
        : "calm";
      const tpoCls =
        card.sniperDemotionCode === "B_DEMOTED_TO_A_TPO_TIE_OPPOSE"
          ? "flip"
          : tpo.confluence === "AGREE"
          ? "bias-xau"
          : tpo.confluence === "OPPOSE"
          ? "bias-usd"
          : "calm";
      const sdP = sd.winnerAction
        ? `<span class="macro-pill ${sdCls}">گیت ۱ (S&amp;D 2v2): ${sd.winnerAction} (${sd.confluence}${card.sniperDemotedCToB ? " • C→B 0.65x" : ""})</span>`
        : "";
      const tpoP = tpo.winnerAction
        ? `<span class="macro-pill ${tpoCls}">گیت ۲ (TPO 2×1D+20D): ${tpo.winnerAction} (${tpo.confluence}${card.sniperDemotionCode === "B_DEMOTED_TO_A_TPO_TIE_OPPOSE" ? " • B→A 0.52x" : ""})</span>`
        : "";
      topPills.innerHTML = `${sdP}${tpoP}`;
    }

    // 1. Gate 1: 2v2 Supply & Demand (`Fresh + Major + Pole`)
    const sdStrip = $("sd-zones-strip");
    const sdTbody = $("tbody-raml-sd-2v2");
    const sdVerdict = $("verdict-raml-sd-2v2");
    const sdChip = $("sd-2v2-chip");
    const zs = sd.zones || null;

    if (sdChip) {
      sdChip.textContent = zs
        ? `Open=${fmtUsd(sd.entryOpen)} • ATR=${fmtUsd(sd.atr14)} • کانال زون=[${fmtUsd(zs.freshDemand.proximal)}, ${fmtUsd(zs.freshSupply.proximal)}]`
        : "در انتظار بازگشایی 18:00 ET";
    }

    if (sdStrip) {
      if (zs) {
        const zItems = [
          ["demand", "🟢 تقاضای تازه طلا (Fresh Demand)", zs.freshDemand],
          ["demand", "🟢 تقاضای ماژور طلا (Major Demand)", zs.majorDemand],
          ["supply", "🔴 عرضه تازه دلار (Fresh Supply)", zs.freshSupply],
          ["supply", "🔴 عرضه ماژور دلار (Major Supply)", zs.majorSupply],
        ];
        sdStrip.innerHTML = zItems
          .map(
            ([kind, title, z]) => `
              <div class="v532-zone-card ${kind}">
                <div class="v532-zc-top">
                  <span>${title}</span>
                  <span class="ltr-num">${z.virgin ? "✨ Virgin" : "✓ Intact"}</span>
                </div>
                <div class="v532-zc-price">Prox ${fmtUsd(z.proximal)} / Dist ${fmtUsd(z.distal)}</div>
                <div class="v532-zc-meta">
                  <span class="ltr-num">${z.date} (${z.impulse_atr} ATR)</span>
                  <span class="ltr-num">deg=${z.siDeg}° (D${z.decan})</span>
                </div>
              </div>
            `
          )
          .join("");
      } else {
        sdStrip.innerHTML = "";
      }
    }

    if (sdTbody && sd.xauTeam && sd.usdTeam) {
      const xp = sd.xauPoleVec || [0, 0, 0, 0];
      const up = sd.usdPoleVec || [0, 0, 0, 0];
      const xt = sd.xauTeam;
      const ut = sd.usdTeam;
      const fd = (zs && zs.freshDemand) || { proximal: null, siDeg: "--", zodiacLabel: "--", vec: [0, 0, 0, 0] };
      const md = (zs && zs.majorDemand) || { proximal: null, siDeg: "--", zodiacLabel: "--", vec: [0, 0, 0, 0] };
      const fs = (zs && zs.freshSupply) || { proximal: null, siDeg: "--", zodiacLabel: "--", vec: [0, 0, 0, 0] };
      const ms = (zs && zs.majorSupply) || { proximal: null, siDeg: "--", zodiacLabel: "--", vec: [0, 0, 0, 0] };

      sdTbody.innerHTML = `
        <tr class="comp-row">
          <td>ردیف ۱: قطب پایه طلا (<span class="ltr-num">HOME XAU 77° + f=${sd.fHelper}</span>)</td>
          <td class="excel-num-cell">${xp[0]}</td>
          <td class="excel-num-cell">${xp[1]}</td>
          <td class="excel-num-cell">${xp[2]}</td>
          <td class="excel-num-cell">${xp[3]}</td>
          <td class="ltr-num">Σ = ${sumArr(xp)}</td>
          <td class="ltr-num">—</td>
          <td>قطب ذاتی طلا</td>
        </tr>
        <tr class="comp-row">
          <td>ردیف ۲: بازیکن ۱ طلا — تقاضای تازه (<span class="ltr-num">Fresh=${fmtUsd(fd.proximal)} • ${fd.siDeg}° ${fd.zodiacLabel}</span>)</td>
          <td class="excel-num-cell">${fd.vec[0]}</td>
          <td class="excel-num-cell">${fd.vec[1]}</td>
          <td class="excel-num-cell">${fd.vec[2]}</td>
          <td class="excel-num-cell">${fd.vec[3]}</td>
          <td class="ltr-num">1x • Σ = ${sumArr(fd.vec)}</td>
          <td class="ltr-num">—</td>
          <td>تقاضای تاکتیکی</td>
        </tr>
        <tr class="comp-row">
          <td>ردیف ۳: بازیکن ۲ طلا — تقاضای ماژور (<span class="ltr-num">Major=${fmtUsd(md.proximal)} • ${md.siDeg}° ${md.zodiacLabel}</span>)</td>
          <td class="excel-num-cell">${md.vec[0]}</td>
          <td class="excel-num-cell">${md.vec[1]}</td>
          <td class="excel-num-cell">${md.vec[2]}</td>
          <td class="excel-num-cell">${md.vec[3]}</td>
          <td class="ltr-num">1x • Σ = ${sumArr(md.vec)}</td>
          <td class="ltr-num">—</td>
          <td>تقاضای ساختاری</td>
        </tr>
        <tr class="sum-xau-row">
          <td>🟢 ردیف ۴: <strong>تیم طلا = قطب 77° + تقاضای تازه + ماژور</strong></td>
          <td class="${cellAvgCls(xt.vec[0], xt.avg)}">${xt.vec[0]}</td>
          <td class="${cellAvgCls(xt.vec[1], xt.avg)}">${xt.vec[1]}</td>
          <td class="${cellAvgCls(xt.vec[2], xt.avg)}">${xt.vec[2]}</td>
          <td class="${cellAvgCls(xt.vec[3], xt.avg)}">${xt.vec[3]}</td>
          <td class="ltr-num">Σ=${xt.sum4 ?? sumArr(xt.vec)} • avg=${Number(xt.avg || 0).toFixed(2)} → (${(xt.cmpBits || []).join(",")})</td>
          <td><span class="raml-bit-pill">${xt.bitCode} • ${xt.dots}</span></td>
          <td>${fmtScoreBadge(xt.score)} <strong>${xt.figureFa}</strong></td>
        </tr>
        <tr class="comp-row">
          <td>ردیف ۵: قطب پایه دلار (<span class="ltr-num">AWAY USD 70° + f=${sd.fHelper}</span>)</td>
          <td class="excel-num-cell">${up[0]}</td>
          <td class="excel-num-cell">${up[1]}</td>
          <td class="excel-num-cell">${up[2]}</td>
          <td class="excel-num-cell">${up[3]}</td>
          <td class="ltr-num">Σ = ${sumArr(up)}</td>
          <td class="ltr-num">—</td>
          <td>قطب ذاتی دلار</td>
        </tr>
        <tr class="comp-row">
          <td>ردیف ۶: بازیکن ۱ دلار — عرضه تازه (<span class="ltr-num">Fresh=${fmtUsd(fs.proximal)} • ${fs.siDeg}° ${fs.zodiacLabel}</span>)</td>
          <td class="excel-num-cell">${fs.vec[0]}</td>
          <td class="excel-num-cell">${fs.vec[1]}</td>
          <td class="excel-num-cell">${fs.vec[2]}</td>
          <td class="excel-num-cell">${fs.vec[3]}</td>
          <td class="ltr-num">1x • Σ = ${sumArr(fs.vec)}</td>
          <td class="ltr-num">—</td>
          <td>عرضه تاکتیکی</td>
        </tr>
        <tr class="comp-row">
          <td>ردیف ۷: بازیکن ۲ دلار — عرضه ماژور (<span class="ltr-num">Major=${fmtUsd(ms.proximal)} • ${ms.siDeg}° ${ms.zodiacLabel}</span>)</td>
          <td class="excel-num-cell">${ms.vec[0]}</td>
          <td class="excel-num-cell">${ms.vec[1]}</td>
          <td class="excel-num-cell">${ms.vec[2]}</td>
          <td class="excel-num-cell">${ms.vec[3]}</td>
          <td class="ltr-num">1x • Σ = ${sumArr(ms.vec)}</td>
          <td class="ltr-num">—</td>
          <td>عرضه ساختاری</td>
        </tr>
        <tr class="sum-usd-row">
          <td>🔴 ردیف ۸: <strong>تیم دلار = قطب 70° + عرضه تازه + ماژور</strong></td>
          <td class="${cellAvgCls(ut.vec[0], ut.avg)}">${ut.vec[0]}</td>
          <td class="${cellAvgCls(ut.vec[1], ut.avg)}">${ut.vec[1]}</td>
          <td class="${cellAvgCls(ut.vec[2], ut.avg)}">${ut.vec[2]}</td>
          <td class="${cellAvgCls(ut.vec[3], ut.avg)}">${ut.vec[3]}</td>
          <td class="ltr-num">Σ=${ut.sum4 ?? sumArr(ut.vec)} • avg=${Number(ut.avg || 0).toFixed(2)} → (${(ut.cmpBits || []).join(",")})</td>
          <td><span class="raml-bit-pill">${ut.bitCode} • ${ut.dots}</span></td>
          <td>${fmtScoreBadge(ut.score)} <strong>${ut.figureFa}</strong></td>
        </tr>
      `;

      if (sdVerdict) {
        const g1Note = card.sniperDemotedCToB
          ? `<span class="macro-pill flip">🎯 گیت ۱ فعال: تنزل 👑 Tier C → ⭐ Tier B (C_DEMOTED_TO_B_SD_DUAL_OPPOSE • 0.65x)</span>`
          : `<span class="macro-pill ${sd.confluence === "AGREE" ? "bias-xau" : sd.confluence === "OPPOSE" ? "bias-usd" : "calm"}">${sd.badgeFa || sd.confluence} (گیت Tier C→B ایمن)</span>`;
        sdVerdict.innerHTML = `
          <div>برنده رمل ۲×۲ عرضه و تقاضا (<span class="ltr-num">Fresh + Major</span>): ${fmtWinnerHtml(sd.winnerAction)} <span class="ltr-num">(XAU ${xt.score >= 0 ? "+" : ""}${xt.score} vs USD ${ut.score >= 0 ? "+" : ""}${ut.score})</span></div>
          <div>وضعیت گیت اول اسنایپر شکست: ${g1Note}</div>
        `;
      }
    }

    // 2. Gate 2: 2v2 TPO / Volume Profile (`2 × 1D_VA + 1 × 20D_TPO_VA + Pole`)
    const tpoStrip = $("tpo-levels-strip");
    const tpoTbody = $("tbody-raml-tpo-2v2");
    const tpoVerdict = $("verdict-raml-tpo-2v2");
    const tpoChip = $("tpo-2v2-chip");
    const lv = tpo.levels || null;
    const pl = tpo.players || null;

    if (tpoChip) {
      tpoChip.textContent = lv
        ? `سشن مرجع < T₀: ${tpo.prevDate || "--"} • 1D VA=[${fmtUsd(lv.vp1D.val)}, ${fmtUsd(lv.vp1D.vah)}]`
        : "در انتظار بازگشایی 18:00 ET";
    }

    if (tpoStrip) {
      if (lv) {
        tpoStrip.innerHTML = `
          <div class="v532-zone-card auction">
            <div class="v532-zc-top">
              <span>📊 پروفایل روز قبل (1D Session VP/TPO)</span>
              <span class="ltr-num">وزن تاکتیکی 2x</span>
            </div>
            <div class="v532-zc-price">VAL ${fmtUsd(lv.vp1D.val)} • POC ${fmtUsd(lv.vp1D.poc)} • VAH ${fmtUsd(lv.vp1D.vah)}</div>
            <div class="v532-zc-meta">
              <span>مرز تقاضا/عرضه ۱ روزه</span>
              <span class="ltr-num">70% Value Area</span>
            </div>
          </div>
          <div class="v532-zone-card auction">
            <div class="v532-zc-top">
              <span>📊 پروفایل تجمعی ۵ روزه (5D Composite)</span>
              <span class="ltr-num">VP / TPO</span>
            </div>
            <div class="v532-zc-price">VAL ${fmtUsd(lv.vp5D.val)} • POC ${fmtUsd(lv.vp5D.poc)} • VAH ${fmtUsd(lv.vp5D.vah)}</div>
            <div class="v532-zc-meta">
              <span class="ltr-num">TPO 5D: ${fmtUsd(lv.tpo5D.val)} / ${fmtUsd(lv.tpo5D.poc)} / ${fmtUsd(lv.tpo5D.vah)}</span>
            </div>
          </div>
          <div class="v532-zone-card auction">
            <div class="v532-zc-top">
              <span>📊 پروفایل تجمعی ۲۰ روزه (20D Composite)</span>
              <span class="ltr-num">وزن ساختاری 1x</span>
            </div>
            <div class="v532-zc-price">TPO: ${fmtUsd(lv.tpo20D.val)} • ${fmtUsd(lv.tpo20D.poc)} • ${fmtUsd(lv.tpo20D.vah)}</div>
            <div class="v532-zc-meta">
              <span class="ltr-num">VP 20D: ${fmtUsd(lv.vp20D.val)} / ${fmtUsd(lv.vp20D.poc)} / ${fmtUsd(lv.vp20D.vah)}</span>
            </div>
          </div>
        `;
      } else {
        tpoStrip.innerHTML = "";
      }
    }

    if (tpoTbody && tpo.xauTeam && tpo.usdTeam) {
      const xp = tpo.xauPoleVec || [0, 0, 0, 0];
      const up = tpo.usdPoleVec || [0, 0, 0, 0];
      const xt = tpo.xauTeam;
      const ut = tpo.usdTeam;
      const px1 = (pl && pl.xau1D) || { level: null, siDeg: "--", zodiacLabel: "--", weightedVec: [0, 0, 0, 0] };
      const px20 = (pl && pl.xau20D) || { level: null, siDeg: "--", zodiacLabel: "--", weightedVec: [0, 0, 0, 0] };
      const pu1 = (pl && pl.usd1D) || { level: null, siDeg: "--", zodiacLabel: "--", weightedVec: [0, 0, 0, 0] };
      const pu20 = (pl && pl.usd20D) || { level: null, siDeg: "--", zodiacLabel: "--", weightedVec: [0, 0, 0, 0] };

      tpoTbody.innerHTML = `
        <tr class="comp-row">
          <td>ردیف ۱: قطب پایه طلا (<span class="ltr-num">HOME XAU 77° + f=${tpo.fHelper}</span>)</td>
          <td class="excel-num-cell">${xp[0]}</td>
          <td class="excel-num-cell">${xp[1]}</td>
          <td class="excel-num-cell">${xp[2]}</td>
          <td class="excel-num-cell">${xp[3]}</td>
          <td class="ltr-num">Σ = ${sumArr(xp)}</td>
          <td class="ltr-num">—</td>
          <td>قطب ذاتی طلا</td>
        </tr>
        <tr class="comp-row">
          <td>ردیف ۲: بازیکن ۱ طلا (<span class="ltr-num">2 × VAL_1D = ${fmtUsd(px1.level)} • ${px1.siDeg}° ${px1.zodiacLabel}</span>)</td>
          <td class="excel-num-cell">${px1.weightedVec[0]}</td>
          <td class="excel-num-cell">${px1.weightedVec[1]}</td>
          <td class="excel-num-cell">${px1.weightedVec[2]}</td>
          <td class="excel-num-cell">${px1.weightedVec[3]}</td>
          <td class="ltr-num">ضریب 2x • Σ = ${sumArr(px1.weightedVec)}</td>
          <td class="ltr-num">—</td>
          <td>مرز پایین ارزش ۱ روزه</td>
        </tr>
        <tr class="comp-row">
          <td>ردیف ۳: بازیکن ۲ طلا (<span class="ltr-num">1 × TPO_VAL_20D = ${fmtUsd(px20.level)} • ${px20.siDeg}° ${px20.zodiacLabel}</span>)</td>
          <td class="excel-num-cell">${px20.weightedVec[0]}</td>
          <td class="excel-num-cell">${px20.weightedVec[1]}</td>
          <td class="excel-num-cell">${px20.weightedVec[2]}</td>
          <td class="excel-num-cell">${px20.weightedVec[3]}</td>
          <td class="ltr-num">ضریب 1x • Σ = ${sumArr(px20.weightedVec)}</td>
          <td class="ltr-num">—</td>
          <td>مرز پایین ارزش ۲۰ روزه</td>
        </tr>
        <tr class="sum-xau-row">
          <td>🟢 ردیف ۴: <strong>تیم طلا = قطب 77° + 2×VAL_1D + 1×VAL_20D</strong></td>
          <td class="${cellAvgCls(xt.vec[0], xt.avg)}">${xt.vec[0]}</td>
          <td class="${cellAvgCls(xt.vec[1], xt.avg)}">${xt.vec[1]}</td>
          <td class="${cellAvgCls(xt.vec[2], xt.avg)}">${xt.vec[2]}</td>
          <td class="${cellAvgCls(xt.vec[3], xt.avg)}">${xt.vec[3]}</td>
          <td class="ltr-num">Σ=${xt.sum4 ?? sumArr(xt.vec)} • avg=${Number(xt.avg || 0).toFixed(2)} → (${(xt.cmpBits || []).join(",")})</td>
          <td><span class="raml-bit-pill">${xt.bitCode} • ${xt.dots}</span></td>
          <td>${fmtScoreBadge(xt.score)} <strong>${xt.figureFa}</strong></td>
        </tr>
        <tr class="comp-row">
          <td>ردیف ۵: قطب پایه دلار (<span class="ltr-num">AWAY USD 70° + f=${tpo.fHelper}</span>)</td>
          <td class="excel-num-cell">${up[0]}</td>
          <td class="excel-num-cell">${up[1]}</td>
          <td class="excel-num-cell">${up[2]}</td>
          <td class="excel-num-cell">${up[3]}</td>
          <td class="ltr-num">Σ = ${sumArr(up)}</td>
          <td class="ltr-num">—</td>
          <td>قطب ذاتی دلار</td>
        </tr>
        <tr class="comp-row">
          <td>ردیف ۶: بازیکن ۱ دلار (<span class="ltr-num">2 × VAH_1D = ${fmtUsd(pu1.level)} • ${pu1.siDeg}° ${pu1.zodiacLabel}</span>)</td>
          <td class="excel-num-cell">${pu1.weightedVec[0]}</td>
          <td class="excel-num-cell">${pu1.weightedVec[1]}</td>
          <td class="excel-num-cell">${pu1.weightedVec[2]}</td>
          <td class="excel-num-cell">${pu1.weightedVec[3]}</td>
          <td class="ltr-num">ضریب 2x • Σ = ${sumArr(pu1.weightedVec)}</td>
          <td class="ltr-num">—</td>
          <td>مرز بالای ارزش ۱ روزه</td>
        </tr>
        <tr class="comp-row">
          <td>ردیف ۷: بازیکن ۲ دلار (<span class="ltr-num">1 × TPO_VAH_20D = ${fmtUsd(pu20.level)} • ${pu20.siDeg}° ${pu20.zodiacLabel}</span>)</td>
          <td class="excel-num-cell">${pu20.weightedVec[0]}</td>
          <td class="excel-num-cell">${pu20.weightedVec[1]}</td>
          <td class="excel-num-cell">${pu20.weightedVec[2]}</td>
          <td class="excel-num-cell">${pu20.weightedVec[3]}</td>
          <td class="ltr-num">ضریب 1x • Σ = ${sumArr(pu20.weightedVec)}</td>
          <td class="ltr-num">—</td>
          <td>مرز بالای ارزش ۲۰ روزه</td>
        </tr>
        <tr class="sum-usd-row">
          <td>🔴 ردیف ۸: <strong>تیم دلار = قطب 70° + 2×VAH_1D + 1×VAH_20D</strong></td>
          <td class="${cellAvgCls(ut.vec[0], ut.avg)}">${ut.vec[0]}</td>
          <td class="${cellAvgCls(ut.vec[1], ut.avg)}">${ut.vec[1]}</td>
          <td class="${cellAvgCls(ut.vec[2], ut.avg)}">${ut.vec[2]}</td>
          <td class="${cellAvgCls(ut.vec[3], ut.avg)}">${ut.vec[3]}</td>
          <td class="ltr-num">Σ=${ut.sum4 ?? sumArr(ut.vec)} • avg=${Number(ut.avg || 0).toFixed(2)} → (${(ut.cmpBits || []).join(",")})</td>
          <td><span class="raml-bit-pill">${ut.bitCode} • ${ut.dots}</span></td>
          <td>${fmtScoreBadge(ut.score)} <strong>${ut.figureFa}</strong></td>
        </tr>
      `;

      if (tpoVerdict) {
        const g2Note =
          card.sniperDemotionCode === "B_DEMOTED_TO_A_TPO_TIE_OPPOSE"
            ? `<span class="macro-pill flip">🎯 گیت ۲ فعال: تنزل ⭐ Tier B → 🟢 Tier A در تساوی S2R2 (B_DEMOTED_TO_A_TPO_TIE_OPPOSE • 0.52x)</span>`
            : `<span class="macro-pill ${tpo.confluence === "AGREE" ? "bias-xau" : tpo.confluence === "OPPOSE" ? "bias-usd" : "calm"}">${tpo.badgeFa || tpo.confluence} (گیت Tier B→A ایمن)</span>`;
        tpoVerdict.innerHTML = `
          <div>برنده رمل حراج بازار (<span class="ltr-num">2×1D + 1×20D TPO</span>): ${fmtWinnerHtml(tpo.winnerAction)} <span class="ltr-num">(XAU ${xt.score >= 0 ? "+" : ""}${xt.score} vs USD ${ut.score >= 0 ? "+" : ""}${ut.score})</span></div>
          <div>وضعیت گیت دوم اسنایپر تعادل: ${g2Note}</div>
        `;
      }
    }
  }

  function applyFullSessionCard(card) {
    if (!card) return;
    state.activeCard = card;
    if (card.rssMb) {
      $("hdr-rss").textContent = `RSS: ${Number(card.rssMb).toFixed(1)} MiB`;
    }
    renderHeroAndCard(card);
    renderVbaRamlMatrixBox(card);
    renderSdAndTpoDualBox(card);
    renderRosters(card);
    renderThreeMethodBar(card);
    renderTwinsExplorer(card);
    syncHeaderSelectionUI(card);
  }

  async function loadSessionByDate(targetDate, opts = {}) {
    if (!targetDate) return;
    try {
      const res = await fetch(`/api/signals/by-date?date=${encodeURIComponent(targetDate)}`);
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        showToast(`⚠ خطا در بارگذاری تاریخ: ${err.detail || res.status}`);
        return;
      }
      const data = await res.json();
      applyFullSessionCard(data);

      if (data.snapped && data.snappedNoteFa) {
        showToast(`ℹ ${data.snappedNoteFa}`);
      }
      if (opts.scrollToHero) {
        const heroEl = $("section-hero-signal");
        if (heroEl) {
          heroEl.scrollIntoView({ behavior: "smooth", block: "start" });
        }
      }
    } catch (err) {
      console.error("loadSessionByDate error:", err);
      showToast("⚠ خطا در ارتباط با سرور هنگام دریافت اطلاعات تاریخ.");
    }
  }

  async function loadHistoryLedger() {
    const params = new URLSearchParams({
      limit: "150",
      tier: state.ledgerTier,
      split: state.ledgerSplit,
      day: state.ledgerDay,
      q: state.ledgerQuery,
    });
    const res = await fetch(`/api/signals/history?${params.toString()}`);
    if (!res.ok) return;
    const data = await res.json();

    $("ledger-count-badge").textContent = `نمایش ${data.items.length} از ${data.totalMatched} سشن`;

    const kpi = data.kpi || {};
    $("lkpi-trades").textContent = `${kpi.trades ?? 0} (${kpi.dailyWins ?? 0}W-${kpi.dailyLosses ?? 0}L)`;
    if ($("lkpi-daily-wr")) {
      $("lkpi-daily-wr").textContent = `${Number(kpi.dailyWinRatePct ?? 0).toFixed(2)}%`;
    }
    $("lkpi-exec-wr").textContent = `${Number(kpi.execWinRatePct ?? 0).toFixed(2)}%`;
    $("lkpi-pf").textContent = `${Number(kpi.dailyProfitFactor ?? 0).toFixed(2)} / ${Number(kpi.profitFactor ?? 0).toFixed(2)}`;
    $("lkpi-exp").textContent = fmtSignedUsd(kpi.expectancyUsd ?? 0);
    $("lkpi-tps").textContent = `${Number(kpi.tp1HitRatePct ?? 0).toFixed(0)}% / ${Number(kpi.tp2HitRatePct ?? 0).toFixed(0)}% / ${Number(kpi.tp3HitRatePct ?? 0).toFixed(0)}%`;

    const curActiveDate = state.activeCard ? state.activeCard.sessionDate : "";

    $("tbody-history-ledger").innerHTML = (data.items || [])
      .map((r) => {
        const wdFa = WEEKDAY_FA[r.weekday] || r.weekday;
        const badgeCls = !r.isA ? "hold" : r.execWin ? "win" : "loss";
        const dailyCls = !r.isA ? "hold" : r.dailyTargetWin ? "win" : "loss";
        const dailyTxt = !r.isA ? "HOLD" : r.dailyTargetWin ? "✓ WIN" : "✗ LOSS";
        const pnlCls = !r.isA ? "" : Number(r.execPnl) >= 0 ? "pos-res" : "neg-res";
        const pnlTxt = !r.isA ? "—" : fmtSignedUsd(r.execPnl);
        const mev = r.macroEvent || {};
        const isMacroFlip = Boolean(mev.macroFlipApplied) || String(r.polarityFlipCode || "").startsWith("M");
        const macroIcon = isMacroFlip
          ? `<span class="mini-macro-tag flipped ltr-num" title="${r.polarityFlipReasonFa || mev.phaseAlignmentFa || ""}">📰🔄 ${mev.eventCode || "MACRO"}</span>`
          : mev.hasTier1Event
          ? `<span class="mini-macro-tag ltr-num" title="${mev.phaseAlignmentFa || mev.eventNameFa || ""}">📰 ${mev.eventCode}</span>`
          : "";
        const flipMini = isMacroFlip
          ? `<span class="mini-flip-tag" title="${r.polarityFlipReasonFa || "چرخش قطبیت خبر + جماتریا"}">📰🔄 چرخش قطبیت خبر + جماتریا</span>`
          : r.polarityFlipped
          ? `<span class="mini-flip-tag" title="${r.polarityFlipReasonFa || "چرخش قطبیت هوشمند"}">🔄 چرخش قطبیت هوشمند</span>`
          : "";
        const sigTxt =
          r.direction === "LONG XAU"
            ? `<span class="pos-res ltr-num">▲ LONG XAU</span> ${flipMini}`
            : r.direction === "SHORT XAU"
            ? `<span class="neg-res ltr-num">▼ SHORT XAU</span> ${flipMini}`
            : `<span class="ltr-num">🛡️ HOLD (${r.biasDirection})</span> ${flipMini}`;
        const selCls = r.date === curActiveDate ? "selected-ledger-row" : "";
        const mthPillCls = r.all3Agree ? "method-mini-pill all3" : "method-mini-pill";
        const modeShort = r.all3Agree ? "حالت ۱ ✨" : `حالت ${r.consensusMode || 2}`;
        const mthCell = `<span class="${mthPillCls}">${r.selectedMethodFa || r.selectedMethod || "LOCK3"} • ${modeShort}</span>`;

        const rConf = r.ramlS2R2Confluence || "TIE";
        const rSummary = (r.ramlS2R2 && r.ramlS2R2.summaryFa) || "";
        const ramlMini = !r.isA
          ? ""
          : r.sniperDemotedCToB
          ? ` <span class="mini-macro-tag flipped" title="${r.sniperDemotionReasonFa || rSummary}">🎯C→B (SD)</span>`
          : r.sniperDemotionCode === "B_DEMOTED_TO_A_TPO_TIE_OPPOSE"
          ? ` <span class="mini-macro-tag flipped" title="${r.sniperDemotionReasonFa || rSummary}">🎯B→A (TPO)</span>`
          : r.sniperDemotedBToA
          ? ` <span class="mini-macro-tag flipped" title="${r.sniperDemotionReasonFa || rSummary}">🎯B→A (S2R2)</span>`
          : rConf === "AGREE"
          ? ` <span class="mini-macro-tag" title="${rSummary}">🎯1.3x</span>`
          : rConf === "OPPOSE"
          ? ` <span class="mini-macro-tag flipped" title="${rSummary}">⚠️0.65x</span>`
          : "";

        return `
          <tr class="clickable-ledger-row ${selCls}" data-date="${r.date}" title="کلیک برای بارگذاری کامل رادار تاریخ ${r.date}">
            <td><strong class="ltr-num">🔍 ${r.date}</strong> ${macroIcon}</td>
            <td>${wdFa}</td>
            <td>${mthCell}</td>
            <td><span class="ltr-num">${r.tierBadge} (${Number(r.kellyMultiplier).toFixed(2)}x)</span>${ramlMini}</td>
            <td>${sigTxt}</td>
            <td class="ltr-num">${Number(r.winProbPct).toFixed(1)}%</td>
            <td class="ltr-num">${fmtUsd(r.entryPrice)} / ${fmtUsd(r.sl)}</td>
            <td class="ltr-num">${fmtUsd(r.tp1)} • ${fmtUsd(r.tp2)} • ${fmtUsd(r.tp3)}</td>
            <td class="ltr-num">${fmtSignedUsd(r.actualMove)} (${r.actualDir})</td>
            <td><span class="outcome-chip ${dailyCls}">${dailyTxt}</span></td>
            <td><span class="outcome-chip ${badgeCls}">${r.outcomeBadge}</span></td>
            <td><strong class="ltr-num ${pnlCls}">${pnlTxt}</strong></td>
          </tr>
        `;
      })
      .join("");
  }

  async function initialBoot() {
    try {
      const [healthRes, summaryRes, todayRes] = await Promise.all([
        fetch("/api/health"),
        fetch("/api/stats/summary"),
        fetch("/api/signals/today"),
      ]);

      if (healthRes.ok) {
        const h = await healthRes.json();
        $("hdr-version").textContent = `v${h.version}`;
        $("hdr-rss").textContent = `RSS: ${Number(h.rssMb).toFixed(1)} MiB`;
        $("hdr-updated").textContent = `UTC: ${h.lastUpdatedUtc}`;
      }

      if (summaryRes.ok) {
        state.summaryPayload = await summaryRes.json();
        renderBenchmarkStrip(state.summaryPayload);
      }

      if (todayRes.ok) {
        state.todayPayload = await todayRes.json();
        state.liveDate = state.todayPayload.liveSession?.sessionDate || state.todayPayload.sessionDate || "";
        state.nextPreviewDate = state.todayPayload.nextSessionPreview?.sessionDate || "";
        applyFullSessionCard(state.todayPayload.liveSession || state.todayPayload);
      }

      await loadHistoryLedger();
    } catch (err) {
      console.error("Dashboard boot error:", err);
    }
  }

  function bindEvents() {
    // Quick Tabs: Live Session vs Next Rollover Preview
    $("tab-live-session").addEventListener("click", () => {
      if (state.todayPayload && state.todayPayload.liveSession) {
        applyFullSessionCard(state.todayPayload.liveSession);
      } else if (state.liveDate) {
        loadSessionByDate(state.liveDate);
      }
    });

    $("tab-next-session").addEventListener("click", () => {
      if (state.todayPayload && state.todayPayload.nextSessionPreview) {
        applyFullSessionCard(state.todayPayload.nextSessionPreview);
      } else if (state.nextPreviewDate) {
        loadSessionByDate(state.nextPreviewDate);
      }
    });

    // Date Picker Input + Prev/Next Session Buttons
    $("session-date-picker").addEventListener("change", (e) => {
      const val = e.target.value;
      if (val) {
        loadSessionByDate(val);
      }
    });

    $("btn-prev-session").addEventListener("click", () => {
      if (state.prevNavDate) {
        loadSessionByDate(state.prevNavDate);
      }
    });

    $("btn-next-session").addEventListener("click", () => {
      if (state.nextNavDate) {
        loadSessionByDate(state.nextNavDate);
      }
    });

    // Delegated click handler on History Ledger rows
    $("tbody-history-ledger").addEventListener("click", (e) => {
      const row = e.target.closest("tr.clickable-ledger-row");
      if (!row || !row.dataset.date) return;
      loadSessionByDate(row.dataset.date, { scrollToHero: true });
    });

    // Live Refresh Button
    const btnRefresh = $("btn-live-refresh");
    btnRefresh.addEventListener("click", async () => {
      btnRefresh.disabled = true;
      $("refresh-icon").classList.add("spin");
      try {
        const res = await fetch("/api/refresh", { method: "POST" });
        if (res.ok) {
          const fresh = await res.json();
          state.todayPayload = fresh;
          state.liveDate = fresh.liveSession?.sessionDate || fresh.sessionDate || state.liveDate;
          state.nextPreviewDate = fresh.nextSessionPreview?.sessionDate || state.nextPreviewDate;
          $("hdr-rss").textContent = `RSS: ${Number(fresh.rssMb).toFixed(1)} MiB`;
          $("hdr-updated").textContent = `UTC: ${fresh.lastUpdatedUtc}`;
          applyFullSessionCard(fresh.liveSession || fresh);
          showToast(
            `✓ بروزرسانی زنده انجام شد (${fresh.feedSource} • Spot ${fmtUsd(fresh.spotPrice)} • RSS ${fresh.rssMb} MiB)`
          );
        }
      } catch (err) {
        console.error("Refresh failed:", err);
      } finally {
        btnRefresh.disabled = false;
        $("refresh-icon").classList.remove("spin");
      }
    });

    // Persistent Collapsible Boxes & Accordions (v5.3.2 localStorage with v5.3.1 migration)
    const COLLAPSED_STORAGE_KEY = "xauusd_collapsed_boxes_v532";
    const LEGACY_COLLAPSED_KEY = "xauusd_collapsed_boxes_v531";
    const TWINS_DRAWER_STORAGE_KEY = "xauusd_twins_drawer_v532";

    const loadCollapsedSet = () => {
      try {
        const raw =
          window.localStorage.getItem(COLLAPSED_STORAGE_KEY) ||
          window.localStorage.getItem(LEGACY_COLLAPSED_KEY);
        if (!raw) return new Set();
        const parsed = JSON.parse(raw);
        return Array.isArray(parsed) ? new Set(parsed.map(String)) : new Set();
      } catch (_e) {
        return new Set();
      }
    };

    const saveCollapsedSet = (setObj) => {
      try {
        window.localStorage.setItem(COLLAPSED_STORAGE_KEY, JSON.stringify(Array.from(setObj)));
      } catch (_e) {
        // Ignore storage quota / privacy mode errors
      }
    };

    const applyTwinsDrawerState = (expanded) => {
      state.twinsExpanded = Boolean(expanded);
      const drawer = $("matched-twins-drawer");
      if (drawer) drawer.classList.toggle("collapsed", !state.twinsExpanded);
      const btnTw = $("btn-toggle-twins");
      if (btnTw) btnTw.setAttribute("aria-expanded", String(state.twinsExpanded));
      const arrTw = $("tw-toggle-arrow");
      if (arrTw) arrTw.textContent = state.twinsExpanded ? "▾" : "▸";
      try {
        window.localStorage.setItem(TWINS_DRAWER_STORAGE_KEY, state.twinsExpanded ? "1" : "0");
      } catch (_e) {
        // Ignore storage errors
      }
    };

    const applyCollapsedStateToBox = (collapseId, isCollapsed) => {
      if (!collapseId) return;
      const boxEl = document.querySelector(`.collapsible-box[data-collapse-id="${collapseId}"]`);
      if (boxEl) {
        boxEl.classList.toggle("is-collapsed", Boolean(isCollapsed));
      }
      document
        .querySelectorAll(`button.collapse-toggle-btn[data-collapse-trigger="${collapseId}"]`)
        .forEach((btn) => {
          btn.setAttribute("aria-expanded", isCollapsed ? "false" : "true");
          const chev = btn.querySelector(".collapse-chevron");
          if (chev) chev.textContent = isCollapsed ? "▸" : "▾";
          const lbl = btn.querySelector(".collapse-lbl");
          if (lbl) lbl.textContent = isCollapsed ? "باز کردن" : "جمع کردن";
        });
    };

    const collapsedSet = loadCollapsedSet();
    document.querySelectorAll(".collapsible-box[data-collapse-id]").forEach((boxEl) => {
      const cid = boxEl.getAttribute("data-collapse-id");
      applyCollapsedStateToBox(cid, collapsedSet.has(cid));
    });

    try {
      const savedTw = window.localStorage.getItem(TWINS_DRAWER_STORAGE_KEY);
      if (savedTw === "0" || savedTw === "1") {
        applyTwinsDrawerState(savedTw === "1");
      }
    } catch (_e) {
      // Ignore storage errors
    }

    document.addEventListener("click", (e) => {
      const trigger = e.target.closest("[data-collapse-trigger]");
      if (!trigger) return;
      const interactiveOther = e.target.closest(
        "a, input, select, textarea, button:not([data-collapse-trigger])"
      );
      if (interactiveOther && trigger.contains(interactiveOther)) return;

      const cid = trigger.getAttribute("data-collapse-trigger");
      if (!cid) return;
      const nextCollapsed = !collapsedSet.has(cid);
      if (nextCollapsed) {
        collapsedSet.add(cid);
      } else {
        collapsedSet.delete(cid);
      }
      applyCollapsedStateToBox(cid, nextCollapsed);
      saveCollapsedSet(collapsedSet);
    });

    const btnExpandAll = $("btn-expand-all-boxes");
    if (btnExpandAll) {
      btnExpandAll.addEventListener("click", () => {
        collapsedSet.clear();
        document.querySelectorAll(".collapsible-box[data-collapse-id]").forEach((boxEl) => {
          applyCollapsedStateToBox(boxEl.getAttribute("data-collapse-id"), false);
        });
        saveCollapsedSet(collapsedSet);
        applyTwinsDrawerState(true);
      });
    }

    const btnCollapseAll = $("btn-collapse-all-boxes");
    if (btnCollapseAll) {
      btnCollapseAll.addEventListener("click", () => {
        document.querySelectorAll(".collapsible-box[data-collapse-id]").forEach((boxEl) => {
          const cid = boxEl.getAttribute("data-collapse-id");
          if (cid) {
            collapsedSet.add(cid);
            applyCollapsedStateToBox(cid, true);
          }
        });
        saveCollapsedSet(collapsedSet);
        applyTwinsDrawerState(false);
      });
    }

    // Twins Drawer Toggle
    $("btn-toggle-twins").addEventListener("click", () => {
      applyTwinsDrawerState(!state.twinsExpanded);
    });

    // Ledger Tier Pills
    document.querySelectorAll(".filter-pill").forEach((pill) => {
      pill.addEventListener("click", () => {
        document.querySelectorAll(".filter-pill").forEach((p) => p.classList.remove("active"));
        pill.classList.add("active");
        state.ledgerTier = pill.dataset.tier || "ALL";
        loadHistoryLedger();
      });
    });

    // Ledger Selects & Search
    $("flt-split").addEventListener("change", (e) => {
      state.ledgerSplit = e.target.value;
      loadHistoryLedger();
    });
    $("flt-day").addEventListener("change", (e) => {
      state.ledgerDay = e.target.value;
      loadHistoryLedger();
    });
    $("flt-search").addEventListener("input", (e) => {
      window.clearTimeout(state.searchDebounce);
      state.searchDebounce = window.setTimeout(() => {
        state.ledgerQuery = e.target.value;
        loadHistoryLedger();
      }, 220);
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    bindEvents();
    initialBoot();
  });
})();
