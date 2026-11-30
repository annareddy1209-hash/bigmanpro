
import unittest
import pandas as pd

from engines.inducement import (
    detect_inducement,
    validate_data,
)


def valid_candles():
    return pd.DataFrame({
        "open": [105, 103, 102],
        "high": [108, 106, 105],
        "low": [102, 99, 101],
        "close": [106, 104, 103],
    })


class TestInducementEngine(unittest.TestCase):

    def test_bullish_wick_only_break(self):
        result = detect_inducement(
            valid_candles(),
            bos_index=0,
            inducement_level=100,
            direction="BULLISH",
        )

        self.assertTrue(result["detected"])
        self.assertEqual(result["direction"], "BULLISH")
        self.assertEqual(result["inducement_index"], 1)
        self.assertEqual(result["break_type"], "BELOW")

    def test_bearish_wick_only_break(self):
        data = pd.DataFrame({
            "open": [100, 103, 102],
            "high": [102, 111, 106],
            "low": [98, 101, 99],
            "close": [101, 105, 103],
        })

        result = detect_inducement(
            data,
            bos_index=0,
            inducement_level=110,
            direction="BEARISH",
        )

        self.assertTrue(result["detected"])
        self.assertEqual(result["direction"], "BEARISH")
        self.assertEqual(result["inducement_index"], 1)
        self.assertEqual(result["break_type"], "ABOVE")

    def test_first_qualifying_break_is_selected(self):
        data = pd.DataFrame({
            "open": [105, 104, 103, 102],
            "high": [108, 107, 106, 105],
            "low": [102, 99, 98, 97],
            "close": [106, 103, 102, 101],
        })

        result = detect_inducement(
            data,
            bos_index=0,
            inducement_level=100,
            direction="BULLISH",
        )

        self.assertEqual(result["inducement_index"], 1)

    def test_no_break_after_bos(self):
        data = pd.DataFrame({
            "open": [105, 104, 103],
            "high": [108, 107, 106],
            "low": [102, 101, 100],
            "close": [106, 103, 102],
        })

        result = detect_inducement(
            data,
            bos_index=0,
            inducement_level=99,
            direction="BULLISH",
        )

        self.assertFalse(result["detected"])
        self.assertIsNone(result["inducement_index"])

    def test_break_before_bos_is_ignored(self):
        data = pd.DataFrame({
            "open": [105, 104, 103],
            "high": [108, 107, 106],
            "low": [98, 101, 102],
            "close": [103, 105, 104],
        })

        result = detect_inducement(
            data,
            bos_index=1,
            inducement_level=100,
            direction="BULLISH",
        )

        self.assertFalse(result["detected"])

    def test_invalid_direction(self):
        with self.assertRaises(ValueError):
            detect_inducement(
                valid_candles(),
                bos_index=0,
                inducement_level=98,
                direction="SIDEWAYS",
            )

    def test_non_string_direction(self):
        with self.assertRaises(ValueError):
            detect_inducement(
                valid_candles(),
                bos_index=0,
                inducement_level=98,
                direction=None,
            )

    def test_invalid_bos_index(self):
        with self.assertRaises(ValueError):
            detect_inducement(
                valid_candles(),
                bos_index=5,
                inducement_level=98,
                direction="BULLISH",
            )

    def test_fractional_bos_index(self):
        with self.assertRaises(ValueError):
            detect_inducement(
                valid_candles(),
                bos_index=1.5,
                inducement_level=98,
                direction="BULLISH",
            )

    def test_boolean_bos_index(self):
        with self.assertRaises(ValueError):
            detect_inducement(
                valid_candles(),
                bos_index=True,
                inducement_level=98,
                direction="BULLISH",
            )

    def test_nan_bos_index(self):
        with self.assertRaises(ValueError):
            detect_inducement(
                valid_candles(),
                bos_index=float("nan"),
                inducement_level=98,
                direction="BULLISH",
            )

    def test_infinite_bos_index(self):
        with self.assertRaises(ValueError):
            detect_inducement(
                valid_candles(),
                bos_index=float("inf"),
                inducement_level=98,
                direction="BULLISH",
            )

    def test_invalid_candle_structure(self):
        data = pd.DataFrame({
            "open": [100],
            "high": [90],
            "low": [95],
            "close": [102],
        })

        with self.assertRaises(ValueError):
            validate_data(data)

    def test_nan_ohlc_rejected(self):
        data = valid_candles()
        data.loc[1, "close"] = float("nan")

        with self.assertRaises(ValueError):
            validate_data(data)

    def test_infinite_ohlc_rejected(self):
        data = valid_candles()
        data.loc[1, "high"] = float("inf")

        with self.assertRaises(ValueError):
            validate_data(data)

    def test_negative_infinite_ohlc_rejected(self):
        data = valid_candles()
        data.loc[1, "low"] = float("-inf")

        with self.assertRaises(ValueError):
            validate_data(data)

    def test_nan_inducement_level_rejected(self):
        with self.assertRaises(ValueError):
            detect_inducement(
                valid_candles(),
                bos_index=0,
                inducement_level=float("nan"),
                direction="BULLISH",
            )

    def test_infinite_inducement_level_rejected(self):
        with self.assertRaises(ValueError):
            detect_inducement(
                valid_candles(),
                bos_index=0,
                inducement_level=float("inf"),
                direction="BULLISH",
            )

    def test_negative_infinite_inducement_level_rejected(self):
        with self.assertRaises(ValueError):
            detect_inducement(
                valid_candles(),
                bos_index=0,
                inducement_level=float("-inf"),
                direction="BULLISH",
            )

    def test_boolean_inducement_level_rejected(self):
        with self.assertRaises(ValueError):
            detect_inducement(
                valid_candles(),
                bos_index=0,
                inducement_level=True,
                direction="BULLISH",
            )

    def test_non_numeric_inducement_level_rejected(self):
        with self.assertRaises(ValueError):
            detect_inducement(
                valid_candles(),
                bos_index=0,
                inducement_level="invalid",
                direction="BULLISH",
            )


if __name__ == "__main__":
    unittest.main()
