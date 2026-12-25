
import numpy as np
import pandas as pd


# ==================================================
# BNF INTELLIGENCE
# QUALITY SIGNAL ENGINE - BUILD 08
# INDICATOR CALCULATION MODULE
# ==================================================

ATR_LENGTH = 14
VWMA_FAST_LENGTH = 10
VWMA_SLOW_LENGTH = 20

EMA_FAST_LENGTH = 21
EMA_SLOW_LENGTH = 50

ADX_LENGTH = 14
PIVOT_LENGTH = 3

IMPULSE_LOOKBACK = 20


# ==================================================
# 01. DATA VALIDATION
# ==================================================

REQUIRED_COLUMNS = [
    "time",
    "open",
    "high",
    "low",
    "close",
    "volume",
]


def validate_dataframe(df):
    missing = [
        col for col in REQUIRED_COLUMNS
        if col not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing columns: {missing}"
        )

    result = df.copy()

    for col in [
        "open",
        "high",
        "low",
        "close",
        "volume",
    ]:
        result[col] = pd.to_numeric(
            result[col],
            errors="coerce"
        )

    result = result.dropna(
        subset=[
            "open",
            "high",
            "low",
            "close",
            "volume",
        ]
    )

    result = result.sort_values(
        "time"
    ).reset_index(drop=True)

    if result.empty:
        raise ValueError(
            "No valid candle data"
        )

    return result


# ==================================================
# 02. MOVING AVERAGES
# ==================================================

def sma(series, length):
    return series.rolling(
        window=length,
        min_periods=length
    ).mean()


def ema(series, length):
    return series.ewm(
        span=length,
        adjust=False,
        min_periods=1
    ).mean()


def vwma(close, volume, length):
    numerator = (
        close * volume
    ).rolling(
        length,
        min_periods=length
    ).sum()

    denominator = volume.rolling(
        length,
        min_periods=length
    ).sum()

    return numerator / denominator.replace(
        0,
        np.nan
    )


# ==================================================
# 03. WILDER RMA
# ==================================================

def rma(series, length):
    values = series.astype(float)

    output = pd.Series(
        np.nan,
        index=values.index,
        dtype=float
    )

    valid = values.dropna()

    if len(valid) < length:
        return output

    first_position = values.index.get_loc(
        valid.index[length - 1]
    )

    seed = valid.iloc[:length].mean()

    output.iloc[first_position] = seed

    previous = seed

    for i in range(
        first_position + 1,
        len(values)
    ):
        current = values.iloc[i]

        if np.isnan(current):
            output.iloc[i] = previous
            continue

        previous = (
            previous * (length - 1) + current
        ) / length

        output.iloc[i] = previous

    return output


# ==================================================
# 04. TRUE RANGE AND ATR
# ==================================================

def true_range(df):
    previous_close = df["close"].shift(1)

    ranges = pd.concat(
        [
            df["high"] - df["low"],
            (df["high"] - previous_close).abs(),
            (df["low"] - previous_close).abs(),
        ],
        axis=1
    )

    return ranges.max(axis=1)


def atr(df, length=ATR_LENGTH):
    tr = true_range(df)

    return rma(
        tr,
        length
    )


# ==================================================
# 05. DIRECTIONAL MOVEMENT AND ADX
# ==================================================

def dmi(df, length=ADX_LENGTH):
    up_move = df["high"].diff()

    down_move = (
        df["low"].shift(1) - df["low"]
    )

    plus_dm = pd.Series(
        np.where(
            (up_move > down_move)
            & (up_move > 0),
            up_move,
            0.0
        ),
        index=df.index
    )

    minus_dm = pd.Series(
        np.where(
            (down_move > up_move)
            & (down_move > 0),
            down_move,
            0.0
        ),
        index=df.index
    )

    tr = true_range(df)

    smoothed_tr = rma(
        tr,
        length
    )

    smoothed_plus = rma(
        plus_dm,
        length
    )

    smoothed_minus = rma(
        minus_dm,
        length
    )

    plus_di = (
        100 * smoothed_plus / smoothed_tr
    )

    minus_di = (
        100 * smoothed_minus / smoothed_tr
    )

    denominator = (
        plus_di + minus_di
    ).replace(0, np.nan)

    dx = (
        100
        * (plus_di - minus_di).abs()
        / denominator
    )

    adx = rma(
        dx,
        length
    )

    return plus_di, minus_di, adx


