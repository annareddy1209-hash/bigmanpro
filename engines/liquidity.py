
# ==========================================
# BIGMAN — LIQUIDITY ENGINE
# Strategy References: SMC-001, SMC-008, SMC-011
# Version: 0.2
# ==========================================

import math
import pandas as pd


REQUIRED_COLUMNS = [
    "open",
    "high",
    "low",
    "close",
]


# ==========================================
# CANDLE VALIDATION
# ==========================================

def validate_candles(data):
    """Validate finite and structurally valid OHLC candles."""

    if not isinstance(data, pd.DataFrame):
        raise TypeError("Data must be a pandas DataFrame.")

    missing = [
        column
        for column in REQUIRED_COLUMNS
        if column not in data.columns
    ]

    if missing:
        raise ValueError(
            f"Missing columns: {', '.join(missing)}"
        )

    if data.empty:
        raise ValueError("Candle data is empty.")

    candles = data.copy()

    for column in REQUIRED_COLUMNS:
        candles[column] = pd.to_numeric(
            candles[column],
            errors="coerce",
        )

    values = candles[REQUIRED_COLUMNS]

    if values.isna().any().any():
        raise ValueError("Invalid OHLC values detected.")

    if not values.map(
        lambda value: math.isfinite(float(value))
    ).all().all():
        raise ValueError(
            "OHLC values must be finite."
        )

    invalid = (
        (candles["high"] < candles["low"])
        | (candles["high"] < candles["open"])
        | (candles["high"] < candles["close"])
        | (candles["low"] > candles["open"])
        | (candles["low"] > candles["close"])
    )

    if invalid.any():
        raise ValueError(
            "Invalid candle structure detected."
        )

    return candles.reset_index(drop=True)


# ==========================================
# LIQUIDITY LEVEL VALIDATION
# ==========================================

def _validate_liquidity_level(value):
    if isinstance(value, bool):
        raise ValueError(
            "Liquidity level must be numeric."
        )

    try:
        level = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(
            "Liquidity level must be numeric."
        )

    if not math.isfinite(level):
        raise ValueError(
            "Liquidity level must be finite."
        )

    return level


# ==========================================
# LIQUIDITY SWEEP DETECTION
# ==========================================

def detect_liquidity_sweep(
    data,
    liquidity_level,
    liquidity_side,
):
    """
    Detect a liquidity sweep on the latest candle.

    sell_side:
        Price sweeps below the level and closes above it.

    buy_side:
        Price sweeps above the level and closes below it.

    This identifies a price event only.
    It does not generate a trading signal.
    """

    candles = validate_candles(data)

    level = _validate_liquidity_level(
        liquidity_level
    )

    if not isinstance(liquidity_side, str):
        raise ValueError(
            "liquidity_side must be buy_side or sell_side."
        )

    side = liquidity_side.strip().lower()

    if side not in ("buy_side", "sell_side"):
        raise ValueError(
            "liquidity_side must be buy_side or sell_side."
        )

    candle = candles.iloc[-1]

    open_price = float(candle["open"])
    high_price = float(candle["high"])
    low_price = float(candle["low"])
    close_price = float(candle["close"])

    swept = False
    direction = "NONE"

    if side == "sell_side":
        swept = (
            low_price < level
            and close_price > level
        )

        if swept:
            direction = "BULLISH"

    elif side == "buy_side":
        swept = (
            high_price > level
            and close_price < level
        )

        if swept:
            direction = "BEARISH"

    sweep_distance = 0.0

    if swept and side == "sell_side":
        sweep_distance = level - low_price

    elif swept and side == "buy_side":
        sweep_distance = high_price - level

    return {
        "detected": swept,
        "liquidity_side": side,
        "liquidity_level": level,
        "direction": direction,
        "sweep_distance": sweep_distance,
        "candle_open": open_price,
        "candle_high": high_price,
        "candle_low": low_price,
        "candle_close": close_price,
        "confirmation": (
            "Wick crossed level and candle closed back inside."
            if swept
            else "No confirmed sweep on latest candle."
        ),
    }


# ==========================================
# HISTORICAL LIQUIDITY SCAN
# ==========================================

def scan_liquidity_sweeps(
    data,
    liquidity_level,
    liquidity_side,
):
    """Scan all candles for liquidity sweep events."""

    candles = validate_candles(data)

    # Validate parameters before scanning.
    _validate_liquidity_level(liquidity_level)

    if not isinstance(liquidity_side, str):
        raise ValueError(
            "liquidity_side must be buy_side or sell_side."
        )

    if liquidity_side.strip().lower() not in (
        "buy_side",
        "sell_side",
    ):
        raise ValueError(
            "liquidity_side must be buy_side or sell_side."
        )

    events = []

    for index in range(len(candles)):
        result = detect_liquidity_sweep(
            candles.iloc[:index + 1],
            liquidity_level,
            liquidity_side,
        )

        if result["detected"]:
            event = result.copy()
            event["candle_index"] = index
            events.append(event)

    return events
