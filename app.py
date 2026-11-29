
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


# ==========================================
# BIGMAN — TRADING INTELLIGENCE TERMINAL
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
st.sidebar.caption("BIGMAN | Development Build 0.5")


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
        "Market data, charting and preliminary "
        "multi-timeframe analysis are integrated. "
        "Complete trade-signal generation is still under development."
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

                    st.session_state[
                        "bigman_strategy_analysis"
                    ] = analysis

                    st.session_state[
                        "bigman_strategy_analysis_selection"
                    ] = tuple(selection)

                    st.success(
                        "Multi-timeframe analysis completed."
                    )

                except Exception as error:

                    st.session_state.pop(
                        "bigman_strategy_analysis",
                        None,
                    )

                    st.session_state.pop(
                        "bigman_strategy_analysis_selection",
                        None,
                    )

                    st.error(
                        f"Strategy analysis error: {error}"
                    )

        # ----------------------------------
        # DISPLAY ANALYSIS
        # ----------------------------------

        analysis = st.session_state.get(
            "bigman_strategy_analysis"
        )

        analysis_selection = st.session_state.get(
            "bigman_strategy_analysis_selection"
        )

        if (
            analysis is not None
            and analysis_selection == tuple(selection)
        ):

            st.divider()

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

            st.subheader("3. Strategy Permission")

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

            st.subheader("4. Engine Status")

            st.write("Market bias: Analysed")
            st.write("MTF alignment: Evaluated")
            st.write("BOS / CHoCH: Not yet integrated here")
            st.write("Liquidity confirmation: Not yet integrated here")
            st.write("Order Block confirmation: Not yet integrated here")
            st.write("FVG confirmation: Not yet integrated here")
            st.write("Risk validation: Not yet integrated here")

            st.success(
                "LIVE ORDERS DISABLED"
            )

            st.caption(
                "BIGMAN currently performs preliminary market-bias "
                "and timeframe-alignment analysis. It does not "
                "generate executable trading signals."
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
    st.write("Version: 0.5")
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
    st.write("Liquidity engine: Available")
    st.write("Order Block engine: Available")
    st.write("FVG engine: Available")
    st.write("Confluence engine: Available")
    st.write("Risk management engine: Available")

    st.divider()

    st.write("Market provider: Twelve Data")
    st.write("Database: Not connected")
    st.write("Fully validated trade signals: Not enabled")
    st.write("Live orders: Disabled")

    st.success(
        "BIGMAN ANALYSIS MODE ACTIVE"
    )
