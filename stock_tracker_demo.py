import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import plotly.express as px
import numpy as np

# Page configuration
st.set_page_config(
    page_title="Stock Portfolio Tracker",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("📈 Stock Portfolio Tracker (Demo Mode)")
st.markdown("Demo with mock data - no API calls needed")

# Initialize session state
if 'portfolio' not in st.session_state:
    st.session_state.portfolio = pd.DataFrame(columns=['Stockcode', 'Qty', 'Current Price', 'Total Value'])

# Mock data
MOCK_PRICES = {
    'AAPL': 225.50,
    'MSFT': 415.30,
    'GOOGL': 142.80,
    'TSLA': 245.60,
    'NVDA': 875.00
}

# ============================================================================
# TAB 1: PORTFOLIO INPUT
# ============================================================================

tab1, tab2, tab3 = st.tabs(["📤 Upload Portfolio", "📊 Portfolio & Dashboard", "📈 Analytics"])

with tab1:
    st.header("Upload Your Portfolio (Demo Mode)")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Option 1: Upload File")
        uploaded_file = st.file_uploader("Upload CSV with Stockcode and Qty", type=['csv'])

        if uploaded_file:
            try:
                df = pd.read_csv(uploaded_file)
                for idx, row in df.iterrows():
                    ticker = row['Stockcode'].upper()
                    qty = row['Qty']
                    price = MOCK_PRICES.get(ticker, 100.0)  # Default to $100 if not in mock data
                    df.loc[idx, 'Current Price'] = price
                    df.loc[idx, 'Total Value'] = price * qty

                st.session_state.portfolio = df
                st.success("✅ Portfolio loaded!")
                st.dataframe(df, use_container_width=True)
            except Exception as e:
                st.error(f"Error: {e}")

    with col2:
        st.subheader("Option 2: Manual Entry")
        with st.form("stock_form"):
            ticker = st.selectbox("Stock", list(MOCK_PRICES.keys()))
            qty = st.number_input("Quantity", min_value=1, step=1)
            submit = st.form_submit_button("Add Stock")

            if submit:
                price = MOCK_PRICES[ticker]
                new_row = pd.DataFrame({
                    'Stockcode': [ticker],
                    'Qty': [qty],
                    'Current Price': [price],
                    'Total Value': [price * qty]
                })
                st.session_state.portfolio = pd.concat([st.session_state.portfolio, new_row], ignore_index=True)
                st.success(f"✅ Added {qty} shares of {ticker} @ ${price}")

# ============================================================================
# TAB 2: DASHBOARD
# ============================================================================

with tab2:
    if st.session_state.portfolio.empty:
        st.info("📌 Add stocks in Tab 1")
    else:
        st.header("Portfolio Summary")

        portfolio_df = st.session_state.portfolio.copy()
        total_value = portfolio_df['Total Value'].sum()

        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Portfolio Value", f"${total_value:,.2f}")
        with col2:
            st.metric("Holdings", len(portfolio_df))
        with col3:
            st.metric("Updated", datetime.now().strftime("%b %d, %Y"))
        with col4:
            st.metric("Status", "✅ Demo Mode")

        st.divider()

        # Table
        st.subheader("Holdings")
        display_df = portfolio_df[['Stockcode', 'Qty', 'Current Price', 'Total Value']].copy()
        display_df['% of Portfolio'] = (display_df['Total Value'] / total_value * 100).round(2)
        st.dataframe(display_df, use_container_width=True)

        st.divider()

        # Charts
        col1, col2 = st.columns(2)

        with col1:
            fig_pie = px.pie(
                portfolio_df,
                values='Total Value',
                names='Stockcode',
                title='Portfolio Allocation'
            )
            st.plotly_chart(fig_pie, use_container_width=True)

        with col2:
            fig_bar = px.bar(
                portfolio_df,
                x='Stockcode',
                y='Qty',
                title='Quantity per Stock'
            )
            st.plotly_chart(fig_bar, use_container_width=True)

# ============================================================================
# TAB 3: ANALYTICS (MOCK)
# ============================================================================

with tab3:
    if st.session_state.portfolio.empty:
        st.info("📌 Add stocks in Tab 1")
    else:
        st.header("Portfolio Analytics (Demo Data)")

        portfolio_df = st.session_state.portfolio.copy()

        # Generate mock historical data
        dates = pd.date_range(start=datetime.now() - timedelta(days=365), end=datetime.now(), freq='D')

        st.subheader("Historical Performance (Mock Data)")

        for ticker in portfolio_df['Stockcode'].unique():
            # Generate random walk price
            base_price = MOCK_PRICES.get(ticker, 100)
            returns = np.random.normal(0.0005, 0.02, len(dates))
            prices = base_price * np.exp(np.cumsum(returns))

            df_hist = pd.DataFrame({
                'Date': dates,
                'Ticker': ticker,
                'Close': prices
            })

            if ticker == portfolio_df['Stockcode'].iloc[0]:
                combined_df = df_hist
            else:
                combined_df = pd.concat([combined_df, df_hist])

        fig_line = px.line(
            combined_df,
            x='Date',
            y='Close',
            color='Ticker',
            title='Stock Price Trends (Mock Data)'
        )
        st.plotly_chart(fig_line, use_container_width=True)

        st.info("📌 This is demo data. Connect real yfinance API in production.")

st.divider()
st.caption("Demo Mode - No API calls | Built for Week 1 Agentic Course")
