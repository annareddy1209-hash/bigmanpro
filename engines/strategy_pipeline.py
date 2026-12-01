
# ==========================================
# BIGMAN — UNIFIED STRATEGY PIPELINE
# Version: 0.4
# Analysis and paper-trading only
# ==========================================

from engines.multi_timeframe import (
    analyze_multi_timeframe,
    TIMEFRAME_PRESETS,
)

from engines.market_structure import analyze_market_structure
from engines.liquidity import detect_liquidity_sweep
from engines.fvg import scan_fvgs
from engines.order_blocks import identify_order_block
from engines.premium_discount import calculate_premium_discount
from engines.inducement import detect_inducement
from engines.confluence import evaluate_confluence
from engines.risk_management import calculate_position_risk


VALID_ROLES = ("HTF", "MTF", "LTF")
VALID_DIRECTIONS = ("bullish", "bearish")
VALID_LIQUIDITY_SIDES = ("buy_side", "sell_side")


# ==========================================
# VALIDATION
# ==========================================

def _validate_market_data(data):
    if not isinstance(data, dict):
        raise ValueError("Market data must be a timeframe dictionary.")


def _validate_preset(preset):
    if not isinstance(preset, str):
        raise ValueError("Preset must be a string.")

    preset = preset.strip().upper()

    if preset not in TIMEFRAME_PRESETS:
        raise ValueError("Preset must be INTRADAY, SWING or SCALPING.")

    return preset


def _validate_directions(directions):
    if directions is None:
        return {}

    if not isinstance(directions, dict):
        raise ValueError("Previous directions must be a dictionary.")

    result = {}

    for role, direction in directions.items():
        if role not in VALID_ROLES:
            raise ValueError("Invalid timeframe role.")

        if direction is None:
            result[role] = None
            continue

        if not isinstance(direction, str):
            raise ValueError("Direction must be a string or None.")

        direction = direction.strip().lower()

        if direction not in VALID_DIRECTIONS:
            raise ValueError("Direction must be bullish or bearish.")

        result[role] = direction

    return result


def _validate_liquidity_levels(levels):
    if levels is None:
        return {}

    if not isinstance(levels, dict):
        raise ValueError("Liquidity levels must be a dictionary.")

    normalized = {}

    for role, role_levels in levels.items():
        if role not in VALID_ROLES:
            raise ValueError("Invalid liquidity timeframe role.")

        if not isinstance(role_levels, dict):
            raise ValueError("Each liquidity role must contain a dictionary.")

        normalized[role] = {}

        for side, level in role_levels.items():
            if side not in VALID_LIQUIDITY_SIDES:
                raise ValueError("Invalid liquidity side.")

            if isinstance(level, bool) or not isinstance(level, (int, float)):
                raise ValueError("Liquidity level must be numeric.")

            import math

            if not math.isfinite(level):
                raise ValueError("Liquidity level must be finite.")

            normalized[role][side] = float(level)

    return normalized


def _validate_strategy_context(context):
    if context is None:
        return {}

    if not isinstance(context, dict):
        raise ValueError("Strategy context must be a dictionary.")

    for role in context:
        if role not in VALID_ROLES:
            raise ValueError("Strategy context keys must be HTF, MTF or LTF.")

        if not isinstance(context[role], dict):
            raise ValueError("Each strategy context role must be a dictionary.")

    return context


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
            raise ValueError(name + " must be a positive integer.")


def _prepare_market_data(data, preset):
    prepared = dict(data)

    for timeframe in TIMEFRAME_PRESETS[preset]:
        candles = prepared.get(timeframe)

        if candles is None or getattr(candles, "empty", False):
            prepared[timeframe] = None

    return prepared


def _safe_analysis(function, **kwargs):
    try:
        return {
            "status": "ANALYZED",
            "result": function(**kwargs),
            "reason": None,
        }
    except Exception as exc:
        return {
            "status": "ERROR",
            "result": None,
            "reason": str(exc),
        }


# ==========================================
# MARKET STRUCTURE
# ==========================================

