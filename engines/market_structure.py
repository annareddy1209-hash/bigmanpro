
# ==========================================
# BIGMAN — MARKET STRUCTURE ENGINE
# Strategy Reference: SMC-002
# Version: 0.3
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
        return value is not None and math.isfinite(float(value))
    except (TypeError, ValueError, OverflowError):
        return False


def _validate_direction(direction):
    direction = str(direction).lower().strip()

    if direction not in VALID_DIRECTIONS:
        raise ValueError(
            "Direction must be bullish or bearish."
        )

    return direction


def _validate_ohlc(data):
    required = ["open", "high", "low", "close"]

    if data is None or data.empty:
        raise ValueError("Market data is empty.")

    missing = [
        column for column in required
        if column not in data.columns
    ]

    if missing:
        raise ValueError(
            f"Missing OHLC columns: {missing}"
        )

    for column in required:
        if not all(
            _valid_price(value)
            for value in data[column]
        ):
            raise ValueError(
                f"Invalid numeric values in {column}."
            )

    if len(data) < 3:
        raise ValueError(
            "At least three candles are required."
        )


# ==========================================
# PULLBACK VALIDATION
# ==========================================

def is_valid_pullback(
    retracement_percent,
    minimum_percent=MINIMUM_PULLBACK_PERCENT,
):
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
    """BOS requires a candle close beyond the swing."""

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
    direction represents the PREVIOUS direction.

    Previous bullish:
        Close below protected low = bearish CHoCH.

    Previous bearish:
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
# HISTORICAL PROTECTED SWING VALIDATION
# ==========================================

def _find_latest_protected_structure(data, swings):
    """
    Identify a candidate protected swing from a historical
    close-confirmed BOS.

    Bullish BOS:
        A confirmed swing low precedes a confirmed swing high.
        A later candle closes above that swing high.
        The preceding swing low becomes the protected low.

    Bearish BOS:
        A confirmed swing high precedes a confirmed swing low.
        A later candle closes below that swing low.
        The preceding swing high becomes the protected high.

    The latest candle is excluded from historical direction
    detection so it can be evaluated separately for CHoCH/BOS.
    """

    events = []

    historical_end = len(data) - 1

    for position, swing in enumerate(swings):

        swing_type = swing["type"]
        confirmation_index = swing.get(
            "confirmation_index",
            swing.get("index", 0),
        )

        try:
            confirmation_index = int(confirmation_index)
        except (TypeError, ValueError):
            continue

        # Bullish BOS candidate
        if swing_type == "swing_high":

            previous_lows = [
                item for item in swings[:position]
                if item["type"] == "swing_low"
            ]

            if not previous_lows:
                continue

            protected = previous_lows[-1]

            for candle_index in range(
                confirmation_index + 1,
                historical_end,
            ):
                close = float(
                    data.iloc[candle_index]["close"]
                )

                if close > float(swing["price"]):
                    events.append({
                        "direction": "bullish",
                        "event": "BOS",
                        "break_index": candle_index,
                        "protected_swing": protected,
                        "broken_swing": swing,
                    })
                    break

        # Bearish BOS candidate
        elif swing_type == "swing_low":

            previous_highs = [
                item for item in swings[:position]
                if item["type"] == "swing_high"
            ]

            if not previous_highs:
                continue

            protected = previous_highs[-1]

            for candle_index in range(
                confirmation_index + 1,
                historical_end,
            ):
                close = float(
                    data.iloc[candle_index]["close"]
                )

                if close < float(swing["price"]):
                    events.append({
                        "direction": "bearish",
                        "event": "BOS",
                        "break_index": candle_index,
                        "protected_swing": protected,
                        "broken_swing": swing,
                    })
                    break

    if not events:
        return {
            "available": False,
            "direction": None,
            "event": "NONE",
            "protected_high": None,
            "protected_low": None,
            "break_index": None,
            "reason": (
                "No historical close-confirmed BOS "
                "with a preceding confirmed swing was found."
            ),
        }

    latest_event = max(
        events,
        key=lambda item: item["break_index"],
    )

    direction = latest_event["direction"]
    protected = latest_event["protected_swing"]

    result = {
        "available": True,
        "direction": direction,
        "event": "BOS",
        "protected_high": None,
        "protected_low": None,
        "break_index": latest_event["break_index"],
        "broken_swing": latest_event["broken_swing"],
        "reason": (
            "Protected level identified from a historical "
            "close-confirmed BOS and preceding confirmed swing."
        ),
    }

    if direction == "bullish":
        result["protected_low"] = protected
    else:
        result["protected_high"] = protected

    return result


