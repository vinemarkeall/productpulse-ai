
import streamlit as st
import pandas as pd
from urllib.parse import quote_plus
from datetime import date

st.set_page_config(
    page_title="ProductPulse AI",
    page_icon="📊",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background-color: #0b1220;
    color: white;
}
h1, h2, h3 {
    color: #60a5fa;
}
div[data-testid="stMetric"] {
    background: #17243a;
    padding: 18px;
    border-radius: 12px;
}
</style>
""", unsafe_allow_html=True)

st.title("📊 ProductPulse AI")
st.caption("Research products. Understand competition. Make smarter decisions.")

st.divider()

st.subheader("Product Research")

product = st.text_input(
    "Enter a product to research",
    placeholder="Example: Walking Pad"
)

if product:
    encoded = quote_plus(product)

    st.subheader("Marketplace Research")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.link_button(
            "Search Amazon",
            f"https://www.amazon.com/s?k={encoded}"
        )

    with col2:
        st.link_button(
            "Search Walmart",
            f"https://www.walmart.com/search?q={encoded}"
        )

    with col3:
        st.link_button(
            "Search Best Buy",
            f"https://www.bestbuy.com/site/searchpage.jsp?st={encoded}"
        )

    st.info(
        "Marketplace links open live searches. "
        "Prices and competitor information must be independently verified."
    )

    st.divider()

    st.subheader("Profit Calculator")

    c1, c2 = st.columns(2)

    with c1:
        selling_price = st.number_input(
            "Selling price ($)", min_value=0.0, value=49.99
        )
        product_cost = st.number_input(
            "Product cost ($)", min_value=0.0, value=15.0
        )

    with c2:
        shipping = st.number_input(
            "Shipping cost ($)", min_value=0.0, value=5.0
        )
        fees = st.number_input(
            "Marketplace and payment fees ($)",
            min_value=0.0,
            value=5.0
        )

    profit = selling_price - product_cost - shipping - fees

    margin = (
        profit / selling_price * 100
        if selling_price > 0 else 0
    )

    m1, m2 = st.columns(2)

    m1.metric("Estimated profit per sale", f"${profit:.2f}")
    m2.metric("Estimated profit margin", f"{margin:.1f}%")

    st.divider()

    st.subheader("Google Trends Research")

    trends_url = (
        "https://trends.google.com/trends/explore?geo=US&q="
        + encoded
    )

    st.link_button("Explore Google Trends", trends_url)

    st.divider()

    report = pd.DataFrame([{
        "Product": product,
        "Research Date": str(date.today()),
        "Selling Price": selling_price,
        "Product Cost": product_cost,
        "Shipping": shipping,
        "Fees": fees,
        "Estimated Profit": round(profit, 2),
        "Estimated Margin": round(margin, 2),
        "Marketplace Data Status": "Manual verification required"
    }])

    st.subheader("Your Research Report")

    st.dataframe(report, use_container_width=True)

    st.download_button(
        "Download Product Report",
        report.to_csv(index=False),
        file_name="ProductPulse_Report.csv",
        mime="text/csv"
    )

else:
    st.info("Enter a product above to begin your research.")

st.divider()

st.caption(
    "ProductPulse AI | Early Access | Research estimates are not guarantees."
)
