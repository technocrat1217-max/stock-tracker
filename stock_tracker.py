import streamlit as st
import pandas as pd
import yfinance as yf
from datetime import datetime, timedelta
import plotly.graph_objects as go
import plotly.express as px
from io import StringIO
import numpy as np

# Page configuration
st.set_page_config(
    page_title="Stock Portfolio Tracker",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Title and description
st.title("📈 Stock Portfolio Tracker")
st.markdown("Track your stock portfolio with real-time prices from Yahoo Finance")

# Initialize session state
if 'portfolio' not in st.session_state:
    st.session_state.portfolio = pd.DataFrame(columns=['Stockcode', 'Qty', 'Current Price', 'Total Value', 'Purchase Price'])

# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

@st.cache_data
def fetch_stock_price(ticker, period='1y'):
    """Fetch stock price from Yahoo Finance with retry logic"""
    import time

    # Retry logic - try up to 3 times
    for attempt in range(3):
        try:
            stock = yf.Ticker(ticker)
            hist = stock.history(period=period, timeout=10)

            # Check if data was actually returned
            if hist is None or hist.empty or 'Close' not in hist.columns:
                if attempt < 2:
                    time.sleep(2)  # Wait before retry
                    continue
                return None, None

            current_price = hist['Close'].iloc[-1]
            return current_price, hist

        except Exception as e:
            # On last attempt, give up
            if attempt == 2:
                return None, None
            # Wait before retrying
            time.sleep(2)

    return None, None

def validate_tickers(tickers):
    """Test one ticker first. If it fails, abort gracefully"""
    if not tickers:
        return False

    # Test first ticker
    test_ticker = tickers[0]
    price, hist = fetch_stock_price(test_ticker)

    if price is None:
        st.warning(f"""
        ⚠️ **Unable to fetch live data**

        Tested ticker: `{test_ticker}`

        **Possible causes:**
        - Yahoo Finance API temporarily unavailable
        - Network connectivity issue
        - Invalid ticker symbol (check spelling)

        **Try:**
        1. Wait 30 seconds and refresh the page
        2. Check ticker on Yahoo Finance
        3. Use demo mode: `streamlit run stock_tracker_demo.py`
        """)
        return False

    st.success(f"✅ Data connection OK (tested {test_ticker})")
    return True

def process_portfolio_file(uploaded_file):
    """Process uploaded CSV or Excel file"""
    try:
        if uploaded_file.name.endswith('.csv'):
            df = pd.read_csv(uploaded_file)
        else:
            df = pd.read_excel(uploaded_file)

        # Validate columns
        required_cols = ['Stockcode', 'Qty']
        if not all(col in df.columns for col in required_cols):
            st.error(f"File must contain columns: {required_cols}")
            return None

        return df[['Stockcode', 'Qty']]
    except Exception as e:
        st.error(f"Error processing file: {e}")
        return None

def get_portfolio_summary(portfolio_df):
    """Calculate portfolio summary metrics"""
    if portfolio_df.empty:
        return None

    total_value = portfolio_df['Total Value'].sum()
    total_invested = portfolio_df['Purchase Price'].sum() if 'Purchase Price' in portfolio_df.columns else 0

    metrics = {
        'Total Portfolio Value': total_value,
        'Total Invested': total_invested,
        'Total Gain/Loss': total_value - total_invested,
        'Number of Holdings': len(portfolio_df),
        'Portfolio Return %': ((total_value - total_invested) / total_invested * 100) if total_invested > 0 else 0
    }
    return metrics

# ============================================================================
# TAB 1: PORTFOLIO INPUT & MANAGEMENT
# ============================================================================

tab1, tab2, tab3 = st.tabs(["📤 Upload Portfolio", "📊 Portfolio & Dashboard", "📈 Analytics"])

with tab1:
    st.header("Upload Your Portfolio")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Option 1: Upload File")
        uploaded_file = st.file_uploader(
            "Upload CSV or Excel file with Stockcode and Qty columns",
            type=['csv', 'xlsx']
        )

        if uploaded_file:
            portfolio_data = process_portfolio_file(uploaded_file)
            if portfolio_data is not None:
                st.success("✅ File uploaded successfully!")

                # Validate connection with first stock
                if not validate_tickers(portfolio_data['Stockcode'].tolist()):
                    st.stop()  # Abort gracefully

                # Fetch prices for all stocks
                with st.spinner("Fetching stock prices..."):
                    for idx, row in portfolio_data.iterrows():
                        ticker = row['Stockcode']
                        qty = row['Qty']

                        current_price, _ = fetch_stock_price(ticker)
                        if current_price:
                            portfolio_data.loc[idx, 'Current Price'] = current_price
                            portfolio_data.loc[idx, 'Total Value'] = current_price * qty
                            portfolio_data.loc[idx, 'Purchase Price'] = current_price * qty

                st.session_state.portfolio = portfolio_data
                st.dataframe(st.session_state.portfolio, use_container_width=True)

                # Download template button
                csv = portfolio_data.to_csv(index=False)
                st.download_button(
                    label="📥 Download Updated Portfolio",
                    data=csv,
                    file_name=f"portfolio_{datetime.now().strftime('%Y%m%d')}.csv",
                    mime="text/csv"
                )

    with col2:
        st.subheader("Option 2: Manual Entry")

        with st.form("stock_form"):
            stock_code = st.text_input("Stock Code (e.g., AAPL, GOOGL)", placeholder="AAPL")
            quantity = st.number_input("Quantity", min_value=1, step=1)

            submit = st.form_submit_button("Add Stock", use_container_width=True)

            if submit and stock_code:
                current_price, _ = fetch_stock_price(stock_code.upper())
                if current_price is None:
                    st.error(f"❌ Could not fetch price for {stock_code}. Check ticker symbol.")
                else:
                    new_row = pd.DataFrame({
                        'Stockcode': [stock_code.upper()],
                        'Qty': [quantity],
                        'Current Price': [current_price],
                        'Total Value': [current_price * quantity],
                        'Purchase Price': [current_price * quantity]
                    })
                    st.session_state.portfolio = pd.concat(
                        [st.session_state.portfolio, new_row],
                        ignore_index=True
                    )
                    st.success(f"✅ Added {quantity} shares of {stock_code} @ ${current_price:.2f}")

        # Display current portfolio
        if not st.session_state.portfolio.empty:
            st.subheader("Current Portfolio")
            st.dataframe(
                st.session_state.portfolio[['Stockcode', 'Qty', 'Current Price', 'Total Value']],
                use_container_width=True
            )

# ============================================================================
# TAB 2: PORTFOLIO & DASHBOARD
# ============================================================================

with tab2:
    if st.session_state.portfolio.empty:
        st.info("📌 Please upload a portfolio file or add stocks in Tab 1")
    else:
        st.header("Portfolio Summary & Dashboard")

        # Metrics row
        portfolio_df = st.session_state.portfolio.copy()
        metrics = get_portfolio_summary(portfolio_df)

        col1, col2, col3, col4, col5 = st.columns(5)

        with col1:
            st.metric("Portfolio Value", f"${metrics['Total Portfolio Value']:,.2f}")
        with col2:
            st.metric("Invested", f"${metrics['Total Invested']:,.2f}")
        with col3:
            gain_loss = metrics['Total Gain/Loss']
            st.metric(
                "Gain/Loss",
                f"${gain_loss:,.2f}",
                delta=f"{metrics['Portfolio Return %']:.2f}%",
                delta_color="off" if gain_loss < 0 else "normal"
            )
        with col4:
            st.metric("Holdings", metrics['Number of Holdings'])
        with col5:
            st.metric("Updated", datetime.now().strftime("%b %d, %Y"))

        st.divider()

        # Portfolio table
        st.subheader("Holdings Detail")
        display_df = portfolio_df[['Stockcode', 'Qty', 'Current Price', 'Total Value']].copy()
        display_df['% of Portfolio'] = (display_df['Total Value'] / display_df['Total Value'].sum() * 100).round(2)

        st.dataframe(display_df, use_container_width=True)

        st.divider()

        # Charts
        col1, col2 = st.columns(2)

        with col1:
            # Portfolio allocation pie chart
            fig_pie = px.pie(
                portfolio_df,
                values='Total Value',
                names='Stockcode',
                title='Portfolio Allocation by Value',
                hole=0.4
            )
            st.plotly_chart(fig_pie, use_container_width=True)

        with col2:
            # Quantity distribution bar chart
            fig_bar = px.bar(
                portfolio_df,
                x='Stockcode',
                y='Qty',
                title='Quantity per Stock',
                labels={'Qty': 'Number of Shares'}
            )
            st.plotly_chart(fig_bar, use_container_width=True)

# ============================================================================
# TAB 3: ANALYTICS
# ============================================================================

with tab3:
    if st.session_state.portfolio.empty:
        st.info("📌 Please upload a portfolio file or add stocks in Tab 1")
    else:
        st.header("Portfolio Analytics & Performance")

        portfolio_df = st.session_state.portfolio.copy()

        # Time period selector
        period = st.selectbox(
            "Select Time Period",
            ['1mo', '3mo', '6mo', '1y', '2y', '5y'],
            index=3
        )

        st.subheader("Historical Price Performance")

        # Fetch historical data for all stocks
        with st.spinner("Loading historical data..."):
            all_data = []

            for ticker in portfolio_df['Stockcode'].unique():
                price, hist = fetch_stock_price(ticker, period=period)
                if hist is not None:
                    hist['Ticker'] = ticker
                    all_data.append(hist)

            if all_data:
                combined_hist = pd.concat(all_data)
                combined_hist = combined_hist.reset_index()

                # Line chart of normalized prices
                fig_line = px.line(
                    combined_hist,
                    x='Date',
                    y='Close',
                    color='Ticker',
                    title='Stock Price Trends (Normalized)',
                    labels={'Close': 'Price ($)', 'Date': 'Date'}
                )
                st.plotly_chart(fig_line, use_container_width=True)

                # Performance summary
                st.subheader("Performance Summary")
                perf_data = []

                for ticker in portfolio_df['Stockcode'].unique():
                    ticker_hist = combined_hist[combined_hist['Ticker'] == ticker]
                    if not ticker_hist.empty:
                        start_price = ticker_hist['Close'].iloc[0]
                        end_price = ticker_hist['Close'].iloc[-1]
                        return_pct = ((end_price - start_price) / start_price * 100)

                        qty = portfolio_df[portfolio_df['Stockcode'] == ticker]['Qty'].iloc[0]
                        portfolio_gain = (end_price - start_price) * qty

                        perf_data.append({
                            'Stock': ticker,
                            'Start Price': f"${start_price:.2f}",
                            'Current Price': f"${end_price:.2f}",
                            'Return %': f"{return_pct:.2f}%",
                            'Portfolio Contribution': f"${portfolio_gain:.2f}"
                        })

                perf_df = pd.DataFrame(perf_data)
                st.dataframe(perf_df, use_container_width=True)

# ============================================================================
# FOOTER
# ============================================================================

st.divider()
st.caption("📌 Data sourced from Yahoo Finance | Last updated: " + datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
