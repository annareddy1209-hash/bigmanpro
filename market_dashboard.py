
import streamlit as st

from engines.market_analysis import analyze_market
from engines.market_data import fetch_ohlc


ASSETS = {
    "Gold": "XAU/USD",
    "Bitcoin": "BTC/USD",
    "Ethereum": "ETH/USD",
}

TIMEFRAMES = {
    "5 Minutes": "5min",
    "15 Minutes": "15min",
    "1 Hour": "1h",
    "4 Hours": "4h",
}

PRESETS = {
    "Intraday": "INTRADAY",
    "Swing": "SWING",
    "Scalping": "SCALPING",
}


# ==========================================
# PERSISTENT MARKET SELECTION
# ==========================================

def save_asset():
    st.session_state["bigman_selected_asset"] = (
        st.session_state["bigman_asset_widget"]
    )


def save_timeframe():
    st.session_state["bigman_selected_timeframe"] = (
        st.session_state["bigman_timeframe_widget"]
    )


def save_preset():
    st.session_state["bigman_selected_preset"] = (
        st.session_state["bigman_preset_widget"]
    )


def render_market_dashboard():

    st.title("📈 BIGMAN Market Analysis")
    st.caption(
        "Market data and automatic multi-timeframe preparation"
    )

    # --------------------------------------
    # API KEY
    # --------------------------------------

    try:
        api_key = st.secrets["TWELVE_DATA_API_KEY"]

    except Exception:
        st.error(
            "Twelve Data API key is missing. "
            "Add it in Streamlit App Settings → Secrets."
        )
        return

    # --------------------------------------
    # RESTORE LAST USER SELECTION
    # --------------------------------------

    st.session_state.setdefault(
        "bigman_selected_asset", "Gold"
    )

    st.session_state.setdefault(
        "bigman_selected_timeframe", "15 Minutes"
    )

    st.session_state.setdefault(
        "bigman_selected_preset", "Intraday"
    )

    # Restore widget values after page navigation
    if "bigman_asset_widget" not in st.session_state:
        st.session_state["bigman_asset_widget"] = (
            st.session_state["bigman_selected_asset"]
        )

    if "bigman_timeframe_widget" not in st.session_state:
        st.session_state["bigman_timeframe_widget"] = (
            st.session_state["bigman_selected_timeframe"]
        )

    if "bigman_preset_widget" not in st.session_state:
        st.session_state["bigman_preset_widget"] = (
            st.session_state["bigman_selected_preset"]
        )

    # --------------------------------------
    # MARKET SELECTION
    # --------------------------------------

    col1, col2 = st.columns(2)

    with col1:
        asset_name = st.selectbox(
            "Select Market",
            list(ASSETS.keys()),
            key="bigman_asset_widget",
            on_change=save_asset,
        )

    with col2:
        timeframe_name = st.selectbox(
            "Chart Timeframe",
            list(TIMEFRAMES.keys()),
            key="bigman_timeframe_widget",
            on_change=save_timeframe,
        )

    preset_name = st.selectbox(
        "Strategy Timeframe Mode",
        list(PRESETS.keys()),
        key="bigman_preset_widget",
        on_change=save_preset,
    )

    symbol = ASSETS[asset_name]
    interval = TIMEFRAMES[timeframe_name]
    preset = PRESETS[preset_name]

    selection = (symbol, interval, preset)

    # --------------------------------------
    # FETCH MARKET DATA
    # --------------------------------------

    if st.button(
        "🔄 Fetch Market Data",
        type="primary",
        use_container_width=True,
    ):

        # Remove old data before a new fetch.
        # This prevents stale market data from being used.
        st.session_state.pop(
            "bigman_market_result", None
        )

        st.session_state.pop(
            "bigman_market_selection", None
        )

        st.session_state.pop(
            "bigman_mtf_data", None
        )

        st.session_state.pop(
            "bigman_mtf_preset", None
        )

        st.session_state.pop(
            "bigman_strategy_analysis", None
        )

        st.session_state["bigman_market_error"] = None

        with st.spinner(
            f"Fetching {symbol} data for all required timeframes..."
        ):

            try:

                # Fetch selected chart timeframe
                result = analyze_market(
                    api_key=api_key,
                    symbol=symbol,
                    interval=interval,
                    outputsize=200,
                )

                if result["data"] is None or result["data"].empty:
                    raise ValueError(
                        "The chart timeframe returned no candles."
                    )

                # Determine required timeframes
                if preset == "SCALPING":
                    required_timeframes = (
                        "1h",
                        "15min",
                        "5min",
                    )
                else:
                    required_timeframes = (
                        "4h",
                        "1h",
                        "15min",
                    )

                market_data_by_timeframe = {}

                # Fetch all required MTF data
                for timeframe in required_timeframes:

                    if timeframe == interval:

                        timeframe_data = result["data"]

                    else:

                        timeframe_data = fetch_ohlc(
                            api_key=api_key,
                            symbol=symbol,
                            interval=timeframe,
                            outputsize=200,
                        )

                    if timeframe_data is None or timeframe_data.empty:
                        raise ValueError(
                            f"No candles returned for {timeframe}."
                        )

                    market_data_by_timeframe[timeframe] = (
                        timeframe_data
                    )

                # Save only after every required timeframe succeeds
                st.session_state["bigman_market_result"] = result

                st.session_state["bigman_market_selection"] = (
                    selection
                )

                st.session_state["bigman_mtf_data"] = (
                    market_data_by_timeframe
                )

                st.session_state["bigman_mtf_preset"] = preset

                st.session_state["bigman_market_error"] = None

                st.success(
                    f"{symbol}: market data loaded successfully."
                )

            except Exception as error:

                st.session_state["bigman_market_error"] = str(error)

                st.error(
                    f"Market data error: {error}"
                )

                return

    # --------------------------------------
    # RESTORE FETCHED DATA
    # --------------------------------------

    result = st.session_state.get(
        "bigman_market_result"
    )

    saved_selection = st.session_state.get(
        "bigman_market_selection"
    )

    market_error = st.session_state.get(
        "bigman_market_error"
    )

    if market_error:
        st.error(
            f"Last market-data error: {market_error}"
        )

    if result is None or saved_selection != selection:

        if result is not None:
            st.info(
                f"Previously loaded market: {saved_selection[0]}. "
                f"Currently selected: {symbol}. "
                "Press Fetch Market Data to load the new selection."
            )
        else:
            st.info(
                "Select a market and strategy mode, then press "
                "'Fetch Market Data'."
            )

        return

    # --------------------------------------
    # MARKET OVERVIEW
    # --------------------------------------

    st.subheader(
        f"{result['symbol']} — {timeframe_name}"
    )

    metric1, metric2, metric3 = st.columns(3)

    metric1.metric(
        "Latest Price",
        f"{result['latest_price']:,.4f}",
    )

    metric2.metric(
        "Price Change",
        f"{result['change']:+,.4f}",
    )

    metric3.metric(
        "Change %",
        f"{result['change_percent']:+.2f}%",
    )

    # --------------------------------------
    # CHART
    # --------------------------------------

    st.plotly_chart(
        result["chart"],
        use_container_width=True,
        key="bigman_market_chart",
    )

    st.caption(
        f"Candles loaded: {result['candles_count']} | "
        "Times displayed in UTC"
    )

    # --------------------------------------
    # MTF DATA STATUS
    # --------------------------------------

    st.divider()

    st.subheader("Multi-Timeframe Data Status")

    mtf_data = st.session_state.get(
        "bigman_mtf_data",
        {},
    )

    required_timeframes = (
        ("1h", "15min", "5min")
        if preset == "SCALPING"
        else ("4h", "1h", "15min")
    )

    for timeframe in required_timeframes:

        if timeframe in mtf_data:

            st.success(
                f"{timeframe}: "
                f"{len(mtf_data[timeframe])} candles loaded"
            )

        else:

            st.error(
                f"{timeframe}: Data unavailable"
            )

    # --------------------------------------
    # RAW DATA
    # --------------------------------------

    with st.expander("View Raw Market Data"):

        st.dataframe(
            result["data"].tail(50),
            use_container_width=True,
        )

    st.warning(
        "Analysis and market-data preparation only. "
        "BIGMAN does not place live trades."
    )
