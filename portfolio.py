"""
Portfolio Module

Handles all portfolio calculations and logic.
Pure business logic - no UI, no data fetching.

Can be unit tested independently from data source and UI.
"""

import pandas as pd
from typing import Dict, List, Optional


class Portfolio:
    """
    Portfolio management and calculations.

    Responsibilities:
    - Track holdings
    - Calculate portfolio metrics
    - Compute performance
    - Handle portfolio operations

    Dependencies:
    - DataSource for stock prices (injected)
    """

    def __init__(self, data_source):
        """
        Initialize portfolio.

        Args:
            data_source: DataSource instance for fetching prices
        """
        self.data_source = data_source
        self.holdings = pd.DataFrame(
            columns=['Stockcode', 'Qty', 'Purchase_Price', 'Current_Price', 'Total_Value']
        )
        self.last_load_errors: List[str] = []

    def add_stock(self, ticker: str, qty: int, purchase_price: Optional[float] = None):
        """
        Add or update a stock in the portfolio.

        Args:
            ticker (str): Stock ticker symbol
            qty (int): Quantity to add
            purchase_price (float, optional): Historical purchase price

        Returns:
            bool: True if successful, False if ticker not found
        """
        ticker = ticker.upper()

        # Validate ticker
        if not self.data_source.validate_ticker(ticker):
            return False

        # Get current price
        current_price = self.data_source.get_stock_price(ticker)
        if current_price is None:
            return False

        # Use purchase price or current price
        if purchase_price is None:
            purchase_price = current_price

        # Check if stock already exists
        if ticker in self.holdings['Stockcode'].values:
            # Update existing
            idx = self.holdings[self.holdings['Stockcode'] == ticker].index[0]
            self.holdings.loc[idx, 'Qty'] += qty
        else:
            # Add new
            new_row = pd.DataFrame({
                'Stockcode': [ticker],
                'Qty': [qty],
                'Purchase_Price': [purchase_price],
                'Current_Price': [current_price],
                'Total_Value': [current_price * qty],
            })
            self.holdings = pd.concat([self.holdings, new_row], ignore_index=True)

        return True

    def remove_stock(self, ticker: str):
        """
        Remove a stock from portfolio.

        Args:
            ticker (str): Stock ticker symbol

        Returns:
            bool: True if removed, False if not found
        """
        ticker = ticker.upper()
        before_len = len(self.holdings)
        self.holdings = self.holdings[self.holdings['Stockcode'] != ticker]
        return len(self.holdings) < before_len

    def update_prices(self):
        """
        Update current prices for all holdings.
        """
        for idx, row in self.holdings.iterrows():
            ticker = row['Stockcode']
            current_price = self.data_source.get_stock_price(ticker)
            if current_price:
                self.holdings.loc[idx, 'Current_Price'] = current_price
                self.holdings.loc[idx, 'Total_Value'] = current_price * row['Qty']

    def get_summary(self) -> Dict:
        """
        Get portfolio summary metrics.

        Returns:
            dict: Summary with total value, gains/losses, etc.
        """
        if self.holdings.empty:
            return {
                'Total_Value': 0,
                'Total_Invested': 0,
                'Total_Gain_Loss': 0,
                'Return_Percent': 0,
                'Holdings_Count': 0,
            }

        total_value = self.holdings['Total_Value'].sum()
        total_invested = (self.holdings['Purchase_Price'] * self.holdings['Qty']).sum()
        total_gain_loss = total_value - total_invested

        return_percent = 0
        if total_invested > 0:
            return_percent = (total_gain_loss / total_invested) * 100

        return {
            'Total_Value': total_value,
            'Total_Invested': total_invested,
            'Total_Gain_Loss': total_gain_loss,
            'Return_Percent': return_percent,
            'Holdings_Count': len(self.holdings),
        }

    def get_performance(self, ticker: str, period: str = '1y') -> Optional[Dict]:
        """
        Get performance metrics for a specific stock.

        Args:
            ticker (str): Stock ticker
            period (str): Time period

        Returns:
            dict: Performance data or None if not found
        """
        ticker = ticker.upper()

        # Check if stock in portfolio
        if ticker not in self.holdings['Stockcode'].values:
            return None

        # Get historical data
        hist = self.data_source.get_history(ticker, period)
        if hist is None or hist.empty:
            return None

        # Calculate performance
        start_price = hist['Close'].iloc[0]
        end_price = hist['Close'].iloc[-1]
        return_pct = ((end_price - start_price) / start_price) * 100

        # Portfolio contribution
        qty = self.holdings[self.holdings['Stockcode'] == ticker]['Qty'].iloc[0]
        portfolio_gain = (end_price - start_price) * qty

        return {
            'Ticker': ticker,
            'Start_Price': start_price,
            'End_Price': end_price,
            'Return_Percent': return_pct,
            'Portfolio_Gain': portfolio_gain,
            'History': hist,
        }

    def get_holdings_dataframe(self) -> pd.DataFrame:
        """
        Get holdings as DataFrame.

        Returns:
            pd.DataFrame: Current holdings
        """
        if self.holdings.empty:
            return self.holdings

        # Add percentage of portfolio
        df = self.holdings.copy()
        total = df['Total_Value'].sum()
        if total > 0:
            df['Percent_of_Portfolio'] = (df['Total_Value'] / total) * 100
        else:
            df['Percent_of_Portfolio'] = 0

        return df

    def load_from_file(self, df: pd.DataFrame) -> bool:
        """
        Load portfolio from DataFrame (CSV/Excel upload).

        Validates every row before touching existing holdings, so a single
        unsupported ticker can't leave the portfolio partially loaded.
        Check `last_load_errors` after a False return for details.

        Args:
            df (pd.DataFrame): DataFrame with Stockcode and Qty columns

        Returns:
            bool: True if successful
        """
        self.last_load_errors = []

        if 'Stockcode' not in df.columns or 'Qty' not in df.columns:
            self.last_load_errors = ["File must contain 'Stockcode' and 'Qty' columns"]
            return False

        # Validate all tickers first so we never partially mutate state
        rows = []
        invalid_tickers = []
        for _, row in df.iterrows():
            ticker = str(row['Stockcode']).upper()
            qty = int(row['Qty'])
            if self.data_source.validate_ticker(ticker):
                rows.append((ticker, qty))
            else:
                invalid_tickers.append(ticker)

        if invalid_tickers:
            self.last_load_errors = invalid_tickers
            return False

        # All tickers valid - safe to replace holdings
        self.holdings = pd.DataFrame(
            columns=['Stockcode', 'Qty', 'Purchase_Price', 'Current_Price', 'Total_Value']
        )
        for ticker, qty in rows:
            self.add_stock(ticker, qty)

        return True

    def is_empty(self) -> bool:
        """Check if portfolio is empty."""
        return self.holdings.empty
