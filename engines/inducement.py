
# ==========================================
# BIGMAN — INDUCEMENT ENGINE
# Strategy References: SMC-009, SMC-011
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

def validate_data(data):
    """Validate finite and structurally valid OHLC candles."""

    if not isinstance(data, pd.DataFrame):
        raise TypeError(
            "Data must be a pandas DataFrame."
        )

    missing = [
        column for column in REQUIRED_COLUMNS
        if column not in data.columns
    ]

    if missing:
        raise ValueError(
            f"Missing columns: {', '.join(missing)}"
        )

    if data.empty:
        raise ValueError(
            "Candle data is empty."
        )

    candles = data.copy()

    for column in REQUIRED_COLUMNS:
        candles[column] = pd.to_numeric(
            candles[column],
            errors="coerce",
        )

    values = candles[REQUIRED_COLUMNS]

    if values.isna().any().any():
        raise ValueError(
            "Invalid OHLC values."
        )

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
            "Invalid candle structure."
        )

    return candles.reset_index(drop=True)


# ==========================================
# BOS INDEX VALIDATION
# ==========================================

def _validate_bos_index(value, candle_count):
    """Reject booleans, fractions and invalid indices."""

    if isinstance(value, bool):
        raise ValueError(
            "Invalid BOS index."
        )

    if not isinstance(value, (int, float)):
        raise ValueError(
            "BOS index must be an integer."
        )

    if not math.isfinite(float(value)):
        raise ValueError(
            "BOS index must be finite."
        )

    if not float(value).is_integer():
        raise ValueError(
            "BOS index must be an integer."
        )

    index = int(value)

    if index < 0 or index >= candle_count:
        raise ValueError(
            "BOS index is outside candle data."
        )

    return index


# ==========================================
# INDUCEMENT LEVEL VALIDATION
# ==========================================

def _validate_inducement_level(value):
    if isinstance(value, bool):
        raise ValueError(
            "Inducement level must be numeric."
        )

    try:
        level = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(
            "Inducement level must be numeric."
        )

    if not math.isfinite(level):
        raise ValueError(
            "Inducement level must be finite."
        )

    return level


# ==========================================
# INDUCEMENT DETECTION
# ==========================================

def detect_inducement(
    data,
    bos_index,
    inducement_level,
    direction,
):
    """
    Detect the first qualifying IDM break after confirmed BOS.

    BULLISH:
        Price breaks below the pullback level.

    BEARISH:
        Price breaks above the pullback level.

    A wick or body crossing qualifies.
    Candle-body close beyond the level is not required.

    BOS confirmation and correct IDM-level selection
    must be performed by the structure-analysis layer.

    This engine does not generate trade signals.
    """

    candles = validate_data(data)

    bos_index = _validate_bos_index(
        bos_index,
        len(candles),
    )

    level = _validate_inducement_level(
        inducement_level
    )

    if not isinstance(direction, str):
        raise ValueError(
            "Direction must be BULLISH or BEARISH."
        )

    side = direction.strip().upper()

    if side not in ("BULLISH", "BEARISH"):
        raise ValueError(
            "Direction must be BULLISH or BEARISH."
        )

    # Search only candles after the BOS candle.
    for index in range(
        bos_index + 1,
        len(candles),
    ):

        candle = candles.iloc[index]

        if side == "BULLISH":
            crossed = (
                float(candle["low"]) < level
            )
            break_type = "BELOW"

        else:
            crossed = (
                float(candle["high"]) > level
            )
            break_type = "ABOVE"

        if crossed:
            return {
                "detected": True,
                "direction": side,
                "bos_index": bos_index,
                "inducement_index": index,
                "inducement_level": level,
                "break_type": break_type,
                "break_price": (
                    float(candle["low"])
                    if side == "BULLISH"
                    else float(candle["high"])
                ),
                "confirmation": (
                    "First qualifying pullback-level "
                    "break after BOS detected."
                ),
            }

    return {
        "detected": False,
        "direction": side,
        "bos_index": bos_index,
        "inducement_index": None,
        "inducement_level": level,
        "break_type": None,
        "break_price": None,
        "confirmation": (
            "No qualifying inducement break found after BOS."
        ),
    }
