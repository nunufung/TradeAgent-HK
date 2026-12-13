"""Offline ratio calculator. An indicative ratio is not an actionable trade."""
import argparse


def calc_rr(long_price, short_price, debit):
    return round((short_price - long_price) / debit, 2) if debit else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--long", type=float, required=True)
    parser.add_argument("--short", type=float, required=True)
    parser.add_argument("--debit", type=float, required=True)
    args = parser.parse_args()
    print(calc_rr(args.long, args.short, args.debit))
