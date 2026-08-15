"""
Data Source Module

Handles all data fetching for the Stock Portfolio Tracker.
Currently uses mock data for reliability.
In production, swap this for real yfinance or API calls.

Design: Easy to extend and replace with live data source.
"""

import pandas as pd
from datetime import datetime, timedelta
import numpy as np


class DataSource:
    """
    Data source for stock prices.

    In production, this can be swapped with:
    - yfinance for live Yahoo Finance data
    - API client for broker data
    - Database connection

    Interface stays the same, implementation changes.
    """

    # Mock stock data - realistic prices
    MOCK_PRICES = {
        'AAPL': 150.00,
        'MSFT': 330.00,
        'GOOGL': 140.00,
        'TSLA': 250.00,
        'AMZN': 175.00,
        'META': 320.00,
        'NVDA': 870.00,
        'JPM': 160.00,
    }

    # Stock volatility for generating realistic historical data
    STOCK_VOLATILITY = {
        'AAPL': 0.02,
        'MSFT': 0.018,
        'GOOGL': 0.022,
        'TSLA': 0.035,
        'AMZN': 0.021,
        'META': 0.025,
        'NVDA': 0.03,
        'JPM': 0.015,
    }

    def __init__(self):
        """Initialize data source."""
        self.last_fetch = None

    def get_stock_price(self, ticker):
        """
        Get current stock price for a ticker.

        Args:
            ticker (str): Stock ticker symbol (e.g., 'AAPL')

        Returns:
            float: Current price, or None if ticker not found
        """
        ticker = ticker.upper()
        return self.MOCK_PRICES.get(ticker)

    def get_history(self, ticker, period='1y'):
        """
        Get historical price data for a ticker.

        Args:
            ticker (str): Stock ticker symbol
            period (str): Time period ('1mo', '3mo', '6mo', '1y', '2y', '5y')

        Returns:
            pd.DataFrame: DataFrame with Date index and OHLCV columns
        """
        ticker = ticker.upper()

        # Map period to number of days
        period_map = {
            '1mo': 30,
            '3mo': 90,
            '6mo': 180,
            '1y': 252,  # Trading days
            '2y': 504,
            '5y': 1260,
        }

        days = period_map.get(period, 252)

        # Generate realistic historical data
        return self._generate_historical_data(ticker, days, period)

    def _generate_historical_data(self, ticker, days, period):
        """
        Generate realistic historical price data using a random walk.

        The walk is anchored so the most recent day always equals the
        current mock price (so Dashboard and Analytics stay consistent),
        and seeded per ticker/period/day so the chart doesn't reshuffle
        itself on every Streamlit rerun.

        Args:
            ticker (str): Stock ticker
            days (int): Number of days of history
            period (str): Requested period, used as part of the seed

        Returns:
            pd.DataFrame: Historical OHLCV data
        """
        current_price = self.MOCK_PRICES.get(ticker, 100)
        volatility = self.STOCK_VOLATILITY.get(ticker, 0.02)

        # Create dates
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        dates = pd.date_range(start=start_date, end=end_date, freq='D')
        n = len(dates)

        seed = abs(hash((ticker, period, end_date.date()))) % (2 ** 32)
        rng = np.random.RandomState(seed)

        # Walk backward from today's price so the series always ends at current_price
        daily_returns = rng.normal(0, volatility, n - 1)
        closes = [0.0] * n
        closes[-1] = current_price
        for i in range(n - 2, -1, -1):
            closes[i] = closes[i + 1] / (1 + daily_returns[i])

        # Create OHLCV data
        data = []
        for i, date in enumerate(dates):
            close = closes[i]
            open_price = close * (1 + rng.normal(0, volatility / 2))
            high = max(close, open_price) * (1 + abs(rng.normal(0, volatility / 3)))
            low = min(close, open_price) * (1 - abs(rng.normal(0, volatility / 3)))
            volume = rng.randint(1000000, 100000000)

            data.append({
                'Date': date,
                'Open': open_price,
                'High': high,
                'Low': low,
                'Close': close,
                'Volume': volume,
            })

        df = pd.DataFrame(data)
        df.set_index('Date', inplace=True)

        return df

    def validate_ticker(self, ticker):
        """
        Check if ticker is supported.

        Args:
            ticker (str): Stock ticker symbol

        Returns:
            bool: True if ticker is available
        """
        return ticker.upper() in self.MOCK_PRICES

    def get_supported_tickers(self):
        """
        Get list of supported tickers.

        Returns:
            list: Available ticker symbols
        """
        return list(self.MOCK_PRICES.keys())
