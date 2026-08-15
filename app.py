"""
Stock Portfolio Tracker - Main Application

Streamlit UI for portfolio management.
Uses modular architecture:
- data_source.py: Data fetching
- portfolio.py: Business logic
- app.py: User interface

This separation allows each module to be tested independently
and swapped with production versions later.
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime
from io import StringIO

from data_source import DataSource
from portfolio import Portfolio


# Page configuration
st.set_page_config(
    page_title="Stock Portfolio Tracker",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("📈 Stock Portfolio Tracker")
st.markdown("Track your stock portfolio with realistic market data")


# DataSource is stateless (just looks up mock prices) so it's safe to share
# across every visitor - cache_resource is process-wide, which is correct here.
@st.cache_resource
def get_data_source():
    """Shared, stateless price lookup service."""
    return DataSource()


data_source = get_data_source()

# Portfolio holds mutable, per-user holdings, so it must live in session_state
# (per browser session) rather than cache_resource (shared by every visitor) -
# otherwise every visitor to a deployed app would see the same portfolio.
if 'portfolio' not in st.session_state:
    st.session_state.portfolio = Portfolio(data_source)

portfolio = st.session_state.portfolio


# ============================================================================
# TAB 1: PORTFOLIO INPUT & MANAGEMENT
# ============================================================================

tab1, tab2, tab3 = st.tabs(["📤 Upload Portfolio", "📊 Dashboard", "📈 Analytics"])

with tab1:
    st.header("Upload Your Portfolio")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Option 1: Upload File")
        st.caption("CSV or Excel with Stockcode and Qty columns")

        uploaded_file = st.file_uploader(
            "Choose file",
            type=['csv', 'xlsx'],
            label_visibility="collapsed"
        )

        if uploaded_file:
            try:
                # Read file
                if uploaded_file.name.endswith('.csv'):
                    df = pd.read_csv(uploaded_file)
                else:
                    df = pd.read_excel(uploaded_file)

                # Load into portfolio
                if portfolio.load_from_file(df):
                    portfolio.update_prices()
                    st.success(f"✅ Loaded {len(portfolio.holdings)} stocks")

                    # Display table
                    display_df = portfolio.get_holdings_dataframe()[
                        ['Stockcode', 'Qty', 'Current_Price', 'Total_Value', 'Percent_of_Portfolio']
                    ].copy()
                    display_df.columns = ['Stock', 'Qty', 'Price', 'Value', '% Portfolio']
                    st.dataframe(display_df, use_container_width=True)

                    # Download button
                    csv = display_df.to_csv(index=False)
                    st.download_button(
                        label="📥 Download Portfolio",
                        data=csv,
                        file_name=f"portfolio_{datetime.now().strftime('%Y%m%d')}.csv",
                        mime="text/csv"
                    )
                elif portfolio.last_load_errors:
                    st.error(
                        f"❌ Unsupported ticker(s): {', '.join(portfolio.last_load_errors)}. "
                        f"Supported tickers: {', '.join(data_source.get_supported_tickers())}"
                    )
                else:
                    st.error("❌ Failed to load portfolio. Check file format.")

            except Exception as e:
                st.error(f"Error reading file: {e}")

    with col2:
        st.subheader("Option 2: Manual Entry")

        with st.form("stock_form"):
            ticker = st.text_input(
                "Stock Code",
                placeholder="AAPL",
                help="Enter ticker symbol"
            ).upper()

            qty = st.number_input(
                "Quantity",
                min_value=1,
                step=1,
                help="Number of shares"
            )

            submit = st.form_submit_button("Add Stock", use_container_width=True)

            if submit and ticker:
                if portfolio.add_stock(ticker, qty):
                    portfolio.update_prices()
                    st.success(f"✅ Added {qty} shares of {ticker}")
                else:
                    st.error(f"❌ Ticker '{ticker}' not found. Supported: {', '.join(data_source.get_supported_tickers())}")

        # Show current portfolio
        if not portfolio.is_empty():
            st.subheader("Current Portfolio")
            display_df = portfolio.get_holdings_dataframe()[
                ['Stockcode', 'Qty', 'Current_Price', 'Total_Value']
            ].copy()
            display_df.columns = ['Stock', 'Qty', 'Price', 'Value']
            st.dataframe(display_df, use_container_width=True)

            # Quick stats
            summary = portfolio.get_summary()
            col1, col2, col3 = st.columns(3)
            col1.metric("Total Value", f"${summary['Total_Value']:,.2f}")
            col2.metric("Invested", f"${summary['Total_Invested']:,.2f}")
            col3.metric("Gain/Loss", f"${summary['Total_Gain_Loss']:,.2f}")


# ============================================================================
# TAB 2: PORTFOLIO DASHBOARD
# ============================================================================

with tab2:
    if portfolio.is_empty():
        st.info("📌 Add stocks in Tab 1 to see dashboard")
    else:
        st.header("Portfolio Summary & Dashboard")

        # Update prices
        portfolio.update_prices()
        summary = portfolio.get_summary()

        # Metrics
        col1, col2, col3, col4, col5 = st.columns(5)

        with col1:
            st.metric("Portfolio Value", f"${summary['Total_Value']:,.2f}")
        with col2:
            st.metric("Invested", f"${summary['Total_Invested']:,.2f}")
        with col3:
            gain_loss = summary['Total_Gain_Loss']
            st.metric(
                "Gain/Loss",
                f"${gain_loss:,.2f}",
                delta=f"{summary['Return_Percent']:.2f}%",
            )
        with col4:
            st.metric("Holdings", summary['Holdings_Count'])
        with col5:
            st.metric("Updated", datetime.now().strftime("%b %d"))

        st.divider()

        # Holdings table
        st.subheader("Holdings Detail")
        display_df = portfolio.get_holdings_dataframe()[
            ['Stockcode', 'Qty', 'Current_Price', 'Total_Value', 'Percent_of_Portfolio']
        ].copy()
        display_df.columns = ['Stock', 'Qty', 'Price', 'Value', '% of Portfolio']
        st.dataframe(display_df, use_container_width=True, hide_index=True)

        st.divider()

        # Charts
        col1, col2 = st.columns(2)

        with col1:
            # Pie chart - allocation
            holdings_df = portfolio.get_holdings_dataframe()
            fig_pie = px.pie(
                holdings_df,
                values='Total_Value',
                names='Stockcode',
                title='Portfolio Allocation by Value',
                hole=0.4
            )
            st.plotly_chart(fig_pie, use_container_width=True)

        with col2:
            # Bar chart - quantity
            holdings_df = portfolio.get_holdings_dataframe()
            fig_bar = px.bar(
                holdings_df,
                x='Stockcode',
                y='Qty',
                title='Quantity per Stock',
                labels={'Qty': 'Shares', 'Stockcode': 'Stock'},
                color='Stockcode'
            )
            st.plotly_chart(fig_bar, use_container_width=True)


# ============================================================================
# TAB 3: ANALYTICS & PERFORMANCE
# ============================================================================

with tab3:
    if portfolio.is_empty():
        st.info("📌 Add stocks in Tab 1 to see analytics")
    else:
        st.header("Portfolio Analytics & Performance")

        # Period selector
        period = st.selectbox(
            "Select Time Period",
            ['1mo', '3mo', '6mo', '1y', '2y', '5y'],
            index=3
        )

        st.subheader("Historical Price Performance")

        # Get performance for all holdings
        all_history = []
        perf_data = []

        for ticker in portfolio.holdings['Stockcode'].unique():
            perf = portfolio.get_performance(ticker, period)
            if perf and perf['History'] is not None:
                # Add to history for chart
                hist = perf['History'].reset_index()
                hist['Ticker'] = ticker
                all_history.append(hist)

                # Add to performance table
                perf_data.append({
                    'Stock': ticker,
                    'Start Price': f"${perf['Start_Price']:.2f}",
                    'Current Price': f"${perf['End_Price']:.2f}",
                    'Return %': f"{perf['Return_Percent']:.2f}%",
                    'Portfolio Gain': f"${perf['Portfolio_Gain']:.2f}",
                })

        if all_history:
            # Price trends chart
            combined = pd.concat(all_history)
            fig_line = px.line(
                combined,
                x='Date',
                y='Close',
                color='Ticker',
                title=f'Stock Price Trends ({period})',
                labels={'Close': 'Price ($)', 'Date': 'Date'},
            )
            st.plotly_chart(fig_line, use_container_width=True)

            # Performance table
            st.subheader("Performance Summary")
            perf_df = pd.DataFrame(perf_data)
            st.dataframe(perf_df, use_container_width=True, hide_index=True)
        else:
            st.warning("⚠️ Unable to load historical data")


# ============================================================================
# FOOTER
# ============================================================================

st.divider()
st.caption(
    f"📊 Powered by modular architecture | "
    f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
)
