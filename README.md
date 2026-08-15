# Stock Portfolio Tracker

A Streamlit application for tracking and analyzing stock portfolios, built with a
modular architecture (UI / business logic / data layer).

## Quick Start

**Windows:**
```bash
setup.bat
venv\Scripts\activate
streamlit run app.py
```

**Manual / other OS:**
```bash
python -m venv venv
venv\Scripts\activate      # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Features

- Upload CSV/Excel with stock codes and quantities
- Simulated, realistic market prices (mock data layer — see `data_source.py`;
  swap in a live API like yfinance without touching `app.py` or `portfolio.py`)
- Portfolio dashboard with metrics and charts
- Interactive performance analysis
- Historical price trends

## Supported Tickers

The mock data layer currently prices: AAPL, MSFT, GOOGL, TSLA, AMZN, META, NVDA, JPM.

## Input Format

Your CSV or Excel file should have:
```
Stockcode,Qty
AAPL,10
MSFT,5
GOOGL,2
```

## Files

- `app.py` - Main application (Streamlit UI)
- `portfolio.py` - Business logic (calculations, holdings)
- `data_source.py` - Data layer (mock prices, swappable for a live API)
- `stock_tracker.py` / `stock_tracker_demo.py` - Earlier single-file prototype,
  kept for reference (see `Week_1_Project_Submission.md` for the refactor story)
- `test_modules.py` - Integration tests for `portfolio.py` and `data_source.py`
- `setup.bat` - Windows helper: creates venv (if missing) and installs dependencies
- `sample_portfolio.csv` - Example data
- `requirements.txt` - Dependencies
