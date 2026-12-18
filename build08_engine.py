
import json
import time
import urllib.request
import urllib.parse

BASE_URL = "https://fapi.bitunix.com/api/v1/futures/market/kline"
SYMBOL = "BTCUSDT"

# Historical data required for Build 08
TIMEFRAMES = {
    "5m": 1200,
    "15m": 400,
    "30m": 400,
    "4h": 150,
    "1d": 150,
}


def fetch_page(interval, limit=200, end_time=None):
    params = {
        "symbol": SYMBOL,
        "interval": interval,
        "limit": limit,
    }

    if end_time is not None:
        params["endTime"] = end_time

    url = BASE_URL + "?" + urllib.parse.urlencode(params)

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "BNF-CPR-Intelligence"}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.loads(response.read().decode("utf-8"))

    if result.get("code") != 0:
        raise RuntimeError(f"Bitunix error: {result}")

    return result.get("data", [])


def fetch_history(interval, total_needed):
    candles = {}
    end_time = None

    while len(candles) < total_needed:
        remaining = total_needed - len(candles)
        page_limit = min(200, remaining)

        page = fetch_page(
            interval,
            limit=page_limit,
            end_time=end_time
        )

        if not page:
            break

        for candle in page:
            timestamp = int(candle["time"])
            candles[timestamp] = candle

        oldest = min(int(c["time"]) for c in page)

        # endTime is exclusive
        if end_time is not None and oldest >= end_time:
            break

        end_time = oldest
        time.sleep(0.15)

        if len(page) < page_limit:
            break

    result = sorted(candles.values(), key=lambda x: int(x["time"]))
    return result[-total_needed:]


def main():
    report = {}

    for interval, required in TIMEFRAMES.items():
        print(f"\nDownloading {interval} history...")

        candles = fetch_history(interval, required)

        if not candles:
            raise RuntimeError(f"No candles received for {interval}")

        report[interval] = candles

        print(f"Received: {len(candles)}")
        print(f"Required: {required}")
        print(f"First candle: {candles[0]['time']}")
        print(f"Last candle: {candles[-1]['time']}")
        print(f"Latest close: {candles[-1]['close']}")

        if len(candles) < required:
            print("WARNING: Historical data is incomplete.")

    with open("build08_history.json", "w") as file:
        json.dump(report, file)

    print("\nHistory download completed.")
    print("Saved: build08_history.json")


if __name__ == "__main__":
    main()
