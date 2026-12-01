
# ==========================================
# BIGMAN — STRATEGY PIPELINE
# Integration Layer
# Version: 0.3
# ==========================================

from engines.multi_timeframe import (
    analyze_multi_timeframe,
    TIMEFRAME_PRESETS,
)

from engines.market_structure import (
    analyze_market_structure,
)

from engines.liquidity import (
    detect_liquidity_sweep,
)


VALID_ROLES = ("HTF", "MTF", "LTF")
VALID_DIRECTIONS = ("bullish", "bearish")
VALID_LIQUIDITY_SIDES = ("buy_side", "sell_side")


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

        if direction not in VALID_DIRECTIONS:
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


def _validate_liquidity_levels(liquidity_levels):
    """
    Expected format:

    {
        "HTF": {
            "buy_side": 2050.0,
            "sell_side": 2000.0
        },
        "LTF": {
            "sell_side": 2010.0
        }
    }

    Levels must be explicitly supplied.
    The pipeline does not invent liquidity levels.
    """

    if liquidity_levels is None:
        return {}

    if not isinstance(liquidity_levels, dict):
        raise ValueError(
            "Liquidity levels must be a dictionary."
        )

    normalized = {}

    for role, levels in liquidity_levels.items():

        if role not in VALID_ROLES:
            raise ValueError(
                "Liquidity level keys must be HTF, MTF or LTF."
            )

        if not isinstance(levels, dict):
            raise ValueError(
                "Each role's liquidity levels must be a dictionary."
            )

        normalized[role] = {}

        for side, level in levels.items():

            if side not in VALID_LIQUIDITY_SIDES:
                raise ValueError(
                    "Liquidity side must be buy_side or sell_side."
                )

            if (
                isinstance(level, bool)
                or not isinstance(level, (int, float))
            ):
                raise ValueError(
                    "Liquidity levels must be numeric."
                )

            import math

            if not math.isfinite(level):
                raise ValueError(
                    "Liquidity levels must be finite."
                )

            normalized[role][side] = float(level)

    return normalized


# ==========================================
# MARKET DATA NORMALIZATION
# ==========================================

def _prepare_market_data(
    market_data_by_timeframe,
    preset,
):
    """
    Ensure every required timeframe is represented.

    Missing or empty datasets become None.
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
# LIQUIDITY ANALYSIS
# ==========================================

def _analyze_liquidity(
    prepared_data,
    timeframe_analysis,
    liquidity_levels,
):
    """
    Analyze explicitly supplied liquidity levels.

    A sweep is an analytical event, not a trade signal.
    """

    results = {}

    for role in VALID_ROLES:

        role_analysis = timeframe_analysis.get(role)

        if not isinstance(role_analysis, dict):
            results[role] = {
                "status": "SKIPPED",
                "reason": "Timeframe analysis unavailable.",
                "sweeps": {},
            }
            continue

        timeframe = role_analysis.get("timeframe")

        if not isinstance(timeframe, str):
            results[role] = {
                "status": "SKIPPED",
                "reason": "Timeframe identifier unavailable.",
                "sweeps": {},
            }
            continue

        market_data = prepared_data.get(timeframe)

        if market_data is None:
            results[role] = {
                "status": "SKIPPED",
                "timeframe": timeframe,
                "reason": "Market data unavailable.",
                "sweeps": {},
            }
            continue

        if getattr(market_data, "empty", False):
            results[role] = {
                "status": "SKIPPED",
                "timeframe": timeframe,
                "reason": "Market data is empty.",
                "sweeps": {},
            }
            continue

        role_levels = liquidity_levels.get(role, {})

        if not role_levels:
            results[role] = {
                "status": "NOT_CONFIGURED",
                "timeframe": timeframe,
                "reason": "No explicit liquidity levels supplied.",
                "sweeps": {},
            }
            continue

        sweep_results = {}

        for side in VALID_LIQUIDITY_SIDES:

            level = role_levels.get(side)

            if level is None:
                sweep_results[side] = {
                    "status": "NOT_CONFIGURED",
                }
                continue

            sweep = detect_liquidity_sweep(
                data=market_data,
                liquidity_level=level,
                liquidity_side=side,
            )

            sweep_results[side] = {
                "status": "ANALYZED",
                "level": level,
                "result": sweep,
            }

        results[role] = {
            "status": "ANALYZED",
            "timeframe": timeframe,
            "sweeps": sweep_results,
        }

    return results


# ==========================================
# STRATEGY PIPELINE
# ==========================================

def run_strategy_pipeline(
    market_data_by_timeframe,
    preset="INTRADAY",
    previous_directions=None,
    left_bars=2,
    right_bars=2,
    liquidity_levels=None,
):
    """
    BIGMAN integration pipeline v0.3.

    Stage 1:
        Multi-timeframe analysis.

    Stage 2:
        Market structure analysis.

    Stage 3:
        Explicit-level liquidity sweep analysis.

    Previous structural directions are supplied separately.
    They are never inferred from MTF alignment.

    This function does not generate trade signals
    or place live orders.
    """

    _validate_market_data(market_data_by_timeframe)

    preset = _validate_preset(preset)

    previous_directions = _validate_previous_directions(
        previous_directions
    )

    liquidity_levels = _validate_liquidity_levels(
        liquidity_levels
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

    if not isinstance(mtf_result, dict):
        raise ValueError(
            "MTF engine returned an invalid result."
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
    # STAGE 3 — LIQUIDITY ANALYSIS
    # --------------------------------------

    liquidity_results = _analyze_liquidity(
        prepared_data=prepared_data,
        timeframe_analysis=timeframe_analysis,
        liquidity_levels=liquidity_levels,
    )

    # --------------------------------------
    # STAGE 4 — PIPELINE STATUS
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
        "pipeline_version": "0.3",

        "pipeline_status": pipeline_status,

        "mtf_analysis": mtf_result,

        "market_structure": structure_results,

        "liquidity_analysis": liquidity_results,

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
        "version": "0.3",
        "status": "READY",

        "integrated_stages": [
            "Multi-timeframe analysis",
            "Market structure analysis",
            "Liquidity sweep analysis",
        ],

        "previous_direction_source": (
            "EXPLICIT INPUT ONLY"
        ),

        "liquidity_level_source": (
            "EXPLICIT INPUT ONLY"
        ),

        "trade_signal_generation": False,
        "live_orders_enabled": False,
    }