def _run_structure(prepared, timeframe_analysis, directions,
                   left_bars, right_bars):

    results = {}

    for role in VALID_ROLES:
        role_data = timeframe_analysis.get(role)

        if not isinstance(role_data, dict):
            results[role] = {
                "status": "SKIPPED",
                "reason": "Timeframe analysis unavailable.",
            }
            continue

        timeframe = role_data.get("timeframe")
        candles = prepared.get(timeframe)

        if candles is None:
            results[role] = {
                "status": "SKIPPED",
                "timeframe": timeframe,
                "reason": "Market data unavailable.",
            }
            continue

        result = _safe_analysis(
            analyze_market_structure,
            data=candles,
            previous_direction=directions.get(role),
            left_bars=left_bars,
            right_bars=right_bars,
        )

        result["timeframe"] = timeframe
        results[role] = result

    return results


# ==========================================
# LIQUIDITY SWEEPS
# ==========================================

def _run_liquidity(prepared, timeframe_analysis, levels):

    results = {}

    for role in VALID_ROLES:
        role_data = timeframe_analysis.get(role)

        if not isinstance(role_data, dict):
            results[role] = {
                "status": "SKIPPED",
                "sweeps": {},
            }
            continue

        timeframe = role_data.get("timeframe")
        candles = prepared.get(timeframe)

        if candles is None:
            results[role] = {
                "status": "SKIPPED",
                "timeframe": timeframe,
                "sweeps": {},
            }
            continue

        role_levels = levels.get(role, {})

        if not role_levels:
            results[role] = {
                "status": "NOT_CONFIGURED",
                "timeframe": timeframe,
                "sweeps": {},
            }
            continue

        sweeps = {}

        for side in VALID_LIQUIDITY_SIDES:
            level = role_levels.get(side)

            if level is None:
                sweeps[side] = {"status": "NOT_CONFIGURED"}
                continue

            sweeps[side] = _safe_analysis(
                detect_liquidity_sweep,
                data=candles,
                liquidity_level=level,
                liquidity_side=side,
            )
            sweeps[side]["level"] = level

        results[role] = {
            "status": "ANALYZED",
            "timeframe": timeframe,
            "sweeps": sweeps,
        }

    return results


# ==========================================
# FVG ANALYSIS
# ==========================================

def _run_fvg(prepared, timeframe_analysis, context):

    results = {}

    for role in VALID_ROLES:
        role_data = timeframe_analysis.get(role)

        if not isinstance(role_data, dict):
            results[role] = {"status": "SKIPPED"}
            continue

        timeframe = role_data.get("timeframe")
        candles = prepared.get(timeframe)

        if candles is None:
            results[role] = {
                "status": "SKIPPED",
                "reason": "Market data unavailable.",
            }
            continue

        options = context.get(role, {}).get("fvg", {})

        if not isinstance(options, dict):
            options = {}

        results[role] = _safe_analysis(
            scan_fvgs,
            data=candles,
            direction=options.get("direction"),
            require_unmitigated=options.get(
                "require_unmitigated", True
            ),
            mitigation_mode=options.get(
                "mitigation_mode", "full"
            ),
        )

        results[role]["timeframe"] = timeframe

    return results


# ==========================================
# ORDER BLOCK ANALYSIS
# ==========================================

def _run_order_blocks(prepared, timeframe_analysis, context):

    results = {}

    for role in VALID_ROLES:
        options = context.get(role, {}).get("order_block")

        if not isinstance(options, dict):
            results[role] = {
                "status": "NOT_CONFIGURED",
                "reason": "Explicit BOS and confirmation inputs required.",
            }
            continue

        role_data = timeframe_analysis.get(role)
        timeframe = (
            role_data.get("timeframe")
            if isinstance(role_data, dict)
            else None
        )
        candles = prepared.get(timeframe)

        if candles is None:
            results[role] = {
                "status": "SKIPPED",
                "reason": "Market data unavailable.",
            }
            continue

        required = ("bos_index", "direction", "bos_confirmed")

        if any(key not in options for key in required):
            results[role] = {
                "status": "NOT_CONFIGURED",
                "reason": "BOS index, direction and confirmation required.",
            }
            continue

        kwargs = {
            "data": candles,
            "bos_index": options["bos_index"],
            "direction": options["direction"],
            "bos_confirmed": options["bos_confirmed"],
            "fvg_confirmed": options.get("fvg_confirmed", False),
            "require_fvg": options.get("require_fvg", True),
            "already_used": options.get("already_used", False),
            "lookback": options.get("lookback", 10),
            "displacement_multiplier": options.get(
                "displacement_multiplier", 1.5
            ),
        }

        results[role] = _safe_analysis(
            identify_order_block,
            **kwargs
        )

        results[role]["timeframe"] = timeframe

    return results


# ==========================================
# PREMIUM / DISCOUNT
# ==========================================

