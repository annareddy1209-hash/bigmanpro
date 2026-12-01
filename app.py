
# ==========================================
# BIGMAN — UNIFIED TRADING INTELLIGENCE
# Version: 0.8
# ==========================================

import streamlit as st
from datetime import datetime

from strategies.registry import (
    get_all_strategies,
    get_strategy_counts,
    get_strategies_by_category,
)

from market_dashboard import render_market_dashboard

from engines.strategy_pipeline import (
    run_strategy_pipeline,
    get_strategy_pipeline_status,
)


# ==========================================
# PAGE CONFIG
# ==========================================

st.set_page_config(
    page_title="BIGMAN Trading Terminal",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ==========================================
# DESIGN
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
    padding: 12px;
    border-radius: 10px;
    border: 1px solid #263653;
}
</style>
""", unsafe_allow_html=True)


# ==========================================
# HELPERS
# ==========================================

def show_result(title, result):
    st.subheader(title)

    if not isinstance(result, dict):
        st.warning("No analysis result available.")
        return

    status = result.get("status", "UNKNOWN")

    if status == "ANALYZED":
        st.success("Analysis completed")
        if result.get("result") is not None:
            st.json(result["result"])

    elif status == "NOT_CONFIGURED":
        st.info(result.get(
            "reason",
            "Required strategy inputs are not configured."
        ))

    elif status == "SKIPPED":
        st.warning(result.get(
            "reason",
            "Analysis was skipped."
        ))

    elif status == "ERROR":
        st.error(result.get(
            "reason",
            "Engine returned an error."
        ))

    else:
        st.write(result)


def show_role_results(title, results):
    st.subheader(title)

    if not isinstance(results, dict):
        st.warning("No results available.")
        return

    for role in ("HTF", "MTF", "LTF"):
        with st.expander(role + " Analysis", expanded=True):
            result = results.get(role)

            if result is None:
                st.info("No result.")
            else:
                st.json(result)


def show_pipeline_report(report):
    st.title("🧠 BIGMAN Unified Strategy Report")

    if not isinstance(report, dict):
        st.error("Invalid pipeline report.")
        return

    mtf = report.get("mtf_analysis", {})
    alignment = mtf.get("alignment", {})

    direction = alignment.get("direction", "UNKNOWN")
    alignment_status = alignment.get("status", "UNKNOWN")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Market Direction", direction)
    col2.metric("MTF Alignment", alignment_status)
    col3.metric(
        "Pipeline",
        report.get("pipeline_status", "UNKNOWN")
    )
    col4.metric(
        "Trade Signal",
        report.get("trade_signal", "NOT_GENERATED")
    )

    if direction == "BULLISH" and alignment_status == "ALIGNED":
        st.success("Bullish timeframe alignment detected.")

    elif direction == "BEARISH" and alignment_status == "ALIGNED":
        st.error("Bearish timeframe alignment detected.")

    else:
        st.warning("WAIT — Timeframes are not fully aligned.")

    st.info(
        alignment.get(
            "reason",
            "No alignment explanation available."
        )
    )

    st.divider()

    # --------------------------------------
    # 1. MTF ANALYSIS
    # --------------------------------------

    st.header("1. Multi-Timeframe Analysis")

    timeframe_analysis = mtf.get("timeframe_analysis", {})

    if isinstance(timeframe_analysis, dict):
        cols = st.columns(3)

        for col, role in zip(cols, ("HTF", "MTF", "LTF")):
            item = timeframe_analysis.get(role, {})

            with col:
                st.metric(
                    item.get("timeframe", role),
                    item.get("bias", "UNKNOWN")
                )
                st.caption(item.get("status", "UNKNOWN"))
                st.caption(item.get("reason", ""))

    st.divider()

    # --------------------------------------
    # 2. MARKET STRUCTURE
    # --------------------------------------

    st.header("2. SMC-002 Market Structure")

    show_role_results(
        "Structure by timeframe",
        report.get("market_structure", {})
    )

    st.divider()

    # --------------------------------------
    # 3. LIQUIDITY
    # --------------------------------------

    st.header("3. SMC-001 Liquidity Sweeps")

    show_role_results(
        "Liquidity analysis",
        report.get("liquidity_analysis", {})
    )

    st.caption(
        "Liquidity sweep detection requires explicit liquidity levels. "
        "Unconfigured levels are not guessed."
    )

    st.divider()

    # --------------------------------------
    # 4. FAIR VALUE GAPS
    # --------------------------------------

    st.header("4. SMC-005 Fair Value Gaps")

    show_role_results(
        "FVG zones",
        report.get("fvg_analysis", {})
    )

    st.divider()

    # --------------------------------------
    # 5. ORDER BLOCKS
    # --------------------------------------

    st.header("5. SMC-004 Order Blocks")

    show_role_results(
        "Order Block analysis",
        report.get("order_block_analysis", {})
    )

    st.divider()

    # --------------------------------------
    # 6. PREMIUM / DISCOUNT
    # --------------------------------------

    st.header("6. SMC-006 Premium / Discount")

    show_role_results(
        "Dealing range analysis",
        report.get("premium_discount_analysis", {})
    )

    st.divider()

    # --------------------------------------
    # 7. INDUCEMENT
    # --------------------------------------

    st.header("7. SMC-009 Inducement / IDM")

    show_role_results(
        "Inducement analysis",
        report.get("inducement_analysis", {})
    )

    st.divider()

    # --------------------------------------
    # 8. CONFLUENCE
    # --------------------------------------

    st.header("8. Strategy Confluence")

    confluence = report.get("confluence_analysis", {})

    if isinstance(confluence, dict):
        st.json(confluence)
    else:
        st.info("Confluence analysis unavailable.")

    st.divider()

    # --------------------------------------
    # 9. RISK MANAGEMENT
    # --------------------------------------

    st.header("9. Risk Management")

    risk = report.get("risk_analysis", {})

    if isinstance(risk, dict):
        st.json(risk)
    else:
        st.info("Risk analysis unavailable.")

    st.divider()

    # --------------------------------------
    # FINAL DECISION
    # --------------------------------------

    st.header("10. BIGMAN Final Assessment")

    st.warning(
        "WAIT / ANALYSIS ONLY — This version does not generate "
        "a validated LONG or SHORT entry."
    )

    st.write("Pipeline status:", report.get("pipeline_status"))
    st.write("MTF aligned:", report.get("mtf_aligned"))
    st.write("Trade signal:", report.get("trade_signal"))

    st.success("LIVE ORDERS DISABLED")

    st.caption(
        "An aligned market direction is not an entry signal. "
        "All required confirmations, entry, stop-loss, target, "
        "position sizing and risk conditions must be validated."
    )


# ==========================================
# LOAD REPOSITORY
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
st.sidebar.caption("BIGMAN | Unified Build 0.8")


# ==========================================
# DASHBOARD
# ==========================================

if page == "Dashboard":

    st.title("⚡ BIGMAN")
    st.subheader("Smart Money & Price Action Trading Terminal")

    st.success("SYSTEM INITIALIZED — LIVE ORDERS DISABLED")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Catalogued Strategies", counts["catalogued"])
    col2.metric("Missing Strategies", counts["missing"])
    col3.metric("Active Signals", "0")
    col4.metric("Trading Mode", mode)

    st.divider()

    st.subheader("Strategy Overview")

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Price Action",
        len(get_strategies_by_category("Price Action"))
    )

    c2.metric(
        "Smart Money Concepts",
        len(get_strategies_by_category("SMC"))
    )

    c3.metric(
        "Risk Management",
        len(get_strategies_by_category("Risk Management"))
    )

    st.divider()

    st.subheader("Unified Analysis Modules")

    modules = [
        "Multi-Timeframe Analysis",
        "Market Structure and BOS / CHoCH",
        "Liquidity Sweep Detection",
        "Fair Value Gap Analysis",
        "Order Block Analysis",
        "Premium / Discount Analysis",
        "Inducement Detection",
        "Confluence Evaluation",
        "Risk and Position Sizing",
    ]

    for module in modules:
        st.write("⚙️", module)

    st.info(
        "The unified pipeline connects the available analysis engines. "
        "Some engines still require explicit inputs and some catalogue "
        "strategies are not yet executable."
    )

    st.caption(
        "Last refresh: "
        + datetime.now().strftime("%d %B %Y, %H:%M:%S")
    )


# ==========================================
# STRATEGY REPOSITORY
# ==========================================

elif page == "Strategy Repository":

    st.title("📚 BIGMAN Strategy Repository")

    st.metric("Catalogued Strategies", counts["catalogued"])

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
        filtered = get_strategies_by_category(selected_category)

    for strategy in filtered:
        with st.expander(
            f"{strategy['id']} — {strategy['name']}"
        ):
            st.write("Category:", strategy["category"])
            st.write("Status:", strategy["status"])

    st.warning(
        "A catalogue entry does not mean its strategy logic "
        "is fully implemented or validated."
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

    st.title("🧠 BIGMAN Unified Strategy Engine")

    st.write(
        "Fetch market data first from Market Analysis, "
        "then run all connected analysis engines together."
    )

    mtf_data = st.session_state.get("bigman_mtf_data")
    preset = st.session_state.get("bigman_mtf_preset")
    selection = st.session_state.get("bigman_market_selection")

    if isinstance(mtf_data, dict):
        st.write("Available timeframes:", list(mtf_data.keys()))

        for timeframe, candles in mtf_data.items():
            if candles is not None and hasattr(candles, "empty"):
                st.write(
                    timeframe,
                    "—",
                    len(candles),
                    "candles"
                )

    else:
        st.warning("Market data is not loaded.")

    st.write("Strategy preset:", preset)
    st.write("Market selection:", selection)

    required_timeframes = (
        ("1h", "15min", "5min")
        if preset == "SCALPING"
        else ("4h", "1h", "15min")
    )

    data_valid = (
        isinstance(mtf_data, dict)
        and preset in ("INTRADAY", "SWING", "SCALPING")
        and isinstance(selection, (tuple, list))
        and len(selection) == 3
        and all(
            timeframe in mtf_data
            and mtf_data[timeframe] is not None
            and hasattr(mtf_data[timeframe], "empty")
            and not mtf_data[timeframe].empty
            for timeframe in required_timeframes
        )
    )

    if not data_valid:
        st.warning(
            "Market data is not ready. Open Market Analysis, "
            "select an asset and preset, then fetch market data."
        )

    else:
        st.success("Market data ready: " + str(selection[0]))

        if st.button(
            "🚀 RUN COMPLETE BIGMAN ANALYSIS",
            type="primary",
            use_container_width=True,
        ):

            with st.spinner(
                "Running unified BIGMAN analysis engines..."
            ):
                try:
                    report = run_strategy_pipeline(
                        market_data_by_timeframe=mtf_data,
                        preset=preset,
                    )

                    st.session_state[
                        "bigman_unified_report"
                    ] = report

                    st.session_state[
                        "bigman_unified_selection"
                    ] = tuple(selection)

                    st.success("Unified analysis completed.")

                except Exception as error:
                    st.session_state.pop(
                        "bigman_unified_report",
                        None
                    )

                    st.session_state.pop(
                        "bigman_unified_selection",
                        None
                    )

                    st.error(
                        "BIGMAN pipeline error: " + str(error)
                    )

    report = st.session_state.get("bigman_unified_report")
    report_selection = st.session_state.get("bigman_unified_selection")

    if (
        report is not None
        and isinstance(selection, (tuple, list))
        and report_selection == tuple(selection)
    ):
        st.divider()
        show_pipeline_report(report)

    elif report is not None:
        st.info(
            "The saved report belongs to another market selection. "
            "Run the analysis again."
        )


# ==========================================
# TRADE SIGNALS
# ==========================================

elif page == "Trade Signals":

    st.title("🎯 BIGMAN Trade Signals")

    st.warning(
        "No fully validated LONG or SHORT signals are generated."
    )

    report = st.session_state.get("bigman_unified_report")

    if isinstance(report, dict):
        st.write(
            "Latest pipeline status:",
            report.get("pipeline_status")
        )

        st.write(
            "Latest market direction:",
            report.get("mtf_analysis", {}).get("direction")
        )

    st.success("LIVE ORDERS DISABLED")


# ==========================================
# BACKTESTING
# ==========================================

elif page == "Backtesting":

    st.title("🧪 BIGMAN Backtesting")

    st.info(
        "Backtesting is not yet connected to the unified pipeline."
    )


# ==========================================
# RISK MANAGEMENT
# ==========================================

elif page == "Risk Management":

    st.title("🛡️ BIGMAN Risk Management")

    st.write("Default risk target: 1%")
    st.write("Maximum risk limit: 2%")
    st.write("Minimum intraday reward-to-risk target: 1:2")
    st.write("Swing reward-to-risk target: 1:3")

    report = st.session_state.get("bigman_unified_report")

    if isinstance(report, dict):
        st.subheader("Latest Risk Engine Result")
        st.json(report.get("risk_analysis", {}))

    st.success("LIVE ORDERS DISABLED")


# ==========================================
# TRADE JOURNAL
# ==========================================

elif page == "Trade Journal":

    st.title("📒 BIGMAN Trade Journal")

    st.info(
        "Persistent trade journal storage is not yet connected."
    )


# ==========================================
# SYSTEM STATUS
# ==========================================

elif page == "System Status":

    st.title("⚙️ BIGMAN System Status")

    status = get_strategy_pipeline_status()

    st.subheader("Unified Pipeline")
    st.json(status)

    st.divider()

    st.write("Application: BIGMAN")
    st.write("Version: 0.8")
    st.write("Trading mode:", mode)
    st.write("Catalogued strategies:", counts["catalogued"])
    st.write("Missing strategies:", counts["missing"])

    st.success("LIVE ORDERS DISABLED")
