
# ==========================================
# BIGMAN — MARKET STRUCTURE ENGINE
# Strategy Reference: SMC-002
# Version: 0.2
# ==========================================

import math

from engines.swing_detection import detect_swing_points


VALID_DIRECTIONS = ("bullish", "bearish")

MINIMUM_PULLBACK_PERCENT = 40.0


# ==========================================
# INPUT VALIDATION
# ==========================================

def _valid_price(value):
    """Check whether a value is a finite numeric price."""

    try:
        return (
            value is not None
            and math.isfinite(float(value))
        )
    except (TypeError, ValueError, OverflowError):
        return False


def _validate_direction(direction):
    direction = str(direction).lower().strip()

    if direction not in VALID_DIRECTIONS:
        raise ValueError(
            "Direction must be bullish or bearish."
        )

    return direction


# ==========================================
# PULLBACK VALIDATION
# ==========================================

def is_valid_pullback(
    retracement_percent,
    minimum_percent=MINIMUM_PULLBACK_PERCENT,
):
    """Validate the minimum SMC-002 pullback."""

    if not _valid_price(retracement_percent):
        return False

    if not _valid_price(minimum_percent):
        return False

    retracement_percent = float(retracement_percent)
    minimum_percent = float(minimum_percent)

    if not 0 <= retracement_percent <= 100:
        return False

    if not 0 <= minimum_percent <= 100:
        return False

    return retracement_percent >= minimum_percent


def calculate_retracement_percent(
    impulse_start,
    impulse_end,
    pullback_price,
    direction,
):
    """
    Calculate pullback as a percentage of the impulse.

    Bullish:
        Impulse moves upward.
        Pullback moves downward.

    Bearish:
        Impulse moves downward.
        Pullback moves upward.
    """

    direction = _validate_direction(direction)

    prices = [
        impulse_start,
        impulse_end,
        pullback_price,
    ]

    if not all(_valid_price(price) for price in prices):
        raise ValueError(
            "All price values must be finite numbers."
        )

    impulse_start = float(impulse_start)
    impulse_end = float(impulse_end)
    pullback_price = float(pullback_price)

    if direction == "bullish":
        impulse_size = impulse_end - impulse_start
        pullback_size = impulse_end - pullback_price

    else:
        impulse_size = impulse_start - impulse_end
        pullback_size = pullback_price - impulse_end

    if impulse_size <= 0:
        raise ValueError(
            "Invalid impulse direction or size."
        )

    if pullback_size < 0 or pullback_size > impulse_size:
        raise ValueError(
            "Pullback is outside the impulse range."
        )

    return (pullback_size / impulse_size) * 100.0


# ==========================================
# CONFIRMED STRUCTURE LEVELS
# ==========================================

def get_confirmed_structure_levels(
    data,
    left_bars=2,
    right_bars=2,
):
    """
    Extract the latest confirmed swing high and low.

    These are candidate structure levels.
    They are not automatically protected swings.
    """

    swings = detect_swing_points(
        data,
        left_bars=left_bars,
        right_bars=right_bars,
    )

    latest_high = next(
        (
            swing for swing in reversed(swings)
            if swing["type"] == "swing_high"
        ),
        None,
    )

    latest_low = next(
        (
            swing for swing in reversed(swings)
            if swing["type"] == "swing_low"
        ),
        None,
    )

    return {
        "swing_high": latest_high,
        "swing_low": latest_low,
        "swing_count": len(swings),
        "levels_available": (
            latest_high is not None
            and latest_low is not None
        ),
    }


# ==========================================
# BOS CONFIRMATION
# ==========================================

def confirm_bos(
    direction,
    candle_close,
    swing_level,
):
    """
    Confirm BOS using candle close.
    Wick-only breaks are rejected.
    """

    direction = _validate_direction(direction)

    if not _valid_price(candle_close):
        return False

    if not _valid_price(swing_level):
        return False

    candle_close = float(candle_close)
    swing_level = float(swing_level)

    if direction == "bullish":
        return candle_close > swing_level

    return candle_close < swing_level


# ==========================================
# CHoCH CONFIRMATION
# ==========================================