def _run_premium_discount(prepared, timeframe_analysis, context):

    results = {}

    for role in VALID_ROLES:
        options = context.get(role, {}).get("dealing_range")

        if not isinstance(options, dict):
            results[role] = {
                "status": "NOT_CONFIGURED",
                "reason": "Explicit dealing-range high and low required.",
            }
            continue

        role_data = timeframe_analysis.get(role)
        timeframe = (
            role_data.get("timeframe")
            if isinstance(role_data, dict)
            else None
        )
        candles = prepared.get(timeframe)

        if candles is None:
            results[role] = {"status": "SKIPPED"}
            continue

        try:
            current_price = options.get("current_price")

            if current_price is None:
                current_price = float(candles["close"].iloc[-1])

            results[role] = _safe_analysis(
                calculate_premium_discount,
                current_price=current_price,
                dealing_range_high=options["high"],
                dealing_range_low=options["low"],
                direction=options.get("direction"),
            )
            results[role]["timeframe"] = timeframe

        except Exception as exc:
            results[role] = {
                "status": "ERROR",
                "reason": str(exc),
            }

    return results


# ==========================================
# INDUCEMENT / IDM
# ==========================================

def _run_inducement(prepared, timeframe_analysis, context):

    results = {}

    for role in VALID_ROLES:
        options = context.get(role, {}).get("inducement")

        if not isinstance(options, dict):
            results[role] = {
                "status": "NOT_CONFIGURED",
                "reason": "Explicit BOS index and IDM level required.",
            }
            continue

        role_data = timeframe_analysis.get(role)
        timeframe = (
            role_data.get("timeframe")
            if isinstance(role_data, dict)
            else None
        )
        candles = prepared.get(timeframe)

        if candles is None:
            results[role] = {"status": "SKIPPED"}
            continue

        required = (
            "bos_index",
            "inducement_level",
            "direction",
        )

        if any(key not in options for key in required):
            results[role] = {
                "status": "NOT_CONFIGURED",
                "reason": "Required IDM inputs are missing.",
            }
            continue

        results[role] = _safe_analysis(
            detect_inducement,
            data=candles,
            bos_index=options["bos_index"],
            inducement_level=options["inducement_level"],
            direction=options["direction"],
        )

        results[role]["timeframe"] = timeframe

    return results


# ==========================================
# RISK ANALYSIS
# ==========================================

def _run_risk(context):

    options = context.get("LTF", {}).get("risk")

    if not isinstance(options, dict):
        return {
            "status": "NOT_CONFIGURED",
            "reason": "Explicit account, entry and stop-loss inputs required.",
        }

    required = (
        "account_balance",
        "risk_percent",
        "entry_price",
        "stop_loss",
        "direction",
    )

    if any(key not in options for key in required):
        return {
            "status": "NOT_CONFIGURED",
            "reason": "Required risk inputs are missing.",
        }

    kwargs = {
        "account_balance": options["account_balance"],
        "risk_percent": options["risk_percent"],
        "entry_price": options["entry_price"],
        "stop_loss": options["stop_loss"],
        "direction": options["direction"],
        "point_value_per_unit": options.get(
            "point_value_per_unit", 1.0
        ),
        "reward_ratios": options.get(
            "reward_ratios", (2.0, 3.0)
        ),
        "max_risk_percent": options.get(
            "max_risk_percent", 2.0
        ),
    }

    return _safe_analysis(
        calculate_position_risk,
        **kwargs
    )


# ==========================================
# CONFLUENCE — FIXED
# ==========================================

def _run_confluence(context):

    options = context.get("LTF", {}).get("confluence")

    if not isinstance(options, dict):
        return {
            "status": "NOT_CONFIGURED",
            "reason": "Directional confirmations not supplied.",
        }

    direction = options.get("direction")
    confirmations = options.get("confirmations")

    # FIX:
    # evaluate_confluence requires a dictionary.
    # Each key is a named confirmation and each value
    # is its result (True/False, direction, or structured data).
    if direction is None or not isinstance(confirmations, dict):
        return {
            "status": "NOT_CONFIGURED",
            "reason": (
                "Direction and named confirmation dictionary required."
            ),
        }

    if not confirmations:
        return {
            "status": "NOT_CONFIGURED",
            "reason": "At least one named confirmation is required.",
        }

    kwargs = {
        "direction": direction,
        "confirmations": confirmations,
        "required_confirmations": options.get(
            "required_confirmations"
        ),
        "minimum_confirmations": options.get(
            "minimum_confirmations", 3
        ),
    }

    return _safe_analysis(
        evaluate_confluence,
        **kwargs
    )


