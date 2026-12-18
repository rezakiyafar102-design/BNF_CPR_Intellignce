
import json
import urllib.request
import urllib.parse
from datetime import datetime, timezone

BASE_URL = "https://fapi.bitunix.com/api/v1/futures/market/kline"

def get_candles(interval, limit=200):
    params = {
        "symbol": "BTCUSDT",
        "interval": interval,
        "limit": limit
    }

    url = BASE_URL + "?" + urllib.parse.urlencode(params)

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "BNF-CPR-Intelligence"}
    )

    with urllib.request.urlopen(request, timeout=20) as response:
        result = json.loads(response.read().decode("utf-8"))

    if result.get("code") != 0:
        raise RuntimeError(f"Bitunix error: {result}")

    candles = result["data"]
    candles.sort(key=lambda x: int(x["time"]))

    return candles


if __name__ == "__main__":
    intervals = ["5m", "15m", "30m", "4h", "1d"]

    for interval in intervals:
        candles = get_candles(interval)

        first = datetime.fromtimestamp(
            int(candles[0]["time"]) / 1000,
            tz=timezone.utc
        )

        last = datetime.fromtimestamp(
            int(candles[-1]["time"]) / 1000,
            tz=timezone.utc
        )

        print(f"\n{interval}: {len(candles)} candles")
        print("Oldest:", first.isoformat())
        print("Newest:", last.isoformat())
        print("Latest close:", candles[-1]["close"])
