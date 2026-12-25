
import json
from pathlib import Path

import pandas as pd

from build08_indicators import calculate_indicators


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
        return json.load(file)


def normalize_candles(candles):
    result = []

    for candle in candles:
        result.append({
            "time": int(candle["time"]),
            "open": float(candle["open"]),
            "high": float(candle["high"]),
            "low": float(candle["low"]),
            "close": float(candle["close"]),
            "volume": float(candle["baseVol"]),
        })

    result.sort(key=lambda x: x["time"])

    return pd.DataFrame(result)


def validate_history(data):
    for timeframe, required in TIMEFRAMES.items():

        if timeframe not in data:
            raise ValueError(
                f"Missing timeframe: {timeframe}"
            )

        df = normalize_candles(data[timeframe])

        if len(df) < required:
            raise ValueError(
                f"Insufficient candles: {timeframe}"
            )

        if df["time"].duplicated().any():
            raise ValueError(
                f"Duplicate timestamps: {timeframe}"
            )

        print(
            f"{timeframe}: {len(df)} candles validated"
        )


def test_indicator_engine(data):
    candles = normalize_candles(data["5m"])

    result = calculate_indicators(candles)

    latest = result.iloc[-1]

    print("\nBUILD08 INDICATOR TEST")
    print("-------------------------")

    print(f"Close: {latest['close']}")
    print(f"ATR: {latest['atr']}")
    print(f"VWMA Fast: {latest['vwma_fast']}")
    print(f"VWMA Slow: {latest['vwma_slow']}")
    print(f"EMA 21: {latest['ema21']}")
    print(f"EMA 50: {latest['ema50']}")
    print(f"ADX: {latest['adx']}")

    required_values = [
        "atr",
        "vwma_fast",
        "vwma_slow",
        "ema21",
        "ema50",
        "adx",
    ]

    for column in required_values:
        if pd.isna(latest[column]):
            raise ValueError(
                f"Invalid indicator: {column}"
            )

    print("\nINDICATOR CALCULATION SUCCESS")


def main():
    print("BNF CPR INTELLIGENCE")
    print("BUILD 08")
    print("-------------------------")

    data = load_history()

    validate_history(data)

    test_indicator_engine(data)

    print("\nDATA AND INDICATOR TEST SUCCESS")
    print("Trading signals are not enabled yet.")


if __name__ == "__main__":
    main()
