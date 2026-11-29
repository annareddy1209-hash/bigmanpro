
# ==========================================
# BIGMAN — MARKET STRUCTURE ENGINE
# Strategy Reference: SMC-002
# Version: 0.4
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

    for _, candle in data.iterrows():
        high = float(candle["high"])
        low = float(candle["low"])
        open_price = float(candle["open"])
        close = float(candle["close"])

        if high < low:
            raise ValueError(
                "Invalid candle: high is below low."
            )

        if high < max(open_price, close):
            raise ValueError(
                "Invalid candle: high is below open or close."
            )

        if low > min(open_price, close):
            raise ValueError(
                "Invalid candle: low is above open or close."
            )


# ==========================================
# SWING HELPERS
# ==========================================

def _swing_index(swing):
    try:
        return int(swing.get("index"))
    except (TypeError, ValueError):
        return -1


def _swing_confirmation_index(swing):
    try:
        return int(
            swing.get(
                "confirmation_index",
                swing.get("index", -1),
            )
        )
    except (TypeError, ValueError):
        return -1


def _swing_price(swing):
    if not isinstance(swing, dict):
        return None

    price = swing.get("price")

    if not _valid_price(price):
        return None

    return float(price)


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
    """
    BOS requires a candle close beyond a confirmed swing.

    Bullish: close above swing high.
    Bearish: close below swing low.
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
    Direction represents the previous direction.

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
# PROTECTED SWING INTEGRITY
# ==========================================

def _protected_swing_intact(
    data,
    protected_swing,
    break_index,
    direction,
):
    """
    Check whether the candidate protected swing remained
    intact before the BOS candle.

    Bullish BOS:
        No candle may close below the candidate protected low.

    Bearish BOS:
        No candle may close above the candidate protected high.

    Wick-only violations do not invalidate this close-based
    structure rule.
    """

    direction = _validate_direction(direction)

    protected_price = _swing_price(protected_swing)
    confirmation_index = _swing_confirmation_index(
        protected_swing
    )

    if protected_price is None:
        return False

    if confirmation_index < 0:
        return False

    if break_index <= confirmation_index:
        return False

    for candle_index in range(
        confirmation_index + 1,
        break_index,
    ):
        close = float(
            data.iloc[candle_index]["close"]
        )

        if direction == "bullish":
            if close < protected_price:
                return False
        else:
            if close > protected_price:
                return False

    return True


# ==========================================
# HISTORICAL BOS AND PROTECTED SWING
# ==========================================

def _find_latest_protected_structure(data, swings):
    """
    Find the latest historical close-confirmed BOS.

    Bullish BOS:
        1. A confirmed swing high exists.
        2. A later candle closes above that swing high.
        3. The preceding confirmed swing low is identified.
        4. The candidate low must have been confirmed before
           the break and remain intact before the BOS candle.

    Bearish BOS:
        1. A confirmed swing low exists.
        2. A later candle closes below that swing low.
        3. The preceding confirmed swing high is identified.
        4. The candidate high must have been confirmed before
           the break and remain intact before the BOS candle.

    The latest candle is excluded. It is evaluated separately
    by analyze_market_structure().
    """

    events = []

    historical_end = len(data) - 1

    for position, swing in enumerate(swings):

        swing_type = swing.get("type")
        swing_price = _swing_price(swing)
        confirmation_index = _swing_confirmation_index(
            swing
        )

        if swing_price is None:
            continue

        if confirmation_index < 0:
            continue

        # ----------------------------------
        # BULLISH BOS CANDIDATE
        # ----------------------------------

        if swing_type == "swing_high":

            previous_lows = [
                item for item in swings[:position]
                if item.get("type") == "swing_low"
                and _swing_index(item) < _swing_index(swing)
            ]

            if not previous_lows:
                continue

            break_index = None

            for candle_index in range(
                confirmation_index + 1,
                historical_end,
            ):
                close = float(
                    data.iloc[candle_index]["close"]
                )

                if close > swing_price:
                    break_index = candle_index
                    break

            if break_index is None:
                continue

            eligible_lows = [
                item for item in previous_lows
                if (
                    _swing_confirmation_index(item)
                    < break_index
                    and _swing_price(item) is not None
                )
            ]

            if not eligible_lows:
                continue

            protected = eligible_lows[-1]

            if not _protected_swing_intact(
                data,
                protected,
                break_index,
                "bullish",
            ):
                continue

            events.append({
                "direction": "bullish",
                "event": "BOS",
                "break_index": break_index,
                "protected_swing": protected,
                "broken_swing": swing,
                "protected_swing_intact": True,
            })

        # ----------------------------------
        # BEARISH BOS CANDIDATE
        # ----------------------------------

        elif swing_type == "swing_low":

            previous_highs = [
                item for item in swings[:position]
                if item.get("type") == "swing_high"
                and _swing_index(item) < _swing_index(swing)
            ]

            if not previous_highs:
                continue

            break_index = None

            for candle_index in range(
                confirmation_index + 1,
                historical_end,
            ):
                close = float(
                    data.iloc[candle_index]["close"]
                )

                if close < swing_price:
                    break_index = candle_index
                    break

            if break_index is None:
                continue

            eligible_highs = [
                item for item in previous_highs
                if (
                    _swing_confirmation_index(item)
                    < break_index
                    and _swing_price(item) is not None
                )
            ]

            if not eligible_highs:
                continue

            protected = eligible_highs[-1]

            if not _protected_swing_intact(
                data,
                protected,
                break_index,
                "bearish",
            ):
                continue

            events.append({
                "direction": "bearish",
                "event": "BOS",
                "break_index": break_index,
                "protected_swing": protected,
                "broken_swing": swing,
                "protected_swing_intact": True,
            })

    if not events:
        return {
            "available": False,
            "direction": None,
            "event": "NONE",
            "protected_high": None,
            "protected_low": None,
            "break_index": None,
            "broken_swing": None,
            "protected_swing_intact": False,
            "reason": (
                "No historical close-confirmed BOS with an "
                "intact, previously confirmed protected "
                "swing was found."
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
        "protected_swing": protected,
        "protected_swing_intact": True,
        "reason": (
            "Historical BOS found using a candle close beyond "
            "a confirmed swing. The candidate protected swing "
            "was confirmed before the break and remained "
            "intact by candle-close validation."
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
                "qualification_only": True,
                "reason": (
                    "Pullback depth is measured from the "
                    "identified impulse. This is a setup "
                    "qualification, not an entry confirmation."
                ),
            }

    elif direction == "bearish":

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
                "qualification_only": True,
                "reason": (
                    "Pullback depth is measured from the "
                    "identified impulse. This is a setup "
                    "qualification, not an entry confirmation."
                ),
            }

    return {
        "available": False,
        "direction": direction.upper(),
        "retracement_percent": None,
        "valid": False,
        "qualification_only": True,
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
    Analyze market structure using confirmed swings.

    Historical direction:
        Derived from the latest historical close-confirmed BOS
        with an intact candidate protected swing.

    Current market bias:
        Derived independently from confirmed swing structure.

    CHoCH:
        Requires a close beyond the candidate protected swing.

    BOS:
        Requires a close beyond the latest confirmed swing.

    Current candle:
        Excluded from historical BOS detection and evaluated
        separately for a new structure event.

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

    # --------------------------------------
    # PREVIOUS STRUCTURAL DIRECTION
    # --------------------------------------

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

    # --------------------------------------
    # PROTECTED SWING CANDIDATES
    # --------------------------------------

    protected_high = None
    protected_low = None

    if (
        historical_structure["available"]
        and active_direction == historical_structure["direction"]
    ):
        protected_high = historical_structure["protected_high"]
        protected_low = historical_structure["protected_low"]

    protected_structure_validated = (
        historical_structure["available"]
        and (
            protected_high is not None
            or protected_low is not None
        )
    )

    # --------------------------------------
    # BIAS / HISTORICAL DIRECTION CONFLICT
    # --------------------------------------

    direction_conflict = (
        active_direction is not None
        and current_bias in ("BULLISH", "BEARISH")
        and active_direction.upper() != current_bias
    )

    if direction_conflict:
        conflict_reason = (
            "Current swing bias conflicts with the latest "
            "historical BOS direction. The engine keeps both "
            "readings separate and does not force alignment."
        )
    else:
        conflict_reason = (
            "No direct conflict between the available "
            "historical direction and current swing bias."
        )

    # --------------------------------------
    # CURRENT CANDLE EVENT
    # --------------------------------------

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
                "the candidate protected low."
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
                "the candidate protected high."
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

    # --------------------------------------
    # PULLBACK ANALYSIS
    # --------------------------------------

    pullback = {
        "available": False,
        "valid": False,
        "retracement_percent": None,
        "qualification_only": True,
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

    # --------------------------------------
    # RESULT
    # --------------------------------------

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

        # Protected swing information.
        "protected_high": protected_high,
        "protected_low": protected_low,
        "protected_structure_validated": (
            protected_structure_validated
        ),
        "protected_structure_status": (
            "HISTORICAL_BOS_CANDIDATE_VALIDATED"
            if protected_structure_validated
            else "NOT_VALIDATED"
        ),

        # Historical structure.
        "historical_structure": historical_structure,
        "previous_direction": active_direction,
        "direction_source": direction_source,

        # Conflict reporting.
        "direction_conflict": direction_conflict,
        "direction_conflict_reason": conflict_reason,

        # Latest candle event.
        "structure_event": event,
        "structure_event_reason": event_reason,

        # Pullback qualification.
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
        "version": "0.4",
        "status": "VALIDATION FOUNDATION",

        "minimum_pullback_percent": (
            MINIMUM_PULLBACK_PERCENT
        ),

        "wick_only_breaks": False,
        "automatic_swing_detection": True,
        "automatic_structure_analysis": True,

        "historical_bos_direction_tracking": True,
        "protected_swing_detection": (
            "SEQUENCE-BASED HISTORICAL BOS CANDIDATE"
        ),
        "protected_swing_close_integrity_check": True,

        "automatic_choch_tracking": True,
        "current_bias_conflict_reporting": True,

        "pullback_is_entry_signal": False,
        "generates_trade_signals": False,
        "live_orders_enabled": False,
    }
