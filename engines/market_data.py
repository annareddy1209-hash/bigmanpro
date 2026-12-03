
# ==========================================
# BIGMAN — COINDCX FUTURES MARKET DATA
# Spot removed. Futures only.
# ==========================================

import time
import requests
import pandas as pd

API_BASE = "https://api.coindcx.com"
PUBLIC_BASE = "https://public.coindcx.com"

ACTIVE_URL = (
    f"{API_BASE}/exchange/v1/derivatives/futures/data/active_instruments"
)
CANDLES_URL = f"{PUBLIC_BASE}/market_data/candlesticks"

INTERVAL_CONFIG = {
    "1min": ("1", 1, None),
    "5min": ("5", 1, None),
    "15min": ("5", 3, "15min"),
    "1h": ("60", 1, None),
    "4h": ("60", 4, "4h"),
    "1d": ("1D", 1, None),
}

SUPPORTED_INTERVALS = list(INTERVAL_CONFIG.keys())


def _get_json(url, params=None):
    try:
        response = requests.get(
            url,
            params=params,
            timeout=25,
            headers={"User-Agent": "BIGMAN-Futures/1.0"},
        )
        response.raise_for_status()
        return response.json()
    except requests.RequestException as error:
        raise ValueError(
            f"CoinDCX Futures connection failed: {error}"
        ) from error
    except ValueError as error:
        raise ValueError(
            f"Invalid CoinDCX response: {error}"
        ) from error


def get_market_details():
    """Discover active CoinDCX Futures instruments."""
    instruments = []

    for margin in ("USDT", "INR"):
        payload = _get_json(
            ACTIVE_URL,
            params=[("margin_currency_short_name[]", margin)],
        )

        if not isinstance(payload, list):
            continue

        for pair in payload:
            if isinstance(pair, str) and pair not in instruments:
                instruments.append(pair)

    if not instruments:
        raise ValueError(
            "No active CoinDCX Futures instruments found."
        )

    return instruments


def get_available_markets():
    """Return dynamic Futures market labels and pair identifiers."""
    markets = {}

    for pair in get_market_details():
        clean = pair.replace("B-", "")
        label = clean.replace("_", "/") + " — Futures"
        markets[label] = pair

    if not markets:
        raise ValueError("No Futures markets available.")

    return markets


def get_available_timeframes():
    return SUPPORTED_INTERVALS.copy()


def _parse_candles(payload):
    if isinstance(payload, dict):
        if payload.get("s") == "error":
            raise ValueError(
                payload.get("message", "Futures candle API error.")
            )
        payload = payload.get("data", [])

    if not isinstance(payload, list) or not payload:
        raise ValueError("No Futures candles returned.")

    df = pd.DataFrame(payload)

    required = ["time", "open", "high", "low", "close"]
    missing = [c for c in required if c not in df.columns]

    if missing:
        raise ValueError(
            f"Missing Futures candle fields: {missing}"
        )

    timestamp = pd.to_numeric(df["time"], errors="coerce")

    # CoinDCX Futures candle timestamps are milliseconds.
    df["datetime"] = pd.to_datetime(
        timestamp,
        unit="ms",
        utc=True,
        errors="coerce",
    )

    for column in ("open", "high", "low", "close"):
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce",
        )

    if "volume" in df.columns:
        df["volume"] = pd.to_numeric(
            df["volume"],
            errors="coerce",
        )
    else:
        df["volume"] = 0.0

    df = df.dropna(
        subset=["datetime", "open", "high", "low", "close"]
    )

    df = df.sort_values("datetime")
    df = df.drop_duplicates("datetime", keep="last")

    df = df[
        ["datetime", "open", "high", "low", "close", "volume"]
    ].reset_index(drop=True)

    if df.empty:
        raise ValueError("No valid Futures OHLC candles.")

    return df


def _aggregate_candles(data, rule):
    indexed = data.set_index("datetime").sort_index()

    result = indexed.resample(
        rule,
        label="left",
        closed="left",
        origin="epoch",
    ).agg({
        "open": "first",
        "high": "max",
        "low": "min",
        "close": "last",
        "volume": "sum",
    })

    result = result.dropna(
        subset=["open", "high", "low", "close"]
    ).reset_index()

    if result.empty:
        raise ValueError(
            f"Not enough candles to build {rule} timeframe."
        )

    return result


def fetch_ohlc(
    api_key=None,
    symbol=None,
    interval="15min",
    outputsize=200,
):
    """Fetch CoinDCX Futures OHLC data. No API key needed."""

    del api_key

    if not isinstance(symbol, str) or not symbol.strip():
        raise ValueError("Select a Futures instrument first.")

    if interval not in INTERVAL_CONFIG:
        raise ValueError(
            f"Unsupported timeframe: {interval}"
        )

    if (
        isinstance(outputsize, bool)
        or not isinstance(outputsize, int)
        or not 1 <= outputsize <= 1000
    ):
        raise ValueError(
            "Output size must be between 1 and 1000."
        )

    resolution, multiplier, aggregation = (
        INTERVAL_CONFIG[interval]
    )

    source_minutes = {
        "1": 1,
        "5": 5,
        "60": 60,
        "1D": 1440,
    }[resolution]

    required_minutes = (
        outputsize * multiplier * source_minutes
    )

    # Extra source candles allow complete resampling.
    lookback_seconds = (
        (required_minutes + 3 * source_minutes) * 60
    )

    end_time = int(time.time())
    start_time = end_time - lookback_seconds

    params = {
        "pair": symbol.strip(),
        "from": start_time,
        "to": end_time,
        "resolution": resolution,
        "pcode": "f",
    }

    payload = _get_json(CANDLES_URL, params=params)
    data = _parse_candles(payload)

    if aggregation:
        data = _aggregate_candles(data, aggregation)

    data = data.tail(outputsize).reset_index(drop=True)

    if data.empty:
        raise ValueError(
            f"No {interval} Futures candles for {symbol}."
        )

    data.attrs["provider"] = "CoinDCX Futures"
    data.attrs["market_type"] = "FUTURES"
    data.attrs["market_pair"] = symbol.strip()
    data.attrs["requested_interval"] = interval
    data.attrs["source_resolution"] = resolution
    data.attrs["aggregated"] = bool(aggregation)
    data.attrs["last_candle_time"] = data.iloc[-1]["datetime"]

    return data
