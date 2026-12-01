
# ==========================================
# BIGMAN — COINDCX MARKET DATA ENGINE
# Provider: CoinDCX public market-data API
# Public market data does not require an API key.
# ==========================================

import requests
import pandas as pd


API_BASE = "https://api.coindcx.com"
MARKETS_URL = f"{API_BASE}/exchange/v1/markets_details"
CANDLES_URL = f"{API_BASE}/market_data/candles"

MAX_API_CANDLES = 1000

# CoinDCX Spot REST candle intervals.
# 5-minute and 4-hour candles are aggregated from
# 1-minute and 1-hour candles respectively.
INTERVAL_CONFIG = {
    "1min": ("1m", 1, None),
    "5min": ("1m", 5, "5min"),
    "15min": ("15m", 1, None),
    "1h": ("1h", 1, None),
    "4h": ("1h", 4, "4h"),
    "1d": ("1d", 1, None),
}

SUPPORTED_INTERVALS = list(INTERVAL_CONFIG.keys())


def _get_json(url, params=None):
    """GET a CoinDCX public endpoint and return JSON."""
    try:
        response = requests.get(
            url,
            params=params,
            timeout=25,
            headers={"User-Agent": "BIGMAN-Trading-Intelligence/1.0"},
        )
        response.raise_for_status()
        payload = response.json()

    except requests.RequestException as error:
        raise ValueError(
            f"CoinDCX market-data connection failed: {error}"
        ) from error

    except ValueError as error:
        raise ValueError(
            f"CoinDCX returned invalid JSON: {error}"
        ) from error

    if isinstance(payload, dict):
        if payload.get("status") == "error" or payload.get("s") == "error":
            raise ValueError(
                payload.get("message")
                or payload.get("error")
                or "CoinDCX API returned an error."
            )

    return payload


def get_market_details():
    """Return active CoinDCX Spot market details."""
    payload = _get_json(MARKETS_URL)

    if not isinstance(payload, list):
        raise ValueError(
            "CoinDCX market-details response was not a list."
        )

    active_markets = []

    for item in payload:
        if not isinstance(item, dict):
            continue

        if str(item.get("status", "")).lower() != "active":
            continue

        if not item.get("pair"):
            continue

        active_markets.append(item)

    if not active_markets:
        raise ValueError(
            "CoinDCX returned no active Spot markets."
        )

    return active_markets


def get_available_markets():
    """Return a dynamic {display_name: CoinDCX_pair} mapping."""
    markets = {}

    for item in get_market_details():
        target = item.get("target_currency_short_name", "")
        base = item.get("base_currency_short_name", "")
        target_name = item.get("target_currency_name", target)
        pair = item.get("pair")

        if not target or not base or not pair:
            continue

        label = f"{target}/{base} — {target_name}"

        if label in markets:
            label = f"{label} ({pair})"

        markets[label] = pair

    if not markets:
        raise ValueError(
            "No selectable CoinDCX markets were found."
        )

    return markets


def get_available_timeframes():
    """Return supported or aggregated timeframes."""
    return SUPPORTED_INTERVALS.copy()


def _parse_candles(payload):
    """Convert CoinDCX candle JSON into validated OHLC data."""
    if isinstance(payload, dict):
        payload = payload.get("data", [])

    if not isinstance(payload, list) or not payload:
        raise ValueError(
            "CoinDCX returned no candle data for this market."
        )

    df = pd.DataFrame(payload)

    required = ["time", "open", "high", "low", "close"]
    missing = [
        column for column in required
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            f"CoinDCX candle response is missing: {missing}"
        )

    timestamp = pd.to_numeric(df["time"], errors="coerce")

    if timestamp.notna().all():
        df["datetime"] = pd.to_datetime(
            timestamp,
            unit="ms",
            errors="coerce",
            utc=True,
        )
    else:
        df["datetime"] = pd.to_datetime(
            df["time"],
            errors="coerce",
            utc=True,
        )

    for column in ["open", "high", "low", "close"]:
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

    df = df.sort_values("datetime").drop_duplicates(
        subset=["datetime"],
        keep="last",
    )

    df = df[
        ["datetime", "open", "high", "low", "close", "volume"]
    ].reset_index(drop=True)

    if df.empty:
        raise ValueError(
            "CoinDCX returned no valid OHLC candles."
        )

    return df


def _aggregate_candles(data, rule):
    """Aggregate smaller UTC candles into the requested timeframe."""
    indexed = data.set_index("datetime").sort_index()

    aggregated = indexed.resample(
        rule,
        label="left",
        closed="left",
        origin="epoch",
    ).agg(
        {
            "open": "first",
            "high": "max",
            "low": "min",
            "close": "last",
            "volume": "sum",
        }
    )

    aggregated = aggregated.dropna(
        subset=["open", "high", "low", "close"]
    )

    result = aggregated.reset_index()

    if result.empty:
        raise ValueError(
            f"Not enough source candles to build {rule} candles."
        )

    return result


def fetch_ohlc(
    api_key=None,
    symbol=None,
    interval="15min",
    outputsize=200,
):
    """
    Fetch CoinDCX Spot OHLC candles.

    symbol must be the CoinDCX pair identifier, such as
    B-BTC_USDT or I-BTC_INR.

    api_key is retained for backward compatibility but is
    not required for public CoinDCX market data.
    """
    del api_key

    if not isinstance(symbol, str) or not symbol.strip():
        raise ValueError(
            "A CoinDCX pair is required. Select an active market first."
        )

    if interval not in INTERVAL_CONFIG:
        raise ValueError(
            f"Unsupported timeframe: {interval}. "
            f"Supported: {', '.join(SUPPORTED_INTERVALS)}"
        )

    if isinstance(outputsize, bool) or not isinstance(outputsize, int):
        raise ValueError(
            "Output size must be a whole number."
        )

    if not 1 <= outputsize <= 1000:
        raise ValueError(
            "Output size must be between 1 and 1000."
        )

    source_interval, multiplier, resample_rule = (
        INTERVAL_CONFIG[interval]
    )

    requested_source_count = (
        outputsize * multiplier + multiplier * 2
        if resample_rule
        else outputsize
    )

    api_limit = min(
        MAX_API_CANDLES,
        requested_source_count,
    )

    params = {
        "pair": symbol.strip(),
        "interval": source_interval,
        "limit": api_limit,
    }

    payload = _get_json(
        CANDLES_URL,
        params=params,
    )

    market_data = _parse_candles(payload)

    if resample_rule:
        market_data = _aggregate_candles(
            market_data,
            resample_rule,
        )

    market_data = (
        market_data.tail(outputsize).reset_index(drop=True)
    )

    if market_data.empty:
        raise ValueError(
            f"No usable {interval} candles returned for {symbol}."
        )

    market_data.attrs["provider"] = "CoinDCX"
    market_data.attrs["market_pair"] = symbol.strip()
    market_data.attrs["requested_interval"] = interval
    market_data.attrs["source_interval"] = source_interval
    market_data.attrs["aggregated"] = bool(resample_rule)
    market_data.attrs["last_candle_time"] = (
        market_data.iloc[-1]["datetime"]
    )

    return market_data
