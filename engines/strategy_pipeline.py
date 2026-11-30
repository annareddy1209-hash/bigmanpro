
# ==========================================
# BIGMAN — STRATEGY PIPELINE
# Integration Layer
# Version: 0.1
# ==========================================

from engines.multi_timeframe import (
    analyze_multi_timeframe,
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


def _validate_previous_directions(previous_directions):
    if previous_directions is None:
        return {}

    if not isinstance(previous_directions, dict):
        raise ValueError(
            "Previous directions must be a dictionary."
        )

    for role, direction in previous_directions.items():
        if role not in VALID_ROLES:
            raise ValueError(
                "Previous direction keys must be HTF, MTF or LTF."
            )

        if direction is not None and not isinstance(direction, str):
            raise ValueError(
                "Previous directions must be strings or None."
            )

    return previous_directions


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

    This function does not generate trade signals
    or place live orders.
    """

    _validate_market_data(market_data_by_timeframe)

    previous_directions = _validate_previous_directions(
        previous_directions
    )

    _validate_swing_settings(
        left_bars,
        right_bars,
    )

    # --------------------------------------
    # STAGE 1 — MULTI-TIMEFRAME ANALYSIS
    # --------------------------------------

    mtf_result = analyze_multi_timeframe(
        market_data_by_timeframe=market_data_by_timeframe,
        preset=preset,
        left_bars=left_bars,
        right_bars=right_bars,
    )

    structure_results = {}

    timeframe_analysis = mtf_result.get(
        "timeframe_analysis",
        {},
    )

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

        if timeframe not in market_data_by_timeframe:
            structure_results[role] = {
                "status": "SKIPPED",
                "timeframe": timeframe,
                "reason": "Timeframe market data is unavailable.",
            }
            continue

        market_data = market_data_by_timeframe[timeframe]

        if market_data is None or market_data.empty:
            structure_results[role] = {
                "status": "SKIPPED",
                "timeframe": timeframe,
                "reason": "Timeframe dataset is empty.",
            }
            continue

        structure_results[role] = analyze_market_structure(
            data=market_data,
            previous_direction=previous_directions.get(role),
            left_bars=left_bars,
            right_bars=right_bars,
        )

    # --------------------------------------
    # PIPELINE STATUS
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
        "pipeline_version": "0.1",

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
        "version": "0.1",
        "status": "READY",
        "integrated_stages": [
            "Multi-timeframe analysis",
            "Market structure analysis",
        ],
        "trade_signal_generation": False,
        "live_orders_enabled": False,
    }
