
# ==========================================
# BIGMAN — CONFLUENCE ENGINE
# Strategy Integration: PA / SMC
# Version: 0.2
# ==========================================


VALID_DIRECTIONS = {"BULLISH", "BEARISH"}

DEFAULT_CONFIRMATIONS = (
    "mtf_alignment",
    "market_structure",
    "liquidity_sweep",
    "inducement",
    "order_block",
    "fvg",
    "premium_discount",
    "candle_confirmation",
)


# ==========================================
# INPUT VALIDATION
# ==========================================

def _validate_direction(direction):
    if not isinstance(direction, str):
        raise ValueError("Direction must be BULLISH or BEARISH.")

    direction = direction.strip().upper()

    if direction not in VALID_DIRECTIONS:
        raise ValueError("Direction must be BULLISH or BEARISH.")

    return direction


def _validate_confirmations(confirmations):
    if not isinstance(confirmations, dict):
        raise ValueError("Confirmations must be a dictionary.")

    if not confirmations:
        raise ValueError("At least one confirmation is required.")

    for name in confirmations:
        if not isinstance(name, str) or not name.strip():
            raise ValueError(
                "Every confirmation must have a valid name."
            )


# ==========================================
# CONFIRMATION NORMALIZATION
# ==========================================

def _read_confirmation(value, direction):
    """
    Supported formats:

    True / False
    BULLISH / BEARISH / NEUTRAL

    Structured format:
    {
        "confirmed": True,
        "direction": "BULLISH",
        "event_id": "event-001"
    }
    """

    event_id = None

    if isinstance(value, bool):
        return value, False, event_id

    if isinstance(value, str):
        normalized = value.strip().upper()

        if normalized == direction:
            return True, False, event_id

        if normalized in VALID_DIRECTIONS:
            return False, True, event_id

        if normalized == "NEUTRAL":
            return False, False, event_id

        raise ValueError(
            "Invalid confirmation direction: " + value
        )

    if isinstance(value, dict):
        confirmed = value.get("confirmed", False)
        result_direction = value.get("direction")
        event_id = value.get("event_id")

        if not isinstance(confirmed, bool):
            raise ValueError(
                "Structured confirmation 'confirmed' "
                "must be True or False."
            )

        if result_direction is not None:
            if not isinstance(result_direction, str):
                raise ValueError(
                    "Confirmation direction must be a string."
                )

            result_direction = result_direction.strip().upper()

            if result_direction not in (
                VALID_DIRECTIONS | {"NEUTRAL"}
            ):
                raise ValueError(
                    "Invalid structured confirmation direction."
                )

            if result_direction in VALID_DIRECTIONS:
                if result_direction != direction:
                    return False, True, event_id

                return confirmed, False, event_id

        return confirmed, False, event_id

    raise ValueError(
        "Confirmation values must be Boolean, directional "
        "strings, or structured dictionaries."
    )


# ==========================================
# CONFLUENCE EVALUATION
# ==========================================

def evaluate_confluence(
    direction,
    confirmations,
    required_confirmations=None,
    minimum_confirmations=3,
):
    """
    Evaluates directional strategy confirmations.

    Opposite-direction confirmations block eligibility.

    Confirmations sharing the same event_id are counted
    only once to reduce duplicate-event scoring.

    This engine does not independently create trade signals.
    """

    direction = _validate_direction(direction)

    _validate_confirmations(confirmations)

    if required_confirmations is None:
        required_confirmations = []

    if not isinstance(
        required_confirmations,
        (list, tuple, set)
    ):
        raise ValueError(
            "Required confirmations must be a list, tuple, or set."
        )

    required_confirmations = list(required_confirmations)

    for name in required_confirmations:
        if not isinstance(name, str) or not name.strip():
            raise ValueError(
                "Required confirmation names must be valid strings."
            )

        if name not in confirmations:
            raise ValueError(
                "Required confirmation missing: " + name
            )

    if (
        isinstance(minimum_confirmations, bool)
        or not isinstance(minimum_confirmations, int)
        or minimum_confirmations < 1
    ):
        raise ValueError(
            "Minimum confirmations must be a positive integer."
        )

    if minimum_confirmations > len(confirmations):
        raise ValueError(
            "Minimum confirmations cannot exceed "
            "the number of supplied confirmations."
        )

    passed = []
    failed = []
    conflicts = []
    required_failed = []

    seen_events = {}

    unique_passed = []
    duplicate_confirmations = []

    # --------------------------------------
    # Evaluate each confirmation
    # --------------------------------------

    for name, value in confirmations.items():

        is_confirmed, is_conflict, event_id = (
            _read_confirmation(value, direction)
        )

        if is_conflict:
            conflicts.append(name)
            failed.append(name)

            if name in required_confirmations:
                required_failed.append(name)

            continue

        if not is_confirmed:
            failed.append(name)

            if name in required_confirmations:
                required_failed.append(name)

            continue

        # ----------------------------------
        # Duplicate event protection
        # ----------------------------------

        if event_id is not None:
            if not isinstance(event_id, str) or not event_id.strip():
                raise ValueError(
                    "event_id must be a non-empty string."
                )

            if event_id in seen_events:
                duplicate_confirmations.append(name)

                # A duplicate cannot count as a separate
                # confirmation.
                if name in required_confirmations:
                    required_failed.append(name)

                continue

            seen_events[event_id] = name

        passed.append(name)
        unique_passed.append(name)

    # --------------------------------------
    # Calculate score
    # --------------------------------------

    passed_count = len(unique_passed)
    total_count = len(confirmations)

    score = passed_count

    score_percent = round(
        (passed_count / total_count) * 100,
        2
    )

    # --------------------------------------
    # Final eligibility
    # --------------------------------------

    minimum_met = (
        passed_count >= minimum_confirmations
    )

    required_met = (
        len(required_failed) == 0
    )

    no_directional_conflict = (
        len(conflicts) == 0
    )

    eligible = (
        minimum_met
        and required_met
        and no_directional_conflict
    )

    status = (
        "CONFIRMED"
        if eligible
        else "WAIT"
    )

    # --------------------------------------
    # Return analysis
    # --------------------------------------

    return {
        "direction": direction,

        "status": status,
        "eligible": eligible,

        "score": score,
        "score_percent": score_percent,

        "passed_count": passed_count,
        "total_count": total_count,

        "passed": passed,
        "failed": failed,

        "required_failed": required_failed,

        "conflicts": conflicts,

        "duplicate_confirmations": (
            duplicate_confirmations
        ),

        "minimum_confirmations": (
            minimum_confirmations
        ),

        "minimum_met": minimum_met,
        "required_met": required_met,

        "no_directional_conflict": (
            no_directional_conflict
        ),

        "live_trading": False,
    }
