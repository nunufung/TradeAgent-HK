# Daily Stock Analysis: offline close-review comparison

The Douyin demo shows [Daily Stock Analysis (DSA)](https://github.com/ZhuLinsen/daily_stock_analysis), an MIT-licensed upstream project. This adapter was checked against [upstream history-detail schema at 89c1c58](https://github.com/ZhuLinsen/daily_stock_analysis/blob/89c1c584c3cf06d37a2715cacfe222268346f418/api/v1/schemas/history.py). No upstream code, UI, model provider or scheduling configuration is copied.

## Use an existing report

1. From your own existing DSA instance, save the JSON response body for the stock's **already completed** report from `GET /api/v1/history/{record_id}`. Use the authenticated instance you already have access to. The adapter never contacts that instance. Do not use an analysis or refresh endpoint to obtain evidence for an earlier cutoff.
2. Pass the original TradeAgent-HK card's ticker, analysis cutoff and action. For example, for a saved Tencent report and a card that said WAIT:

   ```sh
   python scripts/dsa-review.py /path/to/report.json \
     --ticker 00700 --as-of '2026-12-08T10:06:00+08:00' --card-action WAIT
   ```

   Add `--source-timezone Asia/Hong_Kong` only if the saved report has no offset and you know the DSA instance wrote Hong Kong time. An unknown timezone means unavailable, not Hong Kong by default.
3. The output can be pasted into ChatGPT as an **external research comparison**. It keeps the original card's action and DSA's action and numeric reference levels separate. Free-text model output and private portfolio details are not copied. Keep raw exports out of Git.

Wrong ticker, index, missing timestamp, future report or more than 26 hours of age are rejected. The age is measured at the original cutoff and is a report-only screen, not a live option quote check. DSA creation time cannot prove publication before the card, when the underlying quotes were recorded, or that anything filled. Independently verify the source and time before using the comparison; if material, mark missing evidence rather than scoring a trade. DSA's action labels and levels are never treated as the TradeAgent-HK signal, a fill, or a change to its risk rules.

The 10:00 HKT ChatGPT card, after-close report, current strategy and all schedules are unchanged. No new service, account, paid API, order path, or alert is required by this importer. If there is no saved DSA report, omit the comparison; the normal review still works.

## Dashboard worksheet

Open **每日建議 → 收市覆盤** on the Hugging Face dashboard. Enter the original card's stock code, cutoff (HKT, including reported seconds when applicable) and action, then optionally paste the comparison command's JSON output. Enter the original review date, actual close and independently established trigger and fill status. The worksheet treats the DSA result as a reference, and does not score an unstated direction or turn a price crossing into a fill. This form operates only in the current browser tab; nothing is published, stored, synced, or sent by the worksheet. It does not fetch ChatGPT cards or start a DSA run.