# ==========================================
# MAIN PIPELINE
# ==========================================

def run_strategy_pipeline(
    market_data_by_timeframe,
    preset="INTRADAY",
    previous_directions=None,
    left_bars=2,
    right_bars=2,
    liquidity_levels=None,
    strategy_context=None,
):
    """
    Run BIGMAN's available analysis engines together.

    strategy_context must contain explicit inputs for engines
    that require BOS, IDM, dealing-range, risk or confluence data.

    Missing levels are never invented.
    This pipeline does not generate executable trade signals.
    Live orders remain disabled.
    """

    _validate_market_data(market_data_by_timeframe)

    preset = _validate_preset(preset)

    previous_directions = _validate_directions(
        previous_directions
    )

    liquidity_levels = _validate_liquidity_levels(
        liquidity_levels
    )

    strategy_context = _validate_strategy_context(
        strategy_context
    )

    _validate_swing_settings(left_bars, right_bars)

    prepared = _prepare_market_data(
        market_data_by_timeframe,
        preset,
    )

    # Stage 1: Multi-timeframe analysis
    mtf = analyze_multi_timeframe(
        market_data_by_timeframe=prepared,
        preset=preset,
        left_bars=left_bars,
        right_bars=right_bars,
    )

    if not isinstance(mtf, dict):
        raise ValueError("MTF engine returned an invalid result.")

    timeframe_analysis = mtf.get("timeframe_analysis", {})

    if not isinstance(timeframe_analysis, dict):
        raise ValueError("Invalid MTF timeframe analysis.")

    # Stage 2: Market structure
    structure = _run_structure(
        prepared,
        timeframe_analysis,
        previous_directions,
        left_bars,
        right_bars,
    )

    # Stage 3: Liquidity
    liquidity = _run_liquidity(
        prepared,
        timeframe_analysis,
        liquidity_levels,
    )

    # Stage 4: Fair Value Gaps
    fvg = _run_fvg(
        prepared,
        timeframe_analysis,
        strategy_context,
    )

    # Stage 5: Order Blocks
    order_blocks = _run_order_blocks(
        prepared,
        timeframe_analysis,
        strategy_context,
    )

    # Stage 6: Premium / Discount
    premium_discount = _run_premium_discount(
        prepared,
        timeframe_analysis,
        strategy_context,
    )

    # Stage 7: Inducement
    inducement = _run_inducement(
        prepared,
        timeframe_analysis,
        strategy_context,
    )

    # Stage 8: Confluence
    confluence = _run_confluence(strategy_context)

    # Stage 9: Risk
    risk = _run_risk(strategy_context)

    mtf_aligned = (
        mtf.get("valid") is True
        and mtf.get("aligned") is True
    )

    return {
        "pipeline_version": "0.4",
        "pipeline_status": (
            "ANALYSIS_COMPLETE" if mtf_aligned else "WAIT"
        ),

        "mtf_analysis": mtf,
        "market_structure": structure,
        "liquidity_analysis": liquidity,
        "fvg_analysis": fvg,
        "order_block_analysis": order_blocks,
        "premium_discount_analysis": premium_discount,
        "inducement_analysis": inducement,
        "confluence_analysis": confluence,
        "risk_analysis": risk,

        "mtf_aligned": mtf_aligned,

        "trade_signal": "NOT_GENERATED",
        "live_orders_enabled": False,
    }


# ==========================================
# ENGINE STATUS
# ==========================================

def get_strategy_pipeline_status():
    return {
        "engine": "BIGMAN Unified Strategy Pipeline",
        "version": "0.4",
        "status": "READY",

        "integrated_stages": [
            "Multi-timeframe analysis",
            "Market structure analysis",
            "Liquidity sweep analysis",
            "Fair Value Gap analysis",
            "Order Block analysis",
            "Premium / Discount analysis",
            "Inducement analysis",
            "Confluence evaluation",
            "Risk calculation",
        ],

        "explicit_inputs_required": [
            "Liquidity levels",
            "Order Block BOS details",
            "Inducement BOS and IDM level",
            "Dealing range high and low",
            "Risk account and trade parameters",
            "Directional confluence confirmations",
        ],

        "trade_signal_generation": False,
        "live_orders_enabled": False,
    }
