
# ==========================================
# BIGMAN — STRATEGY PIPELINE TESTS
# Version: 0.2
# ==========================================

import unittest
import math
from unittest.mock import patch

from engines.strategy_pipeline import run_strategy_pipeline


def make_mtf_result(aligned=True):
    """Create a controlled MTF result for pipeline tests."""

    bias = "BULLISH" if aligned else "NEUTRAL"

    return {
        "valid": True,
        "preset": "INTRADAY",
        "timeframe_analysis": {
            "HTF": {
                "timeframe": "4h",
                "bias": bias,
                "status": "ANALYZED",
            },
            "MTF": {
                "timeframe": "1h",
                "bias": bias,
                "status": "ANALYZED",
            },
            "LTF": {
                "timeframe": "15min",
                "bias": bias,
                "status": "ANALYZED",
            },
        },
        "aligned": aligned,
        "direction": bias,
        "status": "ALIGNED" if aligned else "NOT_ALIGNED",
    }


def make_candles():
    """Create a simple candle DataFrame for liquidity tests."""

    import pandas as pd

    return pd.DataFrame([
        {
            "open": 100.0,
            "high": 105.0,
            "low": 98.0,
            "close": 102.0,
        }
    ])


class TestStrategyPipeline(unittest.TestCase):

    def setUp(self):
        self.market_data = {
            "4h": object(),
            "1h": object(),
            "15min": object(),
        }

    @patch("engines.strategy_pipeline.detect_liquidity_sweep")
    @patch("engines.strategy_pipeline.analyze_market_structure")
    @patch("engines.strategy_pipeline.analyze_multi_timeframe")
    def test_aligned_pipeline(
        self,
        mock_mtf,
        mock_structure,
        mock_liquidity,
    ):
        mock_mtf.return_value = make_mtf_result(True)

        mock_structure.return_value = {
            "market_bias": "BULLISH",
            "structure_event": "BOS",
            "trade_signal": "NOT_GENERATED",
            "live_orders_enabled": False,
        }

        result = run_strategy_pipeline(self.market_data)

        self.assertEqual(
            result["pipeline_status"],
            "ANALYSIS_COMPLETE",
        )

        self.assertEqual(
            result["pipeline_version"],
            "0.3",
        )

        self.assertTrue(result["mtf_aligned"])

        self.assertEqual(
            result["trade_signal"],
            "NOT_GENERATED",
        )

        self.assertFalse(result["live_orders_enabled"])

        self.assertEqual(
            mock_structure.call_count,
            3,
        )

        self.assertEqual(
            result["liquidity_analysis"]["HTF"]["status"],
            "NOT_CONFIGURED",
        )

    @patch("engines.strategy_pipeline.detect_liquidity_sweep")
    @patch("engines.strategy_pipeline.analyze_market_structure")
    @patch("engines.strategy_pipeline.analyze_multi_timeframe")
    def test_unaligned_pipeline_returns_wait(
        self,
        mock_mtf,
        mock_structure,
        mock_liquidity,
    ):
        mock_mtf.return_value = make_mtf_result(False)

        mock_structure.return_value = {
            "market_bias": "NEUTRAL",
            "structure_event": "NONE",
        }

        result = run_strategy_pipeline(self.market_data)

        self.assertEqual(
            result["pipeline_status"],
            "WAIT",
        )

        self.assertFalse(result["mtf_aligned"])

        self.assertEqual(
            mock_structure.call_count,
            3,
        )

    @patch("engines.strategy_pipeline.detect_liquidity_sweep")
    @patch("engines.strategy_pipeline.analyze_market_structure")
    @patch("engines.strategy_pipeline.analyze_multi_timeframe")
    def test_missing_timeframe_is_skipped(
        self,
        mock_mtf,
        mock_structure,
        mock_liquidity,
    ):
        market_data = {
            "4h": object(),
            "1h": None,
            "15min": object(),
        }

        mtf_result = make_mtf_result(False)

        mtf_result["timeframe_analysis"]["MTF"] = {
            "timeframe": "1h",
            "bias": "NEUTRAL",
            "status": "MISSING_DATA",
        }

        mock_mtf.return_value = mtf_result

        mock_structure.return_value = {
            "market_bias": "BULLISH",
        }

        result = run_strategy_pipeline(market_data)

        self.assertEqual(
            result["market_structure"]["MTF"]["status"],
            "SKIPPED",
        )

        self.assertEqual(
            mock_structure.call_count,
            2,
        )

        self.assertEqual(
            result["liquidity_analysis"]["MTF"]["status"],
            "SKIPPED",
        )

        self.assertEqual(
            result["pipeline_status"],
            "WAIT",
        )

    def test_invalid_preset_is_rejected(self):
        with self.assertRaises(ValueError):
            run_strategy_pipeline(
                self.market_data,
                preset="INVALID",
            )

    def test_invalid_previous_direction_key_is_rejected(self):
        with self.assertRaises(ValueError):
            run_strategy_pipeline(
                self.market_data,
                previous_directions={
                    "INVALID": "bullish",
                },
            )

    def test_invalid_previous_direction_is_rejected(self):
        with self.assertRaises(ValueError):
            run_strategy_pipeline(
                self.market_data,
                previous_directions={
                    "HTF": "sideways",
                },
            )

    def test_zero_swing_bars_are_rejected(self):
        with self.assertRaises(ValueError):
            run_strategy_pipeline(
                self.market_data,
                left_bars=0,
            )

    def test_boolean_swing_bars_are_rejected(self):
        with self.assertRaises(ValueError):
            run_strategy_pipeline(
                self.market_data,
                right_bars=True,
            )

    def test_invalid_liquidity_levels_type_is_rejected(self):
        with self.assertRaises(ValueError):
            run_strategy_pipeline(
                self.market_data,
                liquidity_levels="invalid",
            )

    def test_invalid_liquidity_role_is_rejected(self):
        with self.assertRaises(ValueError):
            run_strategy_pipeline(
                self.market_data,
                liquidity_levels={
                    "INVALID": {
                        "buy_side": 100.0,
                    },
                },
            )

    def test_invalid_liquidity_side_is_rejected(self):
        with self.assertRaises(ValueError):
            run_strategy_pipeline(
                self.market_data,
                liquidity_levels={
                    "HTF": {
                        "invalid_side": 100.0,
                    },
                },
            )

    def test_boolean_liquidity_level_is_rejected(self):
        with self.assertRaises(ValueError):
            run_strategy_pipeline(
                self.market_data,
                liquidity_levels={
                    "HTF": {
                        "buy_side": True,
                    },
                },
            )

    def test_nan_liquidity_level_is_rejected(self):
        with self.assertRaises(ValueError):
            run_strategy_pipeline(
                self.market_data,
                liquidity_levels={
                    "HTF": {
                        "buy_side": math.nan,
                    },
                },
            )

    def test_infinite_liquidity_level_is_rejected(self):
        with self.assertRaises(ValueError):
            run_strategy_pipeline(
                self.market_data,
                liquidity_levels={
                    "HTF": {
                        "sell_side": math.inf,
                    },
                },
            )

    @patch("engines.strategy_pipeline.detect_liquidity_sweep")
    @patch("engines.strategy_pipeline.analyze_market_structure")
    @patch("engines.strategy_pipeline.analyze_multi_timeframe")
    def test_explicit_liquidity_level_is_analyzed(
        self,
        mock_mtf,
        mock_structure,
        mock_liquidity,
    ):
        market_data = {
            "4h": make_candles(),
            "1h": make_candles(),
            "15min": make_candles(),
        }

        mock_mtf.return_value = make_mtf_result(True)

        mock_structure.return_value = {
            "market_bias": "BULLISH",
        }

        mock_liquidity.return_value = {
            "detected": True,
            "direction": "bullish",
        }

        levels = {
            "HTF": {
                "sell_side": 98.0,
            },
        }

        result = run_strategy_pipeline(
            market_data,
            liquidity_levels=levels,
        )

        self.assertEqual(
            result["liquidity_analysis"]["HTF"]["status"],
            "ANALYZED",
        )

        self.assertEqual(
            result["liquidity_analysis"]["HTF"]["sweeps"]["sell_side"]["level"],
            98.0,
        )

        self.assertEqual(
            mock_liquidity.call_count,
            1,
        )

        self.assertFalse(result["live_orders_enabled"])

    @patch("engines.strategy_pipeline.analyze_multi_timeframe")
    def test_invalid_mtf_analysis_is_rejected(self, mock_mtf):
        mock_mtf.return_value = {
            "valid": True,
            "aligned": False,
            "timeframe_analysis": None,
        }

        with self.assertRaises(ValueError):
            run_strategy_pipeline(self.market_data)


if __name__ == "__main__":
    unittest.main()
