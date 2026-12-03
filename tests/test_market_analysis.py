
import unittest
from unittest.mock import patch

import pandas as pd
import plotly.graph_objects as go

from engines.market_analysis import analyze_market


class TestMarketAnalysis(unittest.TestCase):

    def setUp(self):
        self.sample_data = pd.DataFrame({
            "datetime": [
                "2026-12-01 10:00:00",
                "2026-12-01 10:15:00",
            ],
            "open": [100, 105],
            "high": [110, 112],
            "low": [98, 103],
            "close": [108, 107],
            "volume": [1000, 1200],
        })

        self.sample_data.attrs["provider"] = "CoinDCX Futures"
        self.sample_data.attrs["market_type"] = "FUTURES"
        self.sample_data.attrs["market_pair"] = "B-BTC_USDT"

    @patch("engines.market_analysis.fetch_ohlc")
    def test_successful_analysis(self, mock_fetch):
        mock_fetch.return_value = self.sample_data

        result = analyze_market(
            api_key=None,
            symbol="B-BTC_USDT",
            interval="15min",
        )

        self.assertEqual(result["symbol"], "B-BTC_USDT")
        self.assertEqual(result["market_pair"], "B-BTC_USDT")
        self.assertEqual(result["provider"], "CoinDCX Futures")
        self.assertEqual(result["candles_count"], 2)
        self.assertEqual(result["latest_price"], 107.0)
        self.assertEqual(result["previous_price"], 108.0)
        self.assertEqual(result["change"], -1.0)
        self.assertIsInstance(result["chart"], go.Figure)
        self.assertFalse(result["live_orders_enabled"])

        mock_fetch.assert_called_once()

    @patch("engines.market_analysis.fetch_ohlc")
    def test_api_key_is_not_required(self, mock_fetch):
        mock_fetch.return_value = self.sample_data

        result = analyze_market(
            symbol="B-XAU_USDT",
            interval="15min",
        )

        self.assertEqual(result["provider"], "CoinDCX Futures")
        self.assertEqual(result["latest_price"], 107.0)

        mock_fetch.assert_called_once()

    @patch("engines.market_analysis.fetch_ohlc")
    def test_empty_market_data(self, mock_fetch):
        mock_fetch.return_value = pd.DataFrame()

        with self.assertRaises(ValueError):
            analyze_market(
                symbol="B-BTC_USDT",
                interval="15min",
            )

    @patch("engines.market_analysis.fetch_ohlc")
    def test_none_market_data(self, mock_fetch):
        mock_fetch.return_value = None

        with self.assertRaises(ValueError):
            analyze_market(
                symbol="B-ETH_USDT",
                interval="15min",
            )

    @patch("engines.market_analysis.fetch_ohlc")
    def test_api_error_propagates(self, mock_fetch):
        mock_fetch.side_effect = RuntimeError(
            "CoinDCX Futures provider unavailable"
        )

        with self.assertRaises(RuntimeError):
            analyze_market(
                symbol="B-BTC_USDT",
                interval="15min",
            )


if __name__ == "__main__":
    unittest.main()
