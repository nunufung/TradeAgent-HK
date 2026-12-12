# TradeAgent-HK

Hong Kong equity and options research using four independent TradingAgents analysts, dated public news and fail-closed option rules. Research output is not an instruction to place trades.

## Daily operation

The 10:00 Hong Kong time decision card now runs in ChatGPT, with a separate post-close review. The automatic GitHub/DeepSeek morning report and its Telegram copy are retired. The legacy GitHub artifact audit is manual; it does not monitor ChatGPT delivery.

## Legacy GitHub research (on demand)

- Explicit Telegram stock requests remain supported through the existing bridge. Automatic polling stays disabled.
- To request paid research explicitly, manually run `HK Daily Report` with no ticker and `recover_daily=false`, or use the existing dated recovery request on `main`. Manual and on-demand research can still incur DeepSeek charges.
- `recover_daily=true` can send a saved same-day report to Telegram without restarting research. Delivery claims and receipts remain in force for these explicit requests.

See [DAILY_TOKEN_POLICY.md](DAILY_TOKEN_POLICY.md) for legacy budget and delivery controls and [REPORT_FORMAT.md](REPORT_FORMAT.md) for the report format.

## Options research discipline

Stock ratings and option entries are assessed separately. Missing quotes, incomplete analysis or unknown account risk prevent an unconditional entry recommendation. Current numerical screening uses 21–45 DTE, |Delta| ≤0.10, spread ≤30%, OI ≥100, volume ≥1, margin/premium ≤10x and quotes no older than 30 minutes. Numerical eligibility does not replace event, technical or account review. New entries are assessed after 10:00 HKT.

Take-profit handling starts at 50–70% of original premium captured. Losses greater than 100% of original premium require closing, reducing or a qualifying roll. Short puts require support and assignment capacity; short calls require resistance and verified coverage/risk capacity. No workflow here authorizes automatic trading.

## Reviewed book context

The reviewed Psychology of Money risk skill is loaded into four-analyst research. Project option rules take precedence. Conversion, provenance and runtime audit details are in [BOOK_TO_SKILL.md](BOOK_TO_SKILL.md).

## FinRL strategy research

The optional [FinRL integration](FINRL_INTEGRATION.md) adds HK stock reinforcement-learning training and held-out backtesting, with A2C/PPO and optional DDPG/SAC/TD3, cost assumptions and benchmark comparisons. Run it through **Actions → FinRL Research → Run workflow** or the local CLI. Saved results can feed the daily strategy-backtest section through the existing explicit research-input setting. Training runs separately; outputs are historical stock simulations and cannot authorize option entries.

## Kronos forecasts

The [Kronos Skill](skills/kronos/SKILL.md) guides candlestick forecasting and separate option risk checks. The independent **Kronos Forecast** workflow downloads reviewed Kronos-small/base-tokenizer weights and forecasts five HKEX sessions for Tencent (0700) and Alibaba (9988), using 400 adjusted completed daily bars from Yahoo Finance. It runs at 03:17 HKT, on relevant code pushes, or manually; each run records weight revisions, inputs, sampling parameters and generated candles in an artifact.

The legacy GitHub report, when explicitly requested, downloads the latest successful artifact and includes a concise model scenario in its existing single Telegram message. Missing, invalid or older-than-26-hour forecasts produce an explicit unavailable notice. Inference runs separately with a 20-minute job limit, uses no DeepSeek calls and cannot delay the existing morning research job. These are uncalibrated five-path mean research scenarios, not backtested strategy returns, analyst consensus or option-entry approval. Review Actions artifacts and actual delivery receipts to verify live operation.

## Fincept Terminal research

The [Fincept Skill](skills/fincept-terminal/SKILL.md) now has a bounded headless adapter: `fincept_research.py` downloads and verifies the reviewed upstream time-series module, and actually calls its `forecast_arima` function. It uses fixed ARIMA(1,1,1) on 400 log adjusted daily closes to forecast five HKEX sessions for every member of the GitHub watchlist's `bluechip` group (including 2800 ETF). This is a statistical module integration, not a running desktop terminal or an autonomous Fincept agent team.

**Fincept Research** runs independently at 03:07 HKT with pinned dependencies and no LLM calls. Manual/code-push runs also perform 24 chronological five-session validation windows per stock. The legacy GitHub research job, when explicitly requested, reads the latest successful artifact and includes a short, dated Fincept line in its single Telegram report. Missing, invalid, unknown-source or older-than-26-hour artifacts produce an unavailable notice; inference never runs inside the paid research/delivery process. Convergence failures and missing exchange dates are disclosed, never filled with synthetic successful forecasts.

[Initial real-data validation](research/fincept-bluechips-2026-10-25/REPORT.md) includes per-stock forecasts, input hashes, failures, baseline comparisons and limitations. Yahoo Finance remains the underlying provider and is not independently certified. Forecast metrics are not trading or option-profit validation; project option gates and delivery receipts remain independent.

## Ponytail development efficiency

The [Ponytail Skill](skills/ponytail/SKILL.md), adapted from [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail), guides the smallest complete code change, reuse of existing helpers, targeted reads and concise explanations while preserving necessary tests and validation. It is discoverable through `.agents/skills/ponytail`. This is a development Skill, not a runtime token compressor: registration does not change DeepSeek prompts, budgets, the four analysts, option gates or Telegram delivery. Actual provider usage remains measured through the existing token ledger; no savings percentage is claimed from installation alone.

## Harness2 continuous improvement

The [Harness2 Skill](skills/harness2/SKILL.md) is discoverable in `.agents/skills/harness2`. Use it during report reviews to compare one candidate against the current baseline and keep [evidence-backed lessons](skills/harness2/references/lessons.md) for future reviews. The existing Production Health Audit provides delivery and research evidence. Candidate changes run offline by default and go through review before adoption.

## API Anything public research

After merging, run **Actions → API Anything Public Research → Run workflow**. Enter public Hacker News search terms (the default is `Hong Kong`), then download the `api-anything-research` artifact from the completed run. The query goes to Algolia. The JSON contains the query, collection time and matching public stories. A successful search can return an empty list. Treat story text and links as untrusted research material.

This manual job builds [API Anything](https://github.com/goodnight000/api-anything/tree/d40abd44f171c5cc444f1ac6b947afefa8605b78) using its pinned source and dependency lock. It calls one bundled, anonymous, read-only operation over plain HTTP with disposable session state. The job uses no repository secrets and has read-only GitHub permissions. Its artifact is for manual review and has no consumer in the daily reports, options screens, broker integration or Telegram delivery.

## Validation

Run `python -m unittest discover -s tests`. Chinese PDF tests need an available CJK font (set `TAHK_CJK_FONT` when needed). Local tests do not prove live API savings or confirmed Telegram delivery; check the next production run's token ledger and delivery receipt.


A dated recovery request with `retry_incomplete: true` explicitly permits one repair session for that request commit, restoring the same-day token ledger and reviewing one stock within the existing total budget. It requires a confirmed same-day Telegram receipt and updates that existing notice with `editMessageText`; it does not send a second daily message. Normal schedules cannot request this extra session. Truncated model outputs remain rejected; the per-call output allowance is 4,096 tokens to accommodate the real structured analyst reports.
