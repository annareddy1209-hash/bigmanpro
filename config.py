
"""
BIGMAN Trading Intelligence System
Central Configuration

CoinDCX Futures market analysis and paper trading.
Spot market data is disabled.
Live orders remain disabled.
"""

APP_NAME = "BIGMAN"
APP_VERSION = "1.2.0"

# ==========================================
# TRADING SAFETY
# ==========================================

TRADING_MODE = "PAPER"
LIVE_ORDERS_ENABLED = False
PAPER_TRADING_ENABLED = True
ENABLE_LIVE_TRADING = False

# ==========================================
# MARKET DATA PROVIDER
# ==========================================

MARKET_DATA_PROVIDER = "COINDCX"
MARKET_TYPE = "FUTURES"

MARKET_DATA_API_KEY_REQUIRED = False
DYNAMIC_MARKET_DISCOVERY = True

# Discover active CoinDCX Futures instruments.
FUTURES_MARGIN_CURRENCIES = ["USDT", "INR"]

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

# 15min is aggregated from 5min candles.
# 4h is aggregated from 1h candles.
AGGREGATED_INTERVALS = {
    "15min": "5min",
    "4h": "1h",
}

# ==========================================
# DEFAULT CHART SETTINGS
# ==========================================

DEFAULT_INTERVAL = "15min"
DEFAULT_CANDLE_LIMIT = 200

# Instruments are discovered dynamically.
# Examples when active on CoinDCX Futures:
# Gold (XAU), Ethereum (ETH), Bitcoin (BTC).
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