# ==========================================
# AUTOMATIC PULLBACK ANALYSIS
# ==========================================

def _analyze_latest_pullback(swings, direction):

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
                "retracement_percent": round(
                    percentage, 2
                ),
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
                "retracement_percent": round(
                    percentage, 2
                ),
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
    Analyse market structure using confirmed swings.

    Previous direction:
        Optional manual override.

    Automatic direction:
        Derived from the latest historical close-confirmed BOS.

    CHoCH:
        Requires a close beyond the validated candidate
        protected swing.

    BOS:
        Requires a close beyond the latest confirmed swing.

    No trade signals or live orders are generated.
    """

    from engines.market_bias import analyze_market_bias

    _validate_ohlc(data)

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

    historical_structure = (
        _find_latest_protected_structure(
            data,
            swings,
        )
    )

    # Use supplied previous direction when available.
    if previous_direction is not None:
        active_direction = previous_direction
        direction_source = "MANUAL_INPUT"
    else:
        active_direction = historical_structure["direction"]
        direction_source = (
            "HISTORICAL_CONFIRMED_BOS"
            if active_direction
            else "NOT_ESTABLISHED"
        )

    protected_high = None
    protected_low = None

    # Only use a historical protected level if its direction
    # matches the active previous direction.
    if (
        historical_structure["available"]
        and active_direction == historical_structure["direction"]
    ):
        protected_high = historical_structure["protected_high"]
        protected_low = historical_structure["protected_low"]

    # ======================================
    # CURRENT CANDLE EVENT
    # ======================================

    event = "NONE"
    event_reason = "No confirmed structure break detected."

    if active_direction == "bullish":

        if (
            protected_low is not None
            and confirm_choch(
                "bullish",
                latest_close,
                protected_low["price"],
            )
        ):
            event = "CHoCH"
            event_reason = (
                "Bearish CHoCH: latest candle closed below "
                "the historically validated protected low."
            )

        elif (
            latest_high is not None
            and confirm_bos(
                "bullish",
                latest_close,
                latest_high["price"],
            )
        ):
            event = "BOS"
            event_reason = (
                "Bullish BOS: latest candle closed above "
                "the latest confirmed swing high."
            )

    elif active_direction == "bearish":

        if (
            protected_high is not None
            and confirm_choch(
                "bearish",
                latest_close,
                protected_high["price"],
            )
        ):
            event = "CHoCH"
            event_reason = (
                "Bullish CHoCH: latest candle closed above "
                "the historically validated protected high."
            )

        elif (
            latest_low is not None
            and confirm_bos(
                "bearish",
                latest_close,
                latest_low["price"],
            )
        ):
            event = "BOS"
            event_reason = (
                "Bearish BOS: latest candle closed below "
                "the latest confirmed swing low."
            )

    else:
        event_reason = (
            "Previous structural direction is not established. "
            "A protected-swing CHoCH cannot yet be confirmed."
        )

        # A directional bias alone is not sufficient to
        # establish a protected swing or previous direction.

    # ======================================
    # PULLBACK ANALYSIS
    # ======================================

    pullback = {
        "available": False,
        "valid": False,
        "retracement_percent": None,
        "reason": "Directional structure is not confirmed.",
        "minimum_required_percent": (
            MINIMUM_PULLBACK_PERCENT
        ),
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

        # Compatibility keys used by the existing app.
        "candidate_protected_high": protected_high,
        "candidate_protected_low": protected_low,

        # Explicit validation details.
        "protected_high": protected_high,
        "protected_low": protected_low,
        "protected_structure_validated": (
            protected_high is not None
            or protected_low is not None
        ),
        "historical_structure": historical_structure,
        "previous_direction": active_direction,
        "direction_source": direction_source,
        "structure_event": event,
        "structure_event_reason": event_reason,
        "pullback": pullback,

        # Safety controls.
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
        "version": "0.3",
        "status": "VALIDATION FOUNDATION",
        "minimum_pullback_percent": (
            MINIMUM_PULLBACK_PERCENT
        ),
        "wick_only_breaks": False,
        "automatic_swing_detection": True,
        "automatic_structure_analysis": True,
        "historical_bos_direction_tracking": True,
        "protected_swing_detection": (
            "HISTORICAL BOS-BASED CANDIDATE VALIDATION"
        ),
        "automatic_choch_tracking": True,
        "generates_trade_signals": False,
        "live_orders_enabled": False,
    }
