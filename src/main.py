from config import (
    BOT_NAME,
    MARKETS,
    TIMEFRAMES,
    TRADING_MODE
)

print("=" * 40)
print(BOT_NAME)
print("=" * 40)

print("\nTrading mode:", TRADING_MODE)

print("\nMarkets to monitor:")

for market in MARKETS:
    print("-", market)

print("\nTimeframes:", TIMEFRAMES)