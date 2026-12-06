# Offline RL policy challenger

This experiment does not replace the existing FinRL A2C/PPO research or modify any production workflow. It compares a tabular Q-learner with a 20-session momentum rule and cash, under the same single-stock-or-cash constraint. State includes lagged stock momentum, a basket-based market regime, and the stock already held. The reward is the log of net portfolio growth, with one fee per side. Each candidate uses the same simulated next-open convention; a switch pays both sides. Unknown Q states default to cash.

Train on 252 rolling sessions and evaluate 63 unseen sessions per fold. Freeze the Q table within each fold; skip the not-yet-realized transition at each training/test boundary. Capital and holdings carry across evaluation folds. No final liquidation cost is assumed. Run both 20 and 40 bps per side as hypothetical friction, not verified fees.

## Reproduce

Use an aligned HKD CSV with columns `date,tic,open,close`, consistent corporate-action adjustments, and no missing prices. No account, position, broker, Telegram, OpenD or Futu data is needed.

```sh
python -m pip install numpy pandas
python -m unittest discover -s rl-shadow -v
python rl-shadow/rl_policy_challenger.py --data YOUR_STOCK_BARS.csv --source 'source and adjustment method' --output rl-backtest.json
```

## First historical run (2026-12-06)

Yahoo Finance adjusted daily bars for 0700, 1810 and 9988, observed from 2021-01-04 to 2026-12-04. Adjusted open is raw open multiplied by adjusted-close / raw-close. 18 complete unseen folds, 1,134 evaluated sessions, with decisions from 2022-02-14 through 2026-09-24; the incomplete final fold was omitted. Raw bars are not redistributed here.

| Cost per side | Q-learning net return / max drawdown | Momentum net return / max drawdown | Cash |
|---|---:|---:|---:|
| 20 bps | -46.41% / 53.79% | -41.36% / 59.53% | 0.00% |
| 40 bps | -72.86% / 75.85% | -65.05% / 66.41% | 0.00% |

**Do not promote.** Q-learning had shallower drawdown at 20 bps but lagged momentum on net return, traded more (399 vs 258 sides at 20 bps), and both lost to cash. The fixed three-name sample is not a point-in-time broad market sample. This test did not measure the current 10:00 report or the existing FinRL algorithms on the same input. No option fills, margin, fees from a real account, or profits are inferred.

Before any further tuning, reserve untouched evaluation data. A useful follow-up is a point-in-time comparison against the current 10:00 rule and a simple no-switch/hold control, using the same timestamps and friction. Collect proposed actions and observed results privately in the existing morning/close review loop; keep option gates unchanged and skip any option simulation without historical contract-level bid/ask and an auditable fill model.
