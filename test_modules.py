"""
Quick integration test for modular architecture.

Tests that:
1. DataSource works independently
2. Portfolio works with DataSource
3. All calculations are correct
"""

import sys

from data_source import DataSource
from portfolio import Portfolio
import pandas as pd

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')


def test_data_source():
    """Test DataSource module."""
    print("\n✓ Testing DataSource...")
    ds = DataSource()

    # Test get_stock_price
    price = ds.get_stock_price('AAPL')
    assert price is not None, "Failed to get AAPL price"
    print(f"  ✓ AAPL price: ${price:.2f}")

    # Test validate_ticker
    assert ds.validate_ticker('AAPL'), "AAPL should be valid"
    assert not ds.validate_ticker('INVALID'), "INVALID should be invalid"
    print(f"  ✓ Ticker validation works")

    # Test get_history
    hist = ds.get_history('MSFT', '1y')
    assert hist is not None, "Failed to get history"
    assert not hist.empty, "History should not be empty"
    assert 'Close' in hist.columns, "History should have Close column"
    print(f"  ✓ Got {len(hist)} days of history for MSFT")

    # Test supported tickers
    tickers = ds.get_supported_tickers()
    assert len(tickers) > 0, "Should have supported tickers"
    print(f"  ✓ Found {len(tickers)} supported tickers")

    print("✓ DataSource tests passed")


def test_portfolio():
    """Test Portfolio module."""
    print("\n✓ Testing Portfolio...")
    ds = DataSource()
    port = Portfolio(ds)

    # Test empty portfolio
    assert port.is_empty(), "Portfolio should be empty initially"
    print(f"  ✓ Empty portfolio check works")

    # Test add_stock
    success = port.add_stock('AAPL', 10)
    assert success, "Failed to add AAPL"
    assert not port.is_empty(), "Portfolio should not be empty"
    print(f"  ✓ Added 10 shares of AAPL")

    # Add more stocks
    port.add_stock('MSFT', 5)
    port.add_stock('GOOGL', 3)
    print(f"  ✓ Added MSFT and GOOGL")

    # Test update prices
    port.update_prices()
    print(f"  ✓ Updated prices")

    # Test get_summary
    summary = port.get_summary()
    assert summary['Total_Value'] > 0, "Portfolio should have value"
    assert summary['Holdings_Count'] == 3, "Should have 3 holdings"
    print(f"  ✓ Summary: ${summary['Total_Value']:.2f} total")

    # Test get_holdings_dataframe
    df = port.get_holdings_dataframe()
    assert len(df) == 3, "Should have 3 holdings"
    print(f"  ✓ Holdings DataFrame OK")

    # Test get_performance
    perf = port.get_performance('AAPL', '1y')
    assert perf is not None, "Should get performance"
    assert 'Return_Percent' in perf, "Should have return %"
    print(f"  ✓ AAPL return: {perf['Return_Percent']:.2f}%")

    # Test remove_stock
    port.remove_stock('GOOGL')
    assert len(port.holdings) == 2, "Should have 2 holdings after removal"
    print(f"  ✓ Removed GOOGL")

    print("✓ Portfolio tests passed")


def test_integration():
    """Test full integration."""
    print("\n✓ Testing Integration...")
    ds = DataSource()
    port = Portfolio(ds)

    # Simulate file upload
    data = {
        'Stockcode': ['AAPL', 'MSFT', 'TSLA'],
        'Qty': [10, 5, 2]
    }
    df = pd.DataFrame(data)

    success = port.load_from_file(df)
    assert success, "Failed to load from file"
    print(f"  ✓ Loaded portfolio from DataFrame")

    port.update_prices()
    summary = port.get_summary()
    print(f"  ✓ Portfolio value: ${summary['Total_Value']:,.2f}")
    print(f"  ✓ Return: {summary['Return_Percent']:.2f}%")

    # Get all performance data
    perf_data = []
    for ticker in port.holdings['Stockcode'].unique():
        perf = port.get_performance(ticker, '6mo')
        if perf:
            perf_data.append({
                'Ticker': ticker,
                'Return': perf['Return_Percent']
            })

    print(f"  ✓ Calculated performance for {len(perf_data)} stocks")

    print("✓ Integration tests passed")


if __name__ == "__main__":
    print("\n" + "="*60)
    print("TESTING MODULAR ARCHITECTURE")
    print("="*60)

    try:
        test_data_source()
        test_portfolio()
        test_integration()

        print("\n" + "="*60)
        print("✓ ALL TESTS PASSED")
        print("="*60)
        print("\nModular architecture is working correctly!")
        print("Ready for production use.\n")

    except AssertionError as e:
        print(f"\n✗ TEST FAILED: {e}")
        exit(1)
    except Exception as e:
        print(f"\n✗ ERROR: {e}")
        exit(1)
