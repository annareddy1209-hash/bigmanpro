
import streamlit as st

from engines.market_analysis import analyze_market
from engines.market_data import (
    fetch_ohlc,
    get_available_markets,
    get_available_timeframes,
)


PRESETS = {
    "Intraday": "INTRADAY",
    "Swing": "SWING",
    "Scalping": "SCALPING",
}

TIMEFRAME_LABELS = {
    "1min": "1 Minute",
    "5min": "5 Minutes",
    "15min": "15 Minutes",
    "1h": "1 Hour",
    "4h": "4 Hours",
    "1d": "1 Day",
}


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


def contains_contract(markets, terms):
    """Check whether an active futures contract matches any search term."""
    for label, symbol in markets.items():
        text = f"{label} {symbol}".upper()
        if any(term.upper() in text for term in terms):
            return True
    return False


def render_market_dashboard():

    st.title("📈 BIGMAN Futures Market Analysis")
    st.caption(
        "CoinDCX Futures market data with multi-timeframe analysis. "
        "Spot markets are not used."
    )

    # --------------------------------------
    # LOAD ACTIVE COINDCX FUTURES MARKETS
    # --------------------------------------

    try:
        markets = get_available_markets()

        if not markets:
            raise ValueError(
                "No active CoinDCX Futures contracts were found."
            )

    except Exception as error:
        st.error(
            f"Could not load CoinDCX Futures contracts: {error}"
        )

        if st.button("Retry loading Futures contracts"):
            st.rerun()

        return

    # --------------------------------------
    # LOAD AVAILABLE TIMEFRAMES
    # --------------------------------------

    try:
        available_timeframes = get_available_timeframes()

        timeframe_options = [
            timeframe
            for timeframe in available_timeframes
            if timeframe in TIMEFRAME_LABELS
        ]

        if not timeframe_options:
            raise ValueError(
                "No supported Futures timeframes were returned."
            )

    except Exception as error:
        st.error(f"Timeframe configuration error: {error}")
        return

    # --------------------------------------
    # CONTRACT AVAILABILITY
    # --------------------------------------

    has_gold = contains_contract(
        markets,
        ("XAU", "GOLD"),
    )

    has_ethereum = contains_contract(
        markets,
        ("ETH", "ETHEREUM"),
    )

    has_bitcoin = contains_contract(
        markets,
        ("BTC", "BITCOIN"),
    )

    st.subheader("Available Futures Contracts")

    available_assets = []

    if has_gold:
        available_assets.append("Gold")
    if has_ethereum:
        available_assets.append("Ethereum")
    if has_bitcoin:
        available_assets.append("Bitcoin")

    if available_assets:
        st.success(
            "Detected active contracts: "
            + ", ".join(available_assets)
        )
    else:
        st.info(
            "Gold, Ethereum and Bitcoin will appear here "
            "when their contracts are present in the active "
            "CoinDCX Futures instrument list."
        )

    st.caption(
        f"Total active Futures contracts discovered: {len(markets)}"
    )

    # --------------------------------------
    # RESTORE USER SELECTIONS
    # --------------------------------------

    market_labels = list(markets.keys())

    st.session_state.setdefault(
        "bigman_selected_asset",
        market_labels[0],
    )

    st.session_state.setdefault(
        "bigman_selected_timeframe",
        "15min",
    )

    st.session_state.setdefault(
        "bigman_selected_preset",
        "Intraday",
    )

    if st.session_state["bigman_selected_asset"] not in markets:
        st.session_state["bigman_selected_asset"] = market_labels[0]

    if (
        st.session_state["bigman_selected_timeframe"]
        not in timeframe_options
    ):
        st.session_state["bigman_selected_timeframe"] = (
            "15min"
            if "15min" in timeframe_options
            else timeframe_options[0]
        )

    if st.session_state["bigman_selected_preset"] not in PRESETS:
        st.session_state["bigman_selected_preset"] = "Intraday"

    # Restore widget values after page navigation.
    if st.session_state.get("bigman_asset_widget") not in markets:
        st.session_state["bigman_asset_widget"] = (
            st.session_state["bigman_selected_asset"]
        )

    if (
        st.session_state.get("bigman_timeframe_widget")
        not in timeframe_options
    ):
        st.session_state["bigman_timeframe_widget"] = (
            st.session_state["bigman_selected_timeframe"]
        )

    if st.session_state.get("bigman_preset_widget") not in PRESETS:
        st.session_state["bigman_preset_widget"] = (
            st.session_state["bigman_selected_preset"]
        )

    # --------------------------------------
    # FUTURES CONTRACT SELECTION
    # --------------------------------------

    col1, col2 = st.columns(2)

    with col1:
        asset_name = st.selectbox(
            "Select CoinDCX Futures Contract",
            market_labels,
            key="bigman_asset_widget",
            on_change=save_asset,
        )

    with col2:
        interval = st.selectbox(
            "Chart Timeframe",
            timeframe_options,
            format_func=lambda value: TIMEFRAME_LABELS.get(
                value,
                value,
            ),
            key="bigman_timeframe_widget",
            on_change=save_timeframe,
        )

    preset_name = st.selectbox(
        "Strategy Timeframe Mode",
        list(PRESETS.keys()),
        key="bigman_preset_widget",
        on_change=save_preset,
    )

    symbol = markets[asset_name]
    preset = PRESETS[preset_name]

    selection = (symbol, interval, preset)

    st.caption(
        f"Provider: CoinDCX Futures | Contract: {symbol}"
    )

    # --------------------------------------
    # REQUIRED STRATEGY TIMEFRAMES
    # --------------------------------------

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

    missing_timeframes = [
        timeframe
        for timeframe in required_timeframes
        if timeframe not in available_timeframes
    ]

    if missing_timeframes:
        st.error(
            "Required strategy timeframes are unavailable: "
            + ", ".join(missing_timeframes)
        )
        return

    # --------------------------------------
    # FETCH FUTURES MARKET DATA
    # --------------------------------------

    if st.button(
        "🔄 Fetch Futures Market Data",
        type="primary",
        use_container_width=True,
    ):

        for key in (
            "bigman_market_result",
            "bigman_market_selection",
            "bigman_mtf_data",
            "bigman_mtf_preset",
            "bigman_strategy_analysis",
            "bigman_market_error",
        ):
            st.session_state.pop(key, None)

        with st.spinner(
            f"Fetching {symbol} Futures candles from CoinDCX..."
        ):

            try:
                result = analyze_market(
                    api_key=None,
                    symbol=symbol,
                    interval=interval,
                    outputsize=200,
                )

                if (
                    result.get("data") is None
                    or result["data"].empty
                ):
                    raise ValueError(
                        "The selected Futures timeframe returned no candles."
                    )

                market_data_by_timeframe = {}

                for timeframe in required_timeframes:

                    if timeframe == interval:
                        timeframe_data = result["data"]
                    else:
                        timeframe_data = fetch_ohlc(
                            api_key=None,
                            symbol=symbol,
                            interval=timeframe,
                            outputsize=200,
                        )

                    if (
                        timeframe_data is None
                        or timeframe_data.empty
                    ):
                        raise ValueError(
                            f"No Futures candles returned for {timeframe}."
                        )

                    market_data_by_timeframe[timeframe] = (
                        timeframe_data
                    )

                # Save only after every required timeframe succeeds.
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
                    f"{symbol}: CoinDCX Futures data loaded successfully."
                )

            except Exception as error:
                st.session_state["bigman_market_error"] = str(error)
                st.error(f"Futures market-data error: {error}")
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
        st.error(f"Last Futures data error: {market_error}")

    if result is None or saved_selection != selection:

        if result is not None:
            st.info(
                "Your previous market data belongs to another "
                "contract or timeframe. Press Fetch Futures Market "
                "Data to load the current selection."
            )
        else:
            st.info(
                "Choose a Futures contract and strategy mode, "
                "then press Fetch Futures Market Data."
            )

        return

    # --------------------------------------
    # MARKET OVERVIEW
    # --------------------------------------

    st.divider()

    st.subheader(
        f"{asset_name} — {TIMEFRAME_LABELS.get(interval, interval)}"
    )

    st.caption(
        f"Exchange: CoinDCX Futures | Contract: {symbol}"
    )

    metric1, metric2, metric3 = st.columns(3)

    metric1.metric(
        "Latest Price",
        f"{result['latest_price']:,.8f}",
    )

    metric2.metric(
        "Price Change",
        f"{result['change']:+,.8f}",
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

    last_candle_time = result.get("last_candle_time")

    st.caption(
        f"Provider: {result.get('provider', 'CoinDCX Futures')} | "
        f"Candles: {result['candles_count']} | "
        f"Last candle: {last_candle_time} (UTC)"
    )

    if result["data"].attrs.get("aggregated"):
        st.info(
            "This timeframe is aggregated from supported "
            "CoinDCX Futures candle intervals."
        )

    # --------------------------------------
    # MULTI-TIMEFRAME DATA STATUS
    # --------------------------------------

    st.divider()
    st.subheader("Multi-Timeframe Data Status")

    mtf_data = st.session_state.get(
        "bigman_mtf_data",
        {},
    )

    for timeframe in required_timeframes:

        timeframe_data = mtf_data.get(timeframe)

        if timeframe_data is not None and not timeframe_data.empty:
            st.success(
                f"{timeframe}: {len(timeframe_data)} candles loaded"
            )
        else:
            st.error(
                f"{timeframe}: Data unavailable"
            )

    # --------------------------------------
    # RAW FUTURES MARKET DATA
    # --------------------------------------

    with st.expander("View Raw Futures Market Data"):
        st.dataframe(
            result["data"].tail(50),
            use_container_width=True,
        )

    # --------------------------------------
    # TRADING SAFETY
    # --------------------------------------

    st.warning(
        "BIGMAN is preparing Futures market analysis only. "
        "Live orders are disabled. Futures trading involves "
        "leverage and can cause rapid losses. Verify contract "
        "specifications, margin, funding and all signals before "
        "making any trading decision."
    )