def confirm_choch(
    direction,
    candle_close,
    protected_swing,
):
    """
    Check a potential change of character.

    direction means the PREVIOUS market direction.

    Previous bullish structure:
        Close below protected low = bearish CHoCH.

    Previous bearish structure:
        Close above protected high = bullish CHoCH.
    """

    direction = _validate_direction(direction)

    if not _valid_price(candle_close):
        return False

    if not _valid_price(protected_swing):
        return False

    candle_close = float(candle_close)
    protected_swing = float(protected_swing)

    if direction == "bullish":
        return candle_close < protected_swing

    return candle_close > protected_swing


# ==========================================
# STRUCTURE EVENT EVALUATION
# ==========================================

def evaluate_structure_event(
    direction,
    candle_close,
    swing_high,
    swing_low,
    protected_swing=None,
):
    """
    Evaluate supplied structure levels.

    CHoCH is checked before BOS.
    """

    direction = _validate_direction(direction)

    if confirm_choch(
        direction,
        candle_close,
        protected_swing,
    ):
        return "CHoCH"

    if direction == "bullish":
        if confirm_bos(
            "bullish",
            candle_close,
            swing_high,
        ):
            return "BOS"

    else:
        if confirm_bos(
            "bearish",
            candle_close,
            swing_low,
        ):
            return "BOS"

    return "NONE"


# ==========================================
# AUTOMATIC PULLBACK ANALYSIS
# ==========================================

def _analyze_latest_pullback(swings, direction):
    """
    Find a candidate impulse and subsequent pullback.

    This is a swing-based estimate, not a complete
    validation of every SMC-002 swing condition.
    """

    if direction == "bullish":

        for high_position in range(
            len(swings) - 1,
            -1,
            -1,
        ):
            high = swings[high_position]

            if high["type"] != "swing_high":
                continue

            previous_lows = [
                item for item in swings[:high_position]
                if item["type"] == "swing_low"
            ]

            following_lows = [
                item for item in swings[high_position + 1:]
                if item["type"] == "swing_low"
            ]

            if not previous_lows or not following_lows:
                continue

            impulse_start = previous_lows[-1]["price"]
            impulse_end = high["price"]
            pullback_price = following_lows[-1]["price"]

            try:
                percentage = calculate_retracement_percent(
                    impulse_start,
                    impulse_end,
                    pullback_price,
                    "bullish",
                )
            except ValueError:
                continue

            return {
                "available": True,
                "direction": "BULLISH",
                "impulse_start": impulse_start,
                "impulse_end": impulse_end,
                "pullback_price": pullback_price,
                "retracement_percent": round(percentage, 2),
                "valid": is_valid_pullback(percentage),
                "minimum_required_percent": (
                    MINIMUM_PULLBACK_PERCENT
                ),
            }

    else:

        for low_position in range(
            len(swings) - 1,
            -1,
            -1,
        ):
            low = swings[low_position]

            if low["type"] != "swing_low":
                continue

            previous_highs = [
                item for item in swings[:low_position]
                if item["type"] == "swing_high"
            ]

            following_highs = [
                item for item in swings[low_position + 1:]
                if item["type"] == "swing_high"
            ]

            if not previous_highs or not following_highs:
                continue

            impulse_start = previous_highs[-1]["price"]
            impulse_end = low["price"]
            pullback_price = following_highs[-1]["price"]

            try:
                percentage = calculate_retracement_percent(
                    impulse_start,
                    impulse_end,
                    pullback_price,
                    "bearish",
                )
            except ValueError:
                continue

            return {
                "available": True,
                "direction": "BEARISH",
                "impulse_start": impulse_start,
                "impulse_end": impulse_end,
                "pullback_price": pullback_price,
                "retracement_percent": round(percentage, 2),
                "valid": is_valid_pullback(percentage),
                "minimum_required_percent": (
                    MINIMUM_PULLBACK_PERCENT
                ),
            }

    return {
        "available": False,
        "direction": direction.upper(),
        "retracement_percent": None,
        "valid": False,
        "reason": (
            "A confirmed impulse and subsequent pullback "
            "could not be identified."
        ),
        "minimum_required_percent": (
            MINIMUM_PULLBACK_PERCENT
        ),
    }


# ==========================================
# AUTOMATIC MARKET STRUCTURE ANALYSIS
# ==========================================

