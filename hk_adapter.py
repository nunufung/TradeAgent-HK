"""Compatibility shim for the retired hosted analysis route."""
import sys

def to_ticker(num: str) -> str:
    clean = str(num).strip().upper().replace(".HK","").lstrip("0")
    mapping = {"700":"0700.HK","2800":"2800.HK","1299":"1299.HK","9988":"9988.HK","388":"0388.HK","5":"0005.HK"}
    return mapping.get(clean, f"{clean.zfill(4)}.HK")

def run_market_agent(hk_code: str):
    raise RuntimeError("Legacy GitHub model execution retired; request the analysis in ChatGPT.")


if __name__ == "__main__":
    sys.exit("Legacy GitHub model execution retired; request the analysis in ChatGPT.")
