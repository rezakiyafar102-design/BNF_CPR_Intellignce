
import json
from pathlib import Path
from datetime import datetime, timezone

HISTORY_FILE = Path("build08_history.json")

TIMEFRAMES = {
    "5m": 1200,
    "15m": 400,
    "30m": 400,
    "4h": 150,
    "1d": 150,
}


def load_history():
    if not HISTORY_FILE.exists():
        raise FileNotFoundError(
            "build08_history.json not found"
        )

    with HISTORY_FILE.open("r") as file:
        data = json.load(file)

    return data


def normalize_candles(candles):
    result = []

    for candle in candles:
        result.append({
            "time": int(candle["time"]),
            "open": float(candle["open"]),
            "high": float(candle["high"]),
            "low": float(candle["low"]),
            "close": float(candle["close"]),
            "volume": float(candle["baseVol"])
        })

    result.sort(key=lambda x: x["time"])

    return result


def validate_history(data):
    report = {}

    for timeframe, required in TIMEFRAMES.items():
        candles = normalize_candles(data[timeframe])

        if len(candles) < required:
            raise ValueError(
                f"Insufficient candles: {timeframe}"
            )

        if len({c["time"] for c in candles}) != len(candles):
            raise ValueError(
                f"Duplicate timestamps: {timeframe}"
            )

        report[timeframe] = {
            "count": len(candles),
            "latest_close": candles[-1]["close"],
            "latest_time": datetime.fromtimestamp(
                candles[-1]["time"] / 1000,
                tz=timezone.utc
            ).isoformat()
        }

    return report


def main():
    print("BNF CPR INTELLIGENCE")
    print("BUILD 08 SIGNAL ENGINE")
    print("-------------------------")

    data = load_history()
    report = validate_history(data)

    for timeframe, info in report.items():
        print(f"\nTimeframe: {timeframe}")
        print(f"Candles: {info['count']}")
        print(f"Latest close: {info['latest_close']}")
        print(f"Latest time: {info['latest_time']}")

    print("\nDATA VALIDATION SUCCESS")
    print("Signal calculations are not enabled yet.")


if __name__ == "__main__":
    main()