def analyze_market_structure(
    data,
    previous_direction=None,
    left_bars=2,
    right_bars=2,
):
    """
    Analyse confirmed swings and candidate structure events.

    Important:
    - Previous direction must be supplied to evaluate CHoCH.
    - Candidate protected swings are not independently
      proven protected levels.
    - BOS/CHoCH require candle-close confirmation.
    - This function does not generate trade entries.
    """

    from engines.market_bias import analyze_market_bias

    if previous_direction is not None:
        previous_direction = _validate_direction(
            previous_direction
        )

    swings = detect_swing_points(
        data,
        left_bars=left_bars,
        right_bars=right_bars,
    )

    bias_result = analyze_market_bias(
        data,
        left_bars=left_bars,
        right_bars=right_bars,
    )

    current_bias = bias_result["bias"]

    latest_close = float(data.iloc[-1]["close"])

    latest_high = next(
        (
            item for item in reversed(swings)
            if item["type"] == "swing_high"
        ),
        None,
    )

    latest_low = next(
        (
            item for item in reversed(swings)
            if item["type"] == "swing_low"
        ),
        None,
    )

    # Candidate protected levels
    protected_high = None
    protected_low = None

    if current_bias == "BULLISH":
        protected_low = latest_low

    elif current_bias == "BEARISH":
        protected_high = latest_high

    # Determine structure event
    event = "NONE"
    event_reason = (
        "No confirmed structure break detected."
    )

    if previous_direction == "bullish":

        if protected_low is not None and confirm_choch(
            "bullish",
            latest_close,
            protected_low["price"],
        ):
            event = "CHoCH"
            event_reason = (
                "Close broke below the candidate protected low."
            )

        elif current_bias == "BULLISH" and confirm_bos(
            "bullish",
            latest_close,
            latest_high["price"] if latest_high else None,
        ):
            event = "BOS"
            event_reason = (
                "Close broke above the latest confirmed swing high."
            )

    elif previous_direction == "bearish":

        if protected_high is not None and confirm_choch(
            "bearish",
            latest_close,
            protected_high["price"],
        ):
            event = "CHoCH"
            event_reason = (
                "Close broke above the candidate protected high."
            )

        elif current_bias == "BEARISH" and confirm_bos(
            "bearish",
            latest_close,
            latest_low["price"] if latest_low else None,
        ):
            event = "BOS"
            event_reason = (
                "Close broke below the latest confirmed swing low."
            )

    elif current_bias == "BULLISH" and confirm_bos(
        "bullish",
        latest_close,
        latest_high["price"] if latest_high else None,
    ):
        event = "BOS"
        event_reason = (
            "Close broke above the latest confirmed swing high."
        )

    elif current_bias == "BEARISH" and confirm_bos(
        "bearish",
        latest_close,
        latest_low["price"] if latest_low else None,
    ):
        event = "BOS"
        event_reason = (
            "Close broke below the latest confirmed swing low."
        )

    # Pullback analysis
    pullback = {
        "available": False,
        "valid": False,
        "retracement_percent": None,
        "reason": "Directional structure is not confirmed.",
    }

    if current_bias in ("BULLISH", "BEARISH"):
        pullback = _analyze_latest_pullback(
            swings,
            current_bias.lower(),
        )

    return {
        "valid": True,
        "market_bias": current_bias,
        "market_bias_reason": bias_result["reason"],
        "latest_close": latest_close,
        "confirmed_swings": swings,
        "swing_count": len(swings),
        "latest_swing_high": latest_high,
        "latest_swing_low": latest_low,
        "candidate_protected_high": protected_high,
        "candidate_protected_low": protected_low,
        "previous_direction": previous_direction,
        "structure_event": event,
        "structure_event_reason": event_reason,
        "pullback": pullback,
        "trade_signal": "NOT_GENERATED",
        "live_orders_enabled": False,
    }


# ==========================================
# ENGINE STATUS
# ==========================================

def get_engine_status():
    return {
        "engine": "Market Structure Engine",
        "strategy": "SMC-002",
        "status": "FOUNDATION READY",
        "minimum_pullback_percent": (
            MINIMUM_PULLBACK_PERCENT
        ),
        "wick_only_breaks": False,
        "automatic_swing_detection": True,
        "automatic_structure_analysis": True,
        "protected_swing_detection": (
            "CANDIDATE ONLY — requires validation"
        ),
        "generates_trade_signals": False,
    }
