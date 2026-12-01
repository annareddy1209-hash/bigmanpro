
"""
BIGMAN Trading Intelligence System
Central Configuration

CoinDCX Spot market analysis and paper trading.
Live orders remain disabled.
"""

APP_NAME = "BIGMAN"
APP_VERSION = "1.1.0"

# ==========================================
# TRADING SAFETY
# ==========================================

TRADING_MODE = "PAPER"
LIVE_ORDERS_ENABLED = False
PAPER_TRADING_ENABLED = True

# ==========================================
# MARKET DATA PROVIDER
# ==========================================

MARKET_DATA_PROVIDER = "COINDCX"

# CoinDCX public market data does not require
# a Twelve Data API key.
MARKET_DATA_API_KEY_REQUIRED = False

# Markets are loaded dynamically from CoinDCX.
DYNAMIC_MARKET_DISCOVERY = True
MARKET_TYPE = "SPOT"

# ==========================================
# SUPPORTED TIMEFRAMES
# ==========================================

SUPPORTED_INTERVALS = [
    "1min",
    "5min",
    "15min",
    "1h",
    "4h",
    "1d",
]

# 5min is aggregated from 1min candles.
# 4h is aggregated from 1h candles.
AGGREGATED_INTERVALS = {
    "5min": "1min",
    "4h": "1h",
}

# ==========================================
# DEFAULT CHART SETTINGS
# ==========================================

DEFAULT_INTERVAL = "15min"
DEFAULT_CANDLE_LIMIT = 200

# No fixed default instrument.
# The user selects an active CoinDCX market.

DEFAULT_SYMBOL = None
SUPPORTED_SYMBOLS = {}
CRYPTO_SYMBOLS = []
OTHER_SYMBOLS = []

# ==========================================
# RISK MANAGEMENT
# ==========================================

DEFAULT_RISK_PERCENT = 1.0
MAX_RISK_PERCENT = 2.0

# ==========================================
# RISK / REWARD
# ==========================================

DEFAULT_RISK_REWARD = 2.0
MINIMUM_RISK_REWARD = 2.0

INTRADAY_RISK_REWARD = 2.0
SWING_RISK_REWARD = 3.0

# ==========================================
# STRATEGY SETTINGS
# ==========================================

MINIMUM_CONFLUENCE = 3

ENABLE_PRICE_ACTION = True
ENABLE_SMART_MONEY_CONCEPTS = True
ENABLE_MULTI_TIMEFRAME = True

# ==========================================
# MULTI-TIMEFRAME PRESETS
# ==========================================

INTRADAY_TIMEFRAMES = [
    "4h",
    "1h",
    "15min",
]

SWING_TIMEFRAMES = [
    "4h",
    "1h",
    "15min",
]

SCALPING_TIMEFRAMES = [
    "1h",
    "15min",
    "5min",
]

# ==========================================
# BACKTESTING
# ==========================================

BACKTESTING_ENABLED = True

# ==========================================
# PAPER TRADING
# ==========================================

PAPER_INITIAL_BALANCE = 10000.0

# ==========================================
# SAFETY REQUIREMENTS
# ==========================================

REQUIRE_STOP_LOSS = True
REQUIRE_TAKE_PROFIT = True

# Live execution is deliberately unavailable.
ENABLE_LIVE_TRADING = False
