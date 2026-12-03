
import unittest
from unittest.mock import patch

import pandas as pd

from engines.market_data import (
    fetch_ohlc,
    get_available_markets,
    get_available_timeframes,
)


def make_candle(timestamp, open_price=100, volume=10):
    ts = pd.Timestamp(timestamp, tz="UTC")
    return {
        "time": int(ts.timestamp() * 1000),
        "open": open_price,
        "high": open_price + 5,
        "low": open_price - 5,
        "close": open_price + 2,
        "volume": volume,
    }


class TestCoinDCXFuturesMarketData(unittest.TestCase):

    def test_missing_market_pair(self):
        with self.assertRaises(ValueError):
            fetch_ohlc(symbol=None)

        with self.assertRaises(ValueError):
            fetch_ohlc(symbol="")

    def test_unsupported_interval(self):
        with self.assertRaises(ValueError):
            fetch_ohlc(
                symbol="B-BTC_USDT",
                interval="2days",
            )

    def test_invalid_outputsize(self):
        for size in (0, -1, 1001, 2.5, True):
            with self.subTest(size=size):
                with self.assertRaises(ValueError):
                    fetch_ohlc(
                        symbol="B-BTC_USDT",
                        outputsize=size,
                    )

    def test_available_timeframes(self):
        timeframes = get_available_timeframes()

        for timeframe in (
            "1min",
            "5min",
            "15min",
            "1h",
            "4h",
            "1d",
        ):
            self.assertIn(timeframe, timeframes)

    @patch("engines.market_data.get_market_details")
    def test_dynamic_futures_market_discovery(self, mock_details):

        mock_details.return_value = [
            "B-BTC_USDT",
            "B-ETH_USDT",
            "B-XAU_USDT",
            "B-PAXG_USDT",
        ]

        markets = get_available_markets()

        self.assertEqual(len(markets), 4)

        discovered_pairs = list(markets.values())

        self.assertIn("B-BTC_USDT", discovered_pairs)
        self.assertIn("B-ETH_USDT", discovered_pairs)
        self.assertIn("B-XAU_USDT", discovered_pairs)
        self.assertIn("B-PAXG_USDT", discovered_pairs)

    @patch("engines.market_data._get_json")
    def test_successful_15min_futures_fetch(self, mock_get):

        mock_get.return_value = [
            make_candle("2026-11-27 10:00:00", 100),
            make_candle("2026-11-27 10:05:00", 105),
            make_candle("2026-11-27 10:10:00", 110),
            make_candle("2026-11-27 10:15:00", 115),
            make_candle("2026-11-27 10:20:00", 120),
            make_candle("2026-11-27 10:25:00", 125),
        ]

        result = fetch_ohlc(
            symbol="B-BTC_USDT",
            interval="15min",
            outputsize=2,
        )

        self.assertIsInstance(result, pd.DataFrame)
        self.assertEqual(len(result), 2)

        self.assertTrue(
            pd.api.types.is_numeric_dtype(result["close"])
        )

        self.assertTrue(
            result["datetime"].is_monotonic_increasing
        )

        self.assertEqual(
            float(result.iloc[-1]["open"]),
            115.0,
        )

        self.assertEqual(
            float(result.iloc[-1]["close"]),
            127.0,
        )

        self.assertEqual(
            result.attrs["provider"],
            "CoinDCX Futures",
        )

        self.assertEqual(
            result.attrs["market_type"],
            "FUTURES",
        )

        self.assertEqual(
            result.attrs["market_pair"],
            "B-BTC_USDT",
        )

        self.assertTrue(result.attrs["aggregated"])

        args, kwargs = mock_get.call_args
        self.assertEqual(
            args[0],
            "https://public.coindcx.com/market_data/candlesticks",
        )
        self.assertEqual(kwargs["params"]["resolution"], "5")
        self.assertEqual(kwargs["params"]["pcode"], "f")
        self.assertEqual(kwargs["params"]["pair"], "B-BTC_USDT")

    @patch("engines.market_data._get_json")
    def test_four_hour_aggregation(self, mock_get):

        mock_get.return_value = [
            make_candle("2026-11-27 08:00:00", 100),
            make_candle("2026-11-27 09:00:00", 105),
            make_candle("2026-11-27 10:00:00", 110),
            make_candle("2026-11-27 11:00:00", 115),
        ]

        result = fetch_ohlc(
            symbol="B-ETH_USDT",
            interval="4h",
            outputsize=1,
        )

        self.assertEqual(len(result), 1)
        self.assertTrue(result.attrs["aggregated"])
        self.assertEqual(
            result.attrs["source_resolution"],
            "60",
        )

        candle = result.iloc[0]

        self.assertEqual(float(candle["open"]), 100.0)
        self.assertEqual(float(candle["high"]), 120.0)
        self.assertEqual(float(candle["low"]), 95.0)
        self.assertEqual(float(candle["close"]), 117.0)
        self.assertEqual(float(candle["volume"]), 40.0)

        _, kwargs = mock_get.call_args
        self.assertEqual(kwargs["params"]["resolution"], "60")
        self.assertEqual(kwargs["params"]["pcode"], "f")

    @patch("engines.market_data._get_json")
    def test_provider_api_error(self, mock_get):

        mock_get.return_value = {
            "s": "error",
            "message": "Invalid Futures market pair",
        }

        with self.assertRaises(ValueError):
            fetch_ohlc(
                symbol="B-INVALID_USDT",
                interval="15min",
            )

    @patch("engines.market_data._get_json")
    def test_empty_candle_response(self, mock_get):

        mock_get.return_value = []

        with self.assertRaises(ValueError):
            fetch_ohlc(
                symbol="B-BTC_USDT",
                interval="15min",
            )

    @patch("engines.market_data._get_json")
    def test_missing_candle_fields(self, mock_get):

        mock_get.return_value = [
            {
                "time": 1795773600000,
                "open": 100,
                "close": 102,
            }
        ]

        with self.assertRaises(ValueError):
            fetch_ohlc(
                symbol="B-BTC_USDT",
                interval="5min",
            )


if __name__ == "__main__":
    unittest.main()
