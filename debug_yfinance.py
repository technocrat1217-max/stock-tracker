"""
Debug script to test yfinance API calls
"""

import yfinance as yf
import pandas as pd
from datetime import datetime

print("=" * 60)
print("🔍 DEBUGGING YFINANCE API")
print("=" * 60)

# Test 1: Basic ticker info
print("\n1️⃣ Testing basic ticker info...")
try:
    ticker = yf.Ticker("AAPL")
    print(f"   ✅ Ticker object created: {ticker}")
    print(f"   Info available: {ticker.info is not None}")
except Exception as e:
    print(f"   ❌ Error: {type(e).__name__}: {e}")

# Test 2: History data
print("\n2️⃣ Testing history data (1 day)...")
try:
    ticker = yf.Ticker("AAPL")
    hist = ticker.history(period="1d")
    print(f"   Data shape: {hist.shape}")
    print(f"   Columns: {list(hist.columns)}")
    print(f"   Data:\n{hist}")
    if not hist.empty:
        print(f"   ✅ Got data! Latest close: ${hist['Close'].iloc[-1]:.2f}")
    else:
        print(f"   ❌ Data is empty")
except Exception as e:
    print(f"   ❌ Error: {type(e).__name__}: {e}")

# Test 3: 1 year history
print("\n3️⃣ Testing history data (1 year)...")
try:
    ticker = yf.Ticker("AAPL")
    hist = ticker.history(period="1y")
    print(f"   Data shape: {hist.shape}")
    print(f"   First date: {hist.index[0]}")
    print(f"   Last date: {hist.index[-1]}")
    if not hist.empty:
        print(f"   ✅ Got data! Latest close: ${hist['Close'].iloc[-1]:.2f}")
    else:
        print(f"   ❌ Data is empty")
except Exception as e:
    print(f"   ❌ Error: {type(e).__name__}: {e}")

# Test 4: Multiple tickers
print("\n4️⃣ Testing multiple tickers...")
for ticker_sym in ["AAPL", "MSFT", "GOOGL"]:
    try:
        ticker = yf.Ticker(ticker_sym)
        hist = ticker.history(period="1d")
        if not hist.empty:
            price = hist['Close'].iloc[-1]
            print(f"   ✅ {ticker_sym}: ${price:.2f}")
        else:
            print(f"   ⚠️  {ticker_sym}: No data returned")
    except Exception as e:
        print(f"   ❌ {ticker_sym}: {type(e).__name__}")

print("\n" + "=" * 60)
print("Debugging complete!")
print("=" * 60)
