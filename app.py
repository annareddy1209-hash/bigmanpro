
import streamlit as st
from datetime import datetime

from strategies.registry import (
    get_all_strategies,
    get_strategy_counts,
    get_strategies_by_category,
)

from market_dashboard import render_market_dashboard

from engines.multi_timeframe import (
    analyze_multi_timeframe,
)

from engines.market_structure import (
    analyze_market_structure,
)


# ==========================================
# BIGMAN — TRADING INTELLIGENCE TERMINAL
# VERSION 0.7
# ==========================================

st.set_page_config(
    page_title="BIGMAN Trading Terminal",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ==========================================
# CUSTOM DESIGN
# ==========================================

st.markdown("""
<style>
.stApp {
    background-color: #0b1020;
    color: #ffffff;
}

section[data-testid="stSidebar"] {
    background-color: #11182b;
}

h1, h2, h3, p, label {
    color: #ffffff;
}

div[data-testid="stMetric"] {
    background: #151f35;
    padding: 15px;
    border-radius: 10px;
    border: 1px solid #263653;
}

.status {
    color: #20d9c4;
    font-weight: bold;
}
</style>
""", unsafe_allow_html=True)


# ==========================================
# DISPLAY HELPERS
# ==========================================

def get_level_price(level):
    """
    Safely extracts a price from a structure level.
    Supports either a dictionary or numeric value.
    """

    if level is None:
        return None

    if isinstance(level, dict):
        return level.get("price")

    return level


def display_level(label, level):

    price = get_level_price(level)

    if price is not None:
        st.write(f"{label}: {price}")
    else:
        st.write(f"{label}: Not identified")


# ==========================================
# LOAD STRATEGY DATA
# ==========================================

strategies = get_all_strategies()
counts = get_strategy_counts()


# ==========================================
# SIDEBAR
# ==========================================

st.sidebar.title("⚡ BIGMAN")
st.sidebar.caption("TRADING INTELLIGENCE SYSTEM")
st.sidebar.divider()

page = st.sidebar.radio(
    "NAVIGATION",
    [
        "Dashboard",
        "Strategy Repository",
        "Market Analysis",
        "Strategy Engine",
        "Trade Signals",
        "Backtesting",
        "Risk Management",
        "Trade Journal",
        "System Status",
    ],
    key="bigman_navigation",
)

st.sidebar.divider()

mode = st.sidebar.selectbox(
    "Trading Mode",
    ["Paper Trading", "Analysis Only"],
)

st.sidebar.success("LIVE ORDERS DISABLED")
st.sidebar.caption("BIGMAN | Development Build 0.7")


# ==========================================
# DASHBOARD
# ==========================================

if page == "Dashboard":

    st.title("⚡ BIGMAN")

    st.subheader(
        "Smart Money & Price Action Trading Terminal"
    )

    st.markdown(
        '<p class="status">● SYSTEM INITIALIZED | LIVE ORDERS DISABLED</p>',
        unsafe_allow_html=True,
    )

    st.divider()

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Catalogued Strategies",
        counts["catalogued"],
    )

    col2.metric(
        "Missing Strategies",
        counts["missing"],
    )

    col3.metric(
        "Active Signals",
        "0",
    )

    col4.metric(
        "Trading Mode",
        mode,
    )

    st.divider()

    st.subheader("Strategy Overview")

    category1, category2, category3 = st.columns(3)

    category1.metric(
        "Price Action",
        len(get_strategies_by_category("Price Action")),
    )

    category2.metric(
        "Smart Money Concepts",
        len(get_strategies_by_category("SMC")),
    )

    category3.metric(
        "Risk Management",
        len(get_strategies_by_category("Risk Management")),
    )

    st.divider()

    st.subheader("System Modules")

    modules = [
        "Market Structure Engine",
        "Swing Detection Engine",
        "Market Bias Engine",
        "Multi-Timeframe Engine",
        "Liquidity Detection Engine",
        "Order Block Engine",
        "Fair Value Gap Engine",
        "Candlestick Confirmation Engine",
        "Confluence Evaluator",
        "Risk Management Engine",
        "Market Data Engine",
        "Candlestick Chart Engine",
    ]

    for module in modules:
        st.write("⚙️", module)

    st.divider()

    st.caption(
        "Last dashboard refresh: "
        + datetime.now().strftime("%d %B %Y, %H:%M:%S")
    )

    st.info(
        "Market data, charting, multi-timeframe analysis "
        "and preliminary SMC-002 market structure analysis "
        "are integrated. Complete trade-signal generation "
        "is still under development."
    )


