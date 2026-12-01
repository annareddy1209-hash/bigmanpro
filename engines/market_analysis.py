
# ==========================================
# BIGMAN — MARKET ANALYSIS ENGINE
# Provider: CoinDCX
# ==========================================

from engines.market_data import fetch_ohlc
from engines.charts import create_candlestick_chart


def analyze_market(
    api_key=None,
    symbol=None,
    interval="15min",
    outputsize=200,
):
    """
    Fetch CoinDCX candles and prepare the market chart.

    Uses the same OHLC dataframe that is passed to the
    BIGMAN strategy engines. Does not place trades.
    """

    market_data = fetch_ohlc(
        api_key=api_key,
        symbol=symbol,
        interval=interval,
        outputsize=outputsize,
    )

    if market_data is None or market_data.empty:
        raise ValueError(
            f"No market data returned for {symbol}."
        )

    chart = create_candlestick_chart(
        data=market_data,
        symbol=symbol,
        interval=interval,
    )

    latest_price = float(
        market_data.iloc[-1]["close"]
    )

    previous_price = (
        float(market_data.iloc[-2]["close"])
        if len(market_data) > 1
        else latest_price
    )

    change = latest_price - previous_price

    change_percent = (
        (change / previous_price) * 100
        if previous_price != 0
        else 0.0
    )

    provider = market_data.attrs.get(
        "provider", "CoinDCX"
    )

    market_pair = market_data.attrs.get(
        "market_pair", symbol
    )

    last_candle_time = market_data.iloc[-1]["datetime"]

    return {
        "symbol": symbol,
        "market_pair": market_pair,
        "provider": provider,
        "interval": interval,
        "data": market_data,
        "chart": chart,
        "latest_price": latest_price,
        "previous_price": previous_price,
        "change": change,
        "change_percent": change_percent,
        "candles_count": len(market_data),
        "last_candle_time": last_candle_time,
        "live_orders_enabled": False,
    }
