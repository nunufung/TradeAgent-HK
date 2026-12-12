"use strict";
(() => {
  const actions = ["BUY","SELL","HOLD","WAIT","NO_TRADE","REDUCE"];
  const dsaActions = ["buy","add","hold","reduce","sell","watch","avoid","alert"];
  const levels = {ideal_buy:"理想入場", secondary_buy:"次選入場", stop_loss:"止蝕", take_profit:"目標"};
  const price = value => {
    if (typeof value !== "string" && typeof value !== "number") return null;
    const s = String(value).trim();
    return /^\d{1,7}(?:\.\d{1,6})?$/.test(s) && Number(s) > 0 ? s : null;
  };
  const ticker = value => {
    if (typeof value !== "string" || !/^\d{4,5}$/.test(value.trim()) || Number(value) === 0) {
      throw Error("請輸入 4 或 5 位港股代號。");
    }
    return value.trim().padStart(5,"0");
  };
  function hkt(value, local = false) {
    const match = typeof value === "string" &&
      (local ? /^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2})(?::([0-5]\d))?$/ :
        /^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2})(?::([0-5]\d)(?:\.(\d{1,6}))?)?\+08:00$/).exec(value);
    if (!match) throw Error("請使用有效嘅香港日期時間。");
    const wall = match[1] + ":" + (match[2] || "00") + "." + (match[3] || "").padEnd(3,"0").slice(0,3);
    const ms = Date.parse(wall + "+08:00");
    if (!Number.isFinite(ms) || new Date(ms + 8*3600000).toISOString().slice(0,23) !== wall) {
      throw Error("請使用有效嘅香港日期時間。");
    }
    // Preserve sub-millisecond precision when comparing saved report and card.
    return ms * 1000 + Number((match[3] || "").padEnd(6,"0").slice(3,6));
  }
  function readDsa(raw, card) {
    if (!raw.trim()) return null;
    if (raw.length > 16384) throw Error("DSA JSON 太長，請只貼匯入器輸出。");
    let data;
    try { data = JSON.parse(raw); } catch { throw Error("DSA JSON 格式不符，請貼匯入器輸出。"); }
    if (!data || data.source !== "ZhuLinsen/daily_stock_analysis" || data.research_only !== true) {
      throw Error("請貼由 dsa-review.py 產生嘅研究 JSON，唔好貼原始報告。");
    }
    const cutoff = hkt(card.cutoff,true);
    const saved = hkt(data.card_cutoff_hkt);
    const created = hkt(data.dsa_report_created_hkt);
    if (ticker(data.ticker) !== ticker(card.ticker) || saved !== cutoff || data.tradeagent_action !== card.action) {
      throw Error("DSA 對照嘅代號、截止時間或原判斷唔相符。");
    }
    if (created > cutoff || cutoff - created > 26*3600000000) {
      throw Error("DSA 建立時間晚過原卡截止，或者已過 26 小時。");
    }
    return {action:dsaActions.includes(data.dsa_action) ? data.dsa_action : null,
      created:data.dsa_report_created_hkt.replace("T"," ").replace("+08:00"," HKT"),
      levels:Object.fromEntries(Object.keys(levels).map(key => [key,price(data.dsa_levels?.[key])]))};
  }
  function reviewOutcome({reference,close,direction,trigger="unknown",fill="unknown"}) {
    const ref = price(reference), end = price(close);
    if ((reference && !ref) || (close && !end)) throw Error("參考價同收市價必須係正數。");
    if (!["unknown","not-triggered","triggered"].includes(trigger) ||
        !["unknown","not-filled","filled"].includes(fill)) throw Error("請揀有效嘅觸發同成交狀態。");
    if (fill === "filled" && trigger !== "triggered") throw Error("未確認觸發，唔可以標記為已成交。");
    const change = ref && end ? (Number(end)-Number(ref))/Number(ref)*100 : null;
    const score = change === null || !["up","down"].includes(direction) ? "unscored" :
      change === 0 ? "flat" : (change > 0) === (direction === "up") ? "hit" : "miss";
    return {reference:ref,close:end,change,direction:score,trigger,fill:trigger === "not-triggered" ? "not-applicable" : fill};
  }
  if (typeof module !== "undefined" && module.exports) module.exports = {readDsa,reviewOutcome};
  if (typeof document === "undefined") return;
  const el = id => document.getElementById("close-review-" + id);
  const form = el("form");
  if (!form) return;
  const value = id => el(id).value.trim();
  const put = (id,text) => { el(id).textContent = text; };
  const directionLabel = {hit:"符合",miss:"不符",flat:"持平",unscored:"不計分"};
  const triggerLabel = {unknown:"未核實","not-triggered":"未觸發",triggered:"已核實觸發"};
  const fillLabel = {unknown:"未核實","not-applicable":"不適用","not-filled":"未成交",filled:"已核實成交"};
  form.addEventListener("reset", () => {
    el("results").hidden = true;
    put("message","");
    ["card","dsa","actual","scores"].forEach(id => put(id,""));
  });
  form.addEventListener("input", () => { el("results").hidden = true; put("message",""); });
  const preview = el("preview");
  preview.addEventListener("click", () => {
    el("results").hidden = true;
    put("message","");
    if (!form.reportValidity()) return;
    try {
      const card = {ticker:ticker(value("ticker")),cutoff:value("cutoff"),action:value("action")};
      hkt(card.cutoff,true);
      if (!actions.includes(card.action)) throw Error("請揀原卡判斷。");
      const outcome = reviewOutcome(Object.fromEntries(
        ["reference","close","direction","trigger","fill"].map(key => [key,value(key)])));
      const horizon = value("horizon");
      if ((outcome.close || outcome.trigger !== "unknown" || outcome.fill !== "unknown") && !horizon) {
        throw Error("填咗市況或觸發／成交狀態，就要填覆盤日期。");
      }
      if (horizon && hkt(horizon + "T00:00",true) < hkt(card.cutoff.slice(0,10) + "T00:00",true)) {
        throw Error("覆盤日期唔可以早過原卡。");
      }
      let dsa, dsaError;
      try { dsa = readDsa(value("json"),card); } catch (e) { dsaError = e.message; }
      put("card", card.ticker + " · " + card.action + " · " + card.cutoff.replace("T"," ") + " HKT" +
        (outcome.reference ? " · 參考 HK$" + outcome.reference : ""));
      put("dsa", dsa ? [dsa.action?.toUpperCase() || "未有標準判斷", dsa.created,
        ...Object.entries(dsa.levels).filter(([,v]) => v).map(([k,v]) => levels[k] + " HK$" + v)].join(" · ") :
        (dsaError ? "不採納：" + dsaError : "未提供 DSA 報告"));
      const move = outcome.change === null ? "" : "（" + (outcome.change > 0 ? "+" : "") + outcome.change.toFixed(2) + "%）";
      put("actual", (horizon ? horizon + " · " : "") + (outcome.close ? "收市 HK$" + outcome.close + move : "未提供收市價"));
      put("scores", "方向：" + directionLabel[outcome.direction] + " ｜ 觸發：" +
        triggerLabel[outcome.trigger] + " ｜ 成交：" + fillLabel[outcome.fill]);
      el("results").hidden = false;
    } catch (e) { put("message",e.message); }
  });
  // Never allow this form to navigate or send parameters, even via Enter.
  form.addEventListener("submit", event => { event.preventDefault(); preview.click(); });
  preview.disabled = false;
})();