# ==========================================
# STRATEGY REPOSITORY
# ==========================================

elif page == "Strategy Repository":

    st.title("📚 BIGMAN Strategy Repository")

    st.metric(
        "Catalogued Strategies",
        counts["catalogued"],
    )

    selected_category = st.selectbox(
        "Filter by category",
        [
            "All",
            "Price Action",
            "SMC",
            "Risk Management",
        ],
    )

    if selected_category == "All":
        filtered = strategies

    else:
        filtered = get_strategies_by_category(
            selected_category
        )

    for strategy in filtered:

        with st.expander(
            f"{strategy['id']} — {strategy['name']}"
        ):

            st.write(
                "Category:",
                strategy["category"],
            )

            st.write(
                "Status:",
                strategy["status"],
            )

    st.warning(
        "The repository contains strategy definitions. "
        "Not every catalogue strategy is executable yet."
    )


# ==========================================
# MARKET ANALYSIS
# ==========================================

elif page == "Market Analysis":

    render_market_dashboard()


# ==========================================
# STRATEGY ENGINE
# ==========================================

elif page == "Strategy Engine":

    st.title("🧠 BIGMAN Strategy Engine")

    st.caption(
        "Automatic market structure and multi-timeframe analysis"
    )

    st.divider()

    # --------------------------------------
    # READ SESSION DATA
    # --------------------------------------

    mtf_data = st.session_state.get(
        "bigman_mtf_data"
    )

    preset = st.session_state.get(
        "bigman_mtf_preset"
    )

    selection = st.session_state.get(
        "bigman_market_selection"
    )

    market_result = st.session_state.get(
        "bigman_market_result"
    )

    # --------------------------------------
    # MARKET DATA DIAGNOSTICS
    # --------------------------------------

    with st.expander(
        "🔧 Market Data Diagnostics",
        expanded=True,
    ):

        st.subheader("Session State")

        st.write(
            "Market result exists:",
            market_result is not None,
        )

        st.write(
            "MTF data exists:",
            mtf_data is not None,
        )

        st.write(
            "Strategy preset:",
            preset,
        )

        st.write(
            "Market selection:",
            selection,
        )

        st.write(
            "MTF data type:",
            type(mtf_data).__name__,
        )

        st.divider()

        st.subheader("Required Data Checks")

        if isinstance(mtf_data, dict):

            st.write(
                "Available timeframes:",
                list(mtf_data.keys()),
            )

            for timeframe, dataframe in mtf_data.items():

                if dataframe is None:

                    st.error(
                        f"{timeframe}: Data is None"
                    )

                elif not hasattr(dataframe, "empty"):

                    st.error(
                        f"{timeframe}: Invalid data type "
                        f"({type(dataframe).__name__})"
                    )

                elif dataframe.empty:

                    st.error(
                        f"{timeframe}: No candles available"
                    )

                else:

                    st.success(
                        f"{timeframe}: "
                        f"{len(dataframe)} candles loaded"
                    )

        else:

            st.error(
                "MTF data is missing or is not a dictionary."
            )

        if isinstance(selection, (tuple, list)):

            if len(selection) >= 3:

                st.write("Selected symbol:", selection[0])
                st.write("Chart interval:", selection[1])
                st.write("Selected mode:", selection[2])

        else:

            st.error(
                "Market selection information is missing."
            )

    # --------------------------------------
    # VALIDATE DATA
    # --------------------------------------

    data_valid = (
        isinstance(mtf_data, dict)
        and bool(mtf_data)
        and preset in ("INTRADAY", "SWING", "SCALPING")
        and isinstance(selection, (tuple, list))
        and len(selection) == 3
    )

    if data_valid:

        required_timeframes = (
            ("1h", "15min", "5min")
            if preset == "SCALPING"
            else ("4h", "1h", "15min")
        )

        for timeframe in required_timeframes:

            dataframe = mtf_data.get(timeframe)

            if (
                dataframe is None
                or not hasattr(dataframe, "empty")
                or dataframe.empty
            ):

                data_valid = False
                break

    # --------------------------------------
    # DISPLAY DATA STATUS
    # --------------------------------------

    if not data_valid:

        st.warning(
            "Market data is not ready for analysis."
        )

        st.write(
            "Open Market Analysis, select your asset and strategy mode, "
            "then press Fetch Market Data."
        )

        st.info(
            "Use Market Data Diagnostics above to identify "
            "which value is missing."
        )

    else:

        symbol = selection[0]

        st.success(
            f"Market data ready: {symbol}"
        )

        st.write(
            "Strategy Mode:",
            preset,
        )

        st.divider()

        # ----------------------------------
        # RUN STRATEGY ANALYSIS
        # ----------------------------------

        if st.button(
            "🔍 Run Strategy Analysis",
            type="primary",
            use_container_width=True,
        ):

            with st.spinner(
                "Analysing market structure and timeframe alignment..."
            ):

                try:

                    analysis = analyze_multi_timeframe(
                        market_data_by_timeframe=mtf_data,
                        preset=preset,
                    )

                    timeframe_roles = {
                        "HTF": required_timeframes[0],
                        "MTF": required_timeframes[1],
                        "LTF": required_timeframes[2],
                    }

                    structure_analysis = {}

                    for role, timeframe in timeframe_roles.items():

                        structure_analysis[role] = (
                            analyze_market_structure(
                                data=mtf_data[timeframe],
                            )
                        )

                    st.session_state[
                        "bigman_strategy_analysis"
                    ] = analysis

                    st.session_state[
                        "bigman_structure_analysis"
                    ] = structure_analysis

                    st.session_state[
                        "bigman_strategy_analysis_selection"
                    ] = tuple(selection)

                    st.session_state[
                        "bigman_structure_analysis_selection"
                    ] = tuple(selection)

                    st.success(
                        "Multi-timeframe and v0.3 market structure analysis completed."
                    )

                except Exception as error:

                    st.session_state.pop(
                        "bigman_strategy_analysis",
                        None,
                    )

                    st.session_state.pop(
                        "bigman_structure_analysis",
                        None,
                    )

                    st.session_state.pop(
                        "bigman_strategy_analysis_selection",
                        None,
                    )

                    st.session_state.pop(
                        "bigman_structure_analysis_selection",
                        None,
                    )

                    st.error(
                        f"Strategy analysis error: {error}"
                    )

        # ----------------------------------
        # READ SAVED ANALYSIS
        # ----------------------------------

        analysis = st.session_state.get(
            "bigman_strategy_analysis"
        )

        analysis_selection = st.session_state.get(
            "bigman_strategy_analysis_selection"
        )

        structure_analysis = st.session_state.get(
            "bigman_structure_analysis"
        )

        structure_selection = st.session_state.get(
            "bigman_structure_analysis_selection"
        )

        # ----------------------------------
        # DISPLAY ANALYSIS
        # ----------------------------------

        if (
            analysis is not None
            and analysis_selection == tuple(selection)
        ):

            st.divider()

            # ==================================
            # SECTION 1 — TIMEFRAME MARKET BIAS
            # ==================================

            st.subheader("1. Timeframe Market Bias")

            roles = ["HTF", "MTF", "LTF"]

            columns = st.columns(3)

            for column, role in zip(columns, roles):

                timeframe_result = analysis[
                    "timeframe_analysis"
                ][role]

                with column:

                    st.metric(
                        label=timeframe_result["timeframe"],
                        value=timeframe_result["bias"],
                    )

                    st.caption(
                        "Status: "
                        + str(
                            timeframe_result.get(
                                "status",
                                "UNKNOWN",
                            )
                        )
                    )

                    st.caption(
                        timeframe_result.get(
                            "reason",
                            "No additional information.",
                        )
                    )

            st.divider()

            # ==================================
            # SECTION 2 — MTF ALIGNMENT
            # ==================================

            st.subheader("2. Multi-Timeframe Alignment")

            alignment = analysis["alignment"]

            col1, col2 = st.columns(2)

            col1.metric(
                "Alignment",
                alignment["status"],
            )

            col2.metric(
                "Market Direction",
                alignment["direction"],
            )

            st.info(
                alignment["reason"]
            )

            st.divider()

            # ==================================
            # SECTION 3 — SMC-002 STRUCTURE
            # ==================================

            st.subheader(
                "3. SMC-002 Market Structure Analysis"
            )

            if (
                structure_analysis is not None
                and structure_selection == tuple(selection)
            ):

                for role in roles:

                    result = structure_analysis[role]

                    timeframe = required_timeframes[
                        roles.index(role)
                    ]

                    with st.expander(
                        f"{role} — {timeframe} Structure",
                        expanded=True,
                    ):

                        col1, col2, col3 = st.columns(3)

                        col1.metric(
                            "Market Bias",
                            result.get(
                                "market_bias",
                                "UNKNOWN",
                            ),
                        )

                        col2.metric(
                            "Structure Event",
                            result.get(
                                "structure_event",
                                "UNKNOWN",
                            ),
                        )

                        col3.metric(
                            "Confirmed Swings",
                            result.get(
                                "swing_count",
                                0,
                            ),
                        )

                        st.caption(
                            result.get(
                                "market_bias_reason",
                                "No market-bias explanation available.",
                            )
                        )

                        st.write(
                            "Latest candle close:",
                            result.get("latest_close"),
                        )

                        st.write(
                            "Structure event reason:",
                            result.get(
                                "structure_event_reason",
                                "No event explanation available.",
                            ),
                        )

                        # --------------------------
                        # DIRECTION TRACKING
                        # --------------------------

                        st.divider()

                        st.write("**Historical Structure Tracking**")

                        direction_col1, direction_col2 = (
                            st.columns(2)
                        )

                        direction_col1.write(
                            "Previous direction:",
                            result.get(
                                "previous_direction",
                                "Not established",
                            ),
                        )

                        direction_col2.write(
                            "Direction source:",
                            result.get(
                                "direction_source",
                                "Not available",
                            ),
                        )

                        historical = result.get(
                            "historical_structure"
                        )

                        if historical is not None:

                            st.write(
                                "Historical structure result:"
                            )

                            if isinstance(historical, dict):
                                st.json(historical)
                            else:
                                st.write(historical)

                        else:

                            st.info(
                                "No historical BOS structure was identified "
                                "by the current engine."
                            )

                        # --------------------------
                        # CANDIDATE LEVELS
                        # --------------------------

                        st.divider()

                        st.write("**Latest Confirmed Swing Levels**")

                        high = result.get(
                            "latest_swing_high"
                        )

                        low = result.get(
                            "latest_swing_low"
                        )

                        level_col1, level_col2 = st.columns(2)

                        with level_col1:
                            display_level(
                                "Latest swing high",
                                high,
                            )

                        with level_col2:
                            display_level(
                                "Latest swing low",
                                low,
                            )

                        st.write("**Candidate Protected Levels**")

                        candidate_col1, candidate_col2 = (
                            st.columns(2)
                        )

                        with candidate_col1:
                            display_level(
                                "Candidate protected high",
                                result.get(
                                    "candidate_protected_high"
                                ),
                            )

                        with candidate_col2:
                            display_level(
                                "Candidate protected low",
                                result.get(
                                    "candidate_protected_low"
                                ),
                            )

                        # --------------------------
                        # VALIDATED PROTECTED LEVELS
                        # --------------------------

                        st.divider()

                        st.write("**Protected Structure Validation**")

                        validated = result.get(
                            "protected_structure_validated",
                            False,
                        )

                        if validated:

                            st.success(
                                "Protected structure marked as validated by the engine."
                            )

                        else:

                            st.warning(
                                "Protected structure is not validated."
                            )

                        protected_col1, protected_col2 = (
                            st.columns(2)
                        )

                        with protected_col1:
                            display_level(
                                "Validated protected high",
                                result.get("protected_high"),
                            )

                        with protected_col2:
                            display_level(
                                "Validated protected low",
                                result.get("protected_low"),
                            )

                        # --------------------------
                        # PULLBACK ANALYSIS
                        # --------------------------

                        st.divider()

                        st.write("**SMC-002 Pullback Analysis**")

                        pullback = result.get(
                            "pullback",
                            {},
                        )

                        if (
                            isinstance(pullback, dict)
                            and pullback.get("available")
                        ):

                            pullback_col1, pullback_col2 = (
                                st.columns(2)
                            )

                            pullback_col1.metric(
                                "Retracement",
                                f'{pullback["retracement_percent"]}%',
                            )

                            pullback_col2.metric(
                                "40% Rule",
                                (
                                    "VALID"
                                    if pullback["valid"]
                                    else "INVALID"
                                ),
                            )

                            st.write(
                                "Impulse start:",
                                pullback.get("impulse_start"),
                            )

                            st.write(
                                "Impulse end:",
                                pullback.get("impulse_end"),
                            )

                            st.write(
                                "Pullback price:",
                                pullback.get("pullback_price"),
                            )

                        else:

                            reason = (
                                pullback.get("reason")
                                if isinstance(pullback, dict)
                                else None
                            )

                            st.warning(
                                reason or "Pullback not available."
                            )

                        # --------------------------
                        # CHOCH TRACKING
                        # --------------------------

                        st.divider()

                        st.write("**Automatic CHoCH Tracking**")

                        event = result.get(
                            "structure_event",
                            "NONE",
                        )

                        event_reason = result.get(
                            "structure_event_reason",
                            "",
                        )

                        if event == "CHoCH":

                            st.warning(
                                "The engine reports a CHoCH event. "
                                "Review the historical direction and protected level."
                            )

                        elif validated:

                            st.info(
                                "A protected structure is marked validated. "
                                "The latest structure event is: "
                                + str(event)
                            )

                        else:

                            st.info(
                                "CHoCH cannot be reliably confirmed without "
                                "a validated protected swing and established direction."
                            )

                        st.caption(event_reason)

                        # --------------------------
                        # BIAS / EVENT CONFLICT
                        # --------------------------

                        event_direction = None

                        if isinstance(event_reason, str):

                            if event_reason.startswith("Bearish BOS"):
                                event_direction = "BEARISH"

                            elif event_reason.startswith("Bullish BOS"):
                                event_direction = "BULLISH"

                        market_bias = result.get(
                            "market_bias"
                        )

                        if (
                            event_direction is not None
                            and market_bias in ("BULLISH", "BEARISH")
                            and event_direction != market_bias
                        ):

                            st.warning(
                                "Structure conflict: the latest BOS direction "
                                "does not match the current swing-based market bias. "
                                "Treat this as a condition requiring further analysis, "
                                "not as a reversal confirmation."
                            )

                st.caption(
                    "Historical BOS and protected levels are engine-derived "
                    "candidates. They require further validation before "
                    "being treated as authoritative SMC structure."
                )

            else:

                st.warning(
                    "Market structure analysis is unavailable for this selection. "
                    "Run Strategy Analysis again."
                )

            st.divider()

            # ==================================
            # SECTION 4 — STRATEGY PERMISSION
            # ==================================

            st.subheader("4. Strategy Permission")

            if alignment["buy_allowed_by_alignment"]:

                st.success(
                    "BULLISH ALIGNMENT DETECTED"
                )

                st.write(
                    "BUY direction may be investigated."
                )

                st.warning(
                    "This is not a BUY signal. Entry, stop-loss, "
                    "liquidity and confirmation conditions "
                    "have not yet been validated."
                )

            elif alignment["sell_allowed_by_alignment"]:

                st.error(
                    "BEARISH ALIGNMENT DETECTED"
                )

                st.write(
                    "SELL direction may be investigated."
                )

                st.warning(
                    "This is not a SELL signal. Entry, stop-loss, "
                    "liquidity and confirmation conditions "
                    "have not yet been validated."
                )

            else:

                st.warning(
                    "WAIT — Timeframes are not fully aligned."
                )

            st.divider()

            # ==================================
            # SECTION 5 — ENGINE STATUS
            # ==================================

            st.subheader("5. Engine Status")

            st.write("Market bias: Integrated")
            st.write("MTF alignment: Integrated")
            st.write("Confirmed swing detection: Integrated")
            st.write("Historical structure tracking: Preliminary")
            st.write("Candidate BOS detection: Integrated")
            st.write("Candidate pullback analysis: Integrated")
            st.write("Protected swing validation: Preliminary")
            st.write("Automatic CHoCH evaluation: Preliminary")
            st.write("Liquidity confirmation: Not yet integrated")
            st.write("Order Block confirmation: Not yet integrated")
            st.write("FVG confirmation: Not yet integrated")
            st.write("Risk validation: Not yet integrated")

            st.success(
                "LIVE ORDERS DISABLED"
            )

            st.caption(
                "BIGMAN performs preliminary market-bias, "
                "multi-timeframe and SMC-002 structure analysis. "
                "It does not generate executable trading signals."
            )

        elif analysis is not None:

            st.info(
                "A previous analysis belongs to another market "
                "selection. Run Strategy Analysis again."
            )


