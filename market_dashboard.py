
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


def render_market_dashboard():

    st.title("📈 BIGMAN Market Analysis")
    st.caption("Market data and automatic multi-timeframe preparation")

    try:
        api_key = st.secrets["TWELVE_DATA_API_KEY"]
    except Exception:
        st.error(
            "Twelve Data API key is missing. "
            "Add it in Streamlit App Settings → Secrets."
        )
        return

    col1, col2 = st.columns(2)

    with col1:
        asset_name = st.selectbox(
            "Select Market",
            list(ASSETS.keys()),
        )

    with col2:
        timeframe_name = st.selectbox(
            "Chart Timeframe",
            list(TIMEFRAMES.keys()),
        )

    preset_name = st.selectbox(
        "Strategy Timeframe Mode",
        list(PRESETS.keys()),
    )

    symbol = ASSETS[asset_name]
    interval = TIMEFRAMES[timeframe_name]
    preset = PRESETS[preset_name]

    selection = (symbol, interval, preset)

    if st.button("🔄 Fetch Market Data", type="primary"):

        with st.spinner(
            "Fetching market data for all required timeframes..."
        ):

            try:
                # Fetch selected chart data
                result = analyze_market(
                    api_key=api_key,
                    symbol=symbol,
                    interval=interval,
                    outputsize=200,
                )

                # Determine required MTF timeframes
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

                # Reuse selected chart data when possible
                market_data_by_timeframe = {}

                for timeframe in required_timeframes:

                    if timeframe == interval:
                        market_data_by_timeframe[timeframe] = (
                            result["data"]
                        )
                    else:
                        market_data_by_timeframe[timeframe] = (
                            fetch_ohlc(
                                api_key=api_key,
                                symbol=symbol,
                                interval=timeframe,
                                outputsize=200,
                            )
                        )

                # Save everything for the Strategy Engine
                st.session_state["bigman_market_result"] = result

                st.session_state["bigman_market_selection"] = (
                    selection
                )

                st.session_state["bigman_mtf_data"] = (
                    market_data_by_timeframe
                )

                st.session_state["bigman_mtf_preset"] = preset

                st.success(
                    "Market data loaded for all three timeframes."
                )

            except Exception as error:
                st.error(f"Market data error: {error}")
                return

    result = st.session_state.get(
        "bigman_market_result"
    )

    saved_selection = st.session_state.get(
        "bigman_market_selection"
    )

    if result is None or saved_selection != selection:

        st.info(
            "Select a market and strategy mode, then press "
            "'Fetch Market Data'."
        )
        return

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

    st.plotly_chart(
        result["chart"],
        use_container_width=True,
    )

    st.caption(
        f"Candles loaded: {result['candles_count']} | "
        "Times displayed in UTC"
    )

    st.divider()

    st.subheader("Multi-Timeframe Data Status")

    mtf_data = st.session_state.get(
        "bigman_mtf_data",
        {},
    )

    for timeframe in (
        ("1h", "15min", "5min")
        if preset == "SCALPING"
        else ("4h", "1h", "15min")
    ):

        if timeframe in mtf_data:
            st.success(
                f"{timeframe}: {len(mtf_data[timeframe])} candles loaded"
            )
        else:
            st.error(
                f"{timeframe}: Data unavailable"
            )

    with st.expander("View Raw Market Data"):
        st.dataframe(
            result["data"].tail(50),
            use_container_width=True,
        )

    st.warning(
        "Analysis and market-data preparation only. "
        "BIGMAN does not place live trades."
    )
