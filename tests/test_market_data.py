
import unittest
from unittest.mock import patch

import pandas as pd

from engines.market_data import (
    fetch_ohlc,
    get_available_markets,
    get_available_timeframes,
)


def make_candle(timestamp, open_price=100):
    return {
        "time": int(
            pd.Timestamp(timestamp, tz="UTC").timestamp() * 1000
        ),
        "open": open_price,
        "high": open_price + 5,
        "low": open_price - 5,
        "close": open_price + 2,
        "volume": 10,
    }


class TestCoinDCXMarketData(unittest.TestCase):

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

        self.assertIn("1min", timeframes)
        self.assertIn("5min", timeframes)
        self.assertIn("15min", timeframes)
        self.assertIn("1h", timeframes)
        self.assertIn("4h", timeframes)
        self.assertIn("1d", timeframes)

    @patch("engines.market_data.get_market_details")
    def test_dynamic_market_discovery(self, mock_details):

        mock_details.return_value = [
            {
                "status": "active",
                "pair": "B-BTC_USDT",
                "target_currency_short_name": "BTC",
                "base_currency_short_name": "USDT",
                "target_currency_name": "Bitcoin",
            },
            {
                "status": "active",
                "pair": "B-ETH_USDT",
                "target_currency_short_name": "ETH",
                "base_currency_short_name": "USDT",
                "target_currency_name": "Ethereum",
            },
            {
                "status": "inactive",
                "pair": "B-OLD_USDT",
                "target_currency_short_name": "OLD",
                "base_currency_short_name": "USDT",
                "target_currency_name": "Old Coin",
            },
        ]

        markets = get_available_markets()

        self.assertEqual(len(markets), 2)
        self.assertIn("B-BTC_USDT", markets.values())
        self.assertIn("B-ETH_USDT", markets.values())
        self.assertNotIn("B-OLD_USDT", markets.values())

    @patch("engines.market_data._get_json")
    def test_successful_15min_fetch(self, mock_get):

        mock_get.return_value = [
            make_candle("2026-11-27 10:00:00", 100),
            make_candle("2026-11-27 10:15:00", 105),
        ]

        result = fetch_ohlc(
            symbol="B-BTC_USDT",
            interval="15min",
            outputsize=200,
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
            float(result.iloc[-1]["close"]),
            107.0,
        )

        self.assertEqual(
            result.attrs["provider"],
            "CoinDCX",
        )

        self.assertEqual(
            result.attrs["market_pair"],
            "B-BTC_USDT",
        )

        mock_get.assert_called_once()

    @patch("engines.market_data._get_json")
    def test_five_minute_aggregation(self, mock_get):

        mock_get.return_value = [
            make_candle("2026-11-27 10:00:00", 100),
            make_candle("2026-11-27 10:01:00", 101),
            make_candle("2026-11-27 10:02:00", 102),
            make_candle("2026-11-27 10:03:00", 103),
            make_candle("2026-11-27 10:04:00", 104),
        ]

        result = fetch_ohlc(
            symbol="B-BTC_USDT",
            interval="5min",
            outputsize=1,
        )

        self.assertEqual(len(result), 1)
        self.assertTrue(result.attrs["aggregated"])
        self.assertEqual(
            result.attrs["source_interval"],
            "1m",
        )

        candle = result.iloc[0]

        self.assertEqual(float(candle["open"]), 100.0)
        self.assertEqual(float(candle["high"]), 109.0)
        self.assertEqual(float(candle["low"]), 95.0)
        self.assertEqual(float(candle["close"]), 106.0)
        self.assertEqual(float(candle["volume"]), 50.0)

    @patch("engines.market_data._get_json")
    def test_provider_api_error(self, mock_get):

        mock_get.return_value = {
            "status": "error",
            "message": "Invalid market pair",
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


if __name__ == "__main__":
    unittest.main()