# ==========================================
# TRADE SIGNALS
# ==========================================

elif page == "Trade Signals":

    st.title("🎯 BIGMAN Trade Signals")

    st.warning(
        "No fully validated trading signals are currently generated."
    )

    st.write(
        "Signals will require structure, liquidity, "
        "entry confirmation, stop-loss, target and risk validation."
    )

    st.success("LIVE ORDERS DISABLED")


# ==========================================
# BACKTESTING
# ==========================================

elif page == "Backtesting":

    st.title("🧪 BIGMAN Backtesting")

    st.info(
        "Historical strategy testing engine is pending."
    )


# ==========================================
# RISK MANAGEMENT
# ==========================================

elif page == "Risk Management":

    st.title("🛡️ BIGMAN Risk Management")

    st.info(
        "Risk and position-sizing modules are available, "
        "but dashboard integration is pending."
    )

    st.write("Default risk target: 1%")
    st.write("Maximum risk limit: 2%")
    st.write("Minimum reward-to-risk target: 1:2")

    st.success("LIVE ORDERS DISABLED")


# ==========================================
# TRADE JOURNAL
# ==========================================

elif page == "Trade Journal":

    st.title("📒 BIGMAN Trade Journal")

    st.info(
        "Trade journal and persistent database integration are pending."
    )


