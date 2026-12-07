
BOT_NAME = "Trading Signal Bot"

# Forex markets
FOREX_MARKETS = [
    "EURUSD",
    "GBPUSD",
    "USDJPY",
]

# Volatility indices
VOLATILITY_MARKETS = [
    "Volatility 10 Index",
    "Volatility 25 Index",
    "Volatility 50 Index",
    "Volatility 75 Index",
    "Volatility 100 Index",
    "Volatility 10 (1s) Index",
    "Volatility 25 (1s) Index",
    "Volatility 50 (1s) Index",
    "Volatility 75 (1s) Index",
    "Volatility 100 (1s) Index",
]

# Other synthetic indices
SYNTHETIC_MARKETS = [
    "Crash 500",
    "Boom 500",
    "Step Index",
    "Range Break 100",
]

# Combined watchlist
MARKETS = FOREX_MARKETS + VOLATILITY_MARKETS + SYNTHETIC_MARKETS

# Analysis timeframes
TIMEFRAMES = [
    "5m",
    "15m",
    "1h",
    "4h",
]

TRADING_MODE = "SIGNALS_ONLY"
