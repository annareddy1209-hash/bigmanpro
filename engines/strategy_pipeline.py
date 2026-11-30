
# ==========================================
# BIGMAN — STRATEGY PIPELINE
# Integration Layer
# Version: 0.2
# ==========================================

from engines.multi_timeframe import (
    analyze_multi_timeframe,
    TIMEFRAME_PRESETS,
)

from engines.market_structure import (
    analyze_market_structure,
)


VALID_ROLES = ("HTF", "MTF", "LTF")


# ==========================================
# INPUT VALIDATION
# ==========================================

def _validate_market_data(market_data_by_timeframe):
    if not isinstance(market_data_by_timeframe, dict):
        raise ValueError(
            "Market data must be a dictionary of timeframe DataFrames."
        )


def _validate_preset(preset):
    if not isinstance(preset, str):
        raise ValueError("Preset must be a string.")

    preset = preset.strip().upper()

    if preset not in TIMEFRAME_PRESETS:
        raise ValueError(
            "Preset must be INTRADAY, SWING or SCALPING."
        )

    return preset


def _validate_previous_directions(previous_directions):
    if previous_directions is None:
        return {}

    if not isinstance(previous_directions, dict):
        raise ValueError(
            "Previous directions must be a dictionary."
        )

    normalized = {}

    for role, direction in previous_directions.items():

        if role not in VALID_ROLES:
            raise ValueError(
                "Previous direction keys must be HTF, MTF or LTF."
            )

        if direction is None:
            normalized[role] = None
            continue

        if not isinstance(direction, str):
            raise ValueError(
                "Previous directions must be strings or None."
            )

        direction = direction.strip().lower()

        if direction not in ("bullish", "bearish"):
            raise ValueError(
                "Previous direction must be bullish or bearish."
            )

        normalized[role] = direction

    return normalized


def _validate_swing_settings(left_bars, right_bars):
    for name, value in (
        ("left_bars", left_bars),
        ("right_bars", right_bars),
    ):
        if (
            isinstance(value, bool)
            or not isinstance(value, int)
            or value < 1
        ):
            raise ValueError(
                name + " must be a positive integer."
            )


# ==========================================
# MARKET DATA NORMALIZATION
# ==========================================

def _prepare_market_data(
    market_data_by_timeframe,
    preset,
):
    """
    Ensure every required timeframe is represented.

    Missing or empty datasets become None so the MTF
    engine can correctly block alignment.
    """

    prepared = dict(market_data_by_timeframe)

    required_timeframes = TIMEFRAME_PRESETS[preset]

    for timeframe in required_timeframes:

        data = prepared.get(timeframe)

        if data is None:
            prepared[timeframe] = None
            continue

        if getattr(data, "empty", False):
            prepared[timeframe] = None

    return prepared


# ==========================================
# STRATEGY PIPELINE
# ==========================================

def run_strategy_pipeline(
    market_data_by_timeframe,
    preset="INTRADAY",
    previous_directions=None,
    left_bars=2,
    right_bars=2,
):
    """
    Runs the first BIGMAN integration stage.

    Stage 1:
        Multi-timeframe market bias and alignment.

    Stage 2:
        Market structure analysis for HTF, MTF and LTF.

    Previous structural directions are supplied separately.
    They are never inferred automatically from MTF alignment.

    This function does not generate trade signals
    or place live orders.
    """

    _validate_market_data(market_data_by_timeframe)

    preset = _validate_preset(preset)

    previous_directions = _validate_previous_directions(
        previous_directions
    )

    _validate_swing_settings(
        left_bars,
        right_bars,
    )

    prepared_data = _prepare_market_data(
        market_data_by_timeframe,
        preset,
    )

    # --------------------------------------
    # STAGE 1 — MULTI-TIMEFRAME ANALYSIS
    # --------------------------------------

    mtf_result = analyze_multi_timeframe(
        market_data_by_timeframe=prepared_data,
        preset=preset,
        left_bars=left_bars,
        right_bars=right_bars,
    )

    timeframe_analysis = mtf_result.get(
        "timeframe_analysis",
        {},
    )

    if not isinstance(timeframe_analysis, dict):
        raise ValueError(
            "MTF engine returned an invalid timeframe analysis."
        )

    structure_results = {}

    # --------------------------------------
    # STAGE 2 — MARKET STRUCTURE
    # --------------------------------------

    for role in VALID_ROLES:

        role_analysis = timeframe_analysis.get(role)

        if not isinstance(role_analysis, dict):
            structure_results[role] = {
                "status": "SKIPPED",
                "reason": "Timeframe analysis is unavailable.",
            }
            continue

        timeframe = role_analysis.get("timeframe")

        if not isinstance(timeframe, str):
            structure_results[role] = {
                "status": "SKIPPED",
                "reason": "Timeframe identifier is unavailable.",
            }
            continue

        market_data = prepared_data.get(timeframe)

        if market_data is None:
            structure_results[role] = {
                "status": "SKIPPED",
                "timeframe": timeframe,
                "reason": "Timeframe market data is unavailable.",
            }
            continue

        if getattr(market_data, "empty", False):
            structure_results[role] = {
                "status": "SKIPPED",
                "timeframe": timeframe,
                "reason": "Timeframe dataset is empty.",
            }
            continue

        # Previous direction is independent of MTF bias.
        previous_direction = previous_directions.get(role)

        result = analyze_market_structure(
            data=market_data,
            previous_direction=previous_direction,
            left_bars=left_bars,
            right_bars=right_bars,
        )

        structure_results[role] = {
            "status": "ANALYZED",
            "timeframe": timeframe,
            "analysis": result,
        }

    # --------------------------------------
    # STAGE 3 — PIPELINE STATUS
    # --------------------------------------

    mtf_aligned = (
        mtf_result.get("valid") is True
        and mtf_result.get("aligned") is True
    )

    pipeline_status = (
        "ANALYSIS_COMPLETE"
        if mtf_aligned
        else "WAIT"
    )

    # --------------------------------------
    # FINAL RESULT
    # --------------------------------------

    return {
        "pipeline_version": "0.2",

        "pipeline_status": pipeline_status,

        "mtf_analysis": mtf_result,

        "market_structure": structure_results,

        "mtf_aligned": mtf_aligned,

        "trade_signal": "NOT_GENERATED",

        "live_orders_enabled": False,
    }


# ==========================================
# ENGINE STATUS
# ==========================================

def get_strategy_pipeline_status():
    return {
        "engine": "BIGMAN Strategy Pipeline",
        "version": "0.2",
        "status": "READY",

        "integrated_stages": [
            "Multi-timeframe analysis",
            "Market structure analysis",
        ],

        "previous_direction_source": (
            "EXPLICIT INPUT ONLY"
        ),

        "trade_signal_generation": False,
        "live_orders_enabled": False,
    }