# ==========================================
# SYSTEM STATUS
# ==========================================

elif page == "System Status":

    st.title("⚙️ BIGMAN System Status")

    st.write("Application: BIGMAN")
    st.write("Version: 0.7")
    st.write("Trading mode:", mode)

    st.divider()

    st.write(
        "Catalogued strategies:",
        counts["catalogued"],
    )

    st.write(
        "Missing strategies:",
        counts["missing"],
    )

    st.divider()

    st.write("Market data engine: Integrated")
    st.write("Chart engine: Integrated")
    st.write("Swing detection engine: Integrated")
    st.write("Market bias engine: Integrated")
    st.write("Multi-timeframe engine: Integrated")
    st.write("Market structure engine: Preliminary v0.3")
    st.write("Liquidity engine: Not yet integrated")
    st.write("Order Block engine: Not yet integrated")
    st.write("FVG engine: Not yet integrated")
    st.write("Confluence engine: Not yet integrated")
    st.write("Risk management engine: Not yet integrated")

    st.divider()

    st.write("Market provider: Twelve Data")
    st.write("Database: Not connected")
    st.write("Fully validated trade signals: Not enabled")
    st.write("Live orders: Disabled")

    st.success(
        "BIGMAN ANALYSIS MODE ACTIVE"
    )