# ==================================================
# 06. CONFIRMED PIVOTS
# ==================================================

def pivot_high(high, left=3, right=3):
    result = pd.Series(
        np.nan,
        index=high.index,
        dtype=float
    )

    for i in range(
        left,
        len(high) - right
    ):
        window = high.iloc[
            i - left:i + right + 1
        ]

        center = high.iloc[i]

        if (
            center == window.max()
            and (window == center).sum() == 1
        ):
            result.iloc[i + right] = center

    return result


def pivot_low(low, left=3, right=3):
    result = pd.Series(
        np.nan,
        index=low.index,
        dtype=float
    )

    for i in range(
        left,
        len(low) - right
    ):
        window = low.iloc[
            i - left:i + right + 1
        ]

        center = low.iloc[i]

        if (
            center == window.min()
            and (window == center).sum() == 1
        ):
            result.iloc[i + right] = center

    return result


# ==================================================
# 07. MAIN INDICATOR CALCULATION
# ==================================================

def calculate_indicators(candles):

    df = validate_dataframe(candles)

    # Moving averages
    df["ema21"] = ema(
        df["close"],
        EMA_FAST_LENGTH
    )

    df["ema50"] = ema(
        df["close"],
        EMA_SLOW_LENGTH
    )

    # VWMA
    df["vwma_fast"] = vwma(
        df["close"],
        df["volume"],
        VWMA_FAST_LENGTH
    )

    df["vwma_slow"] = vwma(
        df["close"],
        df["volume"],
        VWMA_SLOW_LENGTH
    )

    # ATR
    df["atr"] = atr(
        df,
        ATR_LENGTH
    )

    # DMI / ADX
    (
        df["di_plus"],
        df["di_minus"],
        df["adx"]
    ) = dmi(
        df,
        ADX_LENGTH
    )

    # Candle measurements
    df["candle_range"] = (
        df["high"] - df["low"]
    )

    df["candle_body"] = (
        df["close"] - df["open"]
    ).abs()

    df["body_atr"] = (
        df["candle_body"] / df["atr"]
    )

    # VWMA direction
    df["vwma_bullish"] = (
        df["vwma_fast"] > df["vwma_slow"]
    )

    df["vwma_bearish"] = (
        df["vwma_fast"] < df["vwma_slow"]
    )

    # VWMA distance
    df["vwma_spread_atr"] = (
        (df["vwma_fast"] - df["vwma_slow"]).abs()
        / df["atr"]
    )

    # Volume average
    df["volume_sma20"] = sma(
        df["volume"],
        20
    )

    df["volume_ratio"] = (
        df["volume"] / df["volume_sma20"]
    )

    # Confirmed local pivots
    df["pivot_high"] = pivot_high(
        df["high"],
        PIVOT_LENGTH,
        PIVOT_LENGTH
    )

    df["pivot_low"] = pivot_low(
        df["low"],
        PIVOT_LENGTH,
        PIVOT_LENGTH
    )

    # Latest confirmed swing levels
    df["last_swing_high"] = (
        df["pivot_high"].ffill()
    )

    df["last_swing_low"] = (
        df["pivot_low"].ffill()
    )

    # Structure breaks
    previous_close = df["close"].shift(1)

    previous_swing_high = (
        df["last_swing_high"].shift(1)
    )

    previous_swing_low = (
        df["last_swing_low"].shift(1)
    )

    df["bullish_break"] = (
        (df["close"] > df["last_swing_high"])
        & (
            previous_close
            <= previous_swing_high
        )
        & df["last_swing_high"].notna()
    )

    df["bearish_break"] = (
        (df["close"] < df["last_swing_low"])
        & (
            previous_close
            >= previous_swing_low
        )
        & df["last_swing_low"].notna()
    )

    # Impulse range
    df["range_high"] = (
        df["high"].rolling(
            IMPULSE_LOOKBACK
        ).max()
    )

    df["range_low"] = (
        df["low"].rolling(
            IMPULSE_LOOKBACK
        ).min()
    )

    df["range_width_atr"] = (
        (df["range_high"] - df["range_low"])
        / df["atr"]
    )

    # Return calculated dataframe
    return df


# ==================================================
# 08. TEST
# ==================================================

if __name__ == "__main__":

    print(
        "BNF INTELLIGENCE - BUILD 08"
    )

    print(
        "Indicator module loaded successfully."
    )

    print(
        "Signal engine is not enabled yet."
    )
