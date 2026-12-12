"""Compare a saved daily_stock_analysis report with a TradeAgent-HK card offline."""

import argparse
from datetime import datetime, timedelta
import hashlib
import json
from pathlib import Path
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


HKT = ZoneInfo("Asia/Hong_Kong")
MAX_BYTES = 4 * 1024 * 1024
DSA_ACTIONS = ("buy", "add", "hold", "reduce", "sell", "watch", "avoid", "alert")
LEVELS = ("ideal_buy", "secondary_buy", "stop_loss", "take_profit")


def hk_ticker(value):
    # DSA stores HK equities as five digits or uses hkNNNNN / NNNN.HK.
    if isinstance(value, str):
        match = re.fullmatch(r"(?:hk([0-9]{4,5})|([0-9]{4,5})(?:\.hk)?)",
                             value.strip(), re.IGNORECASE)
        if match and int(match.group(1) or match.group(2)):
            return (match.group(1) or match.group(2)).zfill(5)
    raise ValueError("ticker must be a four- or five-digit HK security code")


def timestamp(value, field, source_tz=None):
    if not isinstance(value, str) or not re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}[T ][0-9]{2}:[0-9]{2}.*", value
    ):
        raise ValueError(f"{field} must be an ISO date and time")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        if source_tz is None:
            raise ValueError(f"{field} has no timezone; report time needs --source-timezone")
        parsed = parsed.replace(tzinfo=source_tz)
    return parsed.astimezone(HKT)


def level(value):
    if not isinstance(value, (str, int, float)) or isinstance(value, bool):
        return None
    price = str(value).strip()
    if re.fullmatch(r"[0-9]{1,7}(?:\.[0-9]{1,6})?", price) and float(price) > 0:
        return price
    return None


def compare(raw, ticker, as_of, card_action, source_tz=None):
    report = json.loads(raw)
    if not isinstance(report, dict):
        raise ValueError("expected a DSA history detail JSON object")
    meta, summary = report.get("meta"), report.get("summary")
    if not isinstance(meta, dict) or not isinstance(summary, dict):
        raise ValueError("DSA history detail must contain meta and summary")
    if meta.get("asset_type") not in (None, "stock"):
        raise ValueError("index or unsupported asset type is not eligible")
    if hk_ticker(meta.get("stock_code")) != hk_ticker(ticker):
        raise ValueError("DSA ticker does not match the original TradeAgent-HK card")
    cutoff = timestamp(as_of, "card cutoff")
    created = timestamp(meta.get("created_at"), "DSA report time", source_tz)
    if created > cutoff:
        raise ValueError("DSA report was created after the card cutoff")
    if cutoff - created > timedelta(hours=26):
        raise ValueError("DSA report is stale (more than 26 hours before cutoff)")
    strategy = report.get("strategy")
    if not isinstance(strategy, dict):
        strategy = {}
    action = summary.get("action")
    return {
        "source": "ZhuLinsen/daily_stock_analysis",
        "research_only": True,
        "ticker": hk_ticker(ticker),
        "dsa_report_created_hkt": created.isoformat(),
        "card_cutoff_hkt": cutoff.isoformat(),
        "tradeagent_action": card_action,
        "dsa_action": action if action in DSA_ACTIONS else None,
        "dsa_levels": {key: level(strategy.get(key)) for key in LEVELS},
        "input_sha256": hashlib.sha256(raw).hexdigest(),
        "limitations": "Creation time only; no proof of publication, quote freshness, trigger, or fill.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="Saved DSA history-detail JSON")
    parser.add_argument("--ticker", required=True, help="HK ticker from the original card")
    parser.add_argument("--as-of", required=True, help="Original analysis cutoff with UTC offset")
    parser.add_argument("--card-action", required=True,
                        choices=("BUY", "SELL", "HOLD", "WAIT", "NO_TRADE", "REDUCE"))
    parser.add_argument("--source-timezone",
                        help="IANA timezone of the DSA instance; only for a report without offset")
    args = parser.parse_args()
    try:
        source_tz = ZoneInfo(args.source_timezone) if args.source_timezone else None
        with args.report.open("rb") as file:
            raw = file.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("input exceeds the 4 MiB limit")
        result = compare(raw, args.ticker, args.as_of, args.card_action, source_tz)
    except (OSError, ValueError, OverflowError, RecursionError, ZoneInfoNotFoundError) as exc:
        parser.exit(2, f"dsa-review: {exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
