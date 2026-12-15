
import streamlit as st
from supabase import create_client
from pytrends.request import TrendReq
import pandas as pd
from urllib.parse import quote_plus
from datetime import date

st.set_page_config(
    page_title="ProductPulse AI",
    page_icon="📊",
    layout="wide"
)

if "supabase" not in st.session_state:
    st.session_state.supabase = create_client(
        st.secrets["SUPABASE_URL"],
        st.secrets["SUPABASE_KEY"]
    )

supabase = st.session_state.supabase
# Handle email confirmation redirect
code = st.query_params.get("code")

if code:
    try:
        result = supabase.auth.exchange_code_for_session(code)
        st.session_state.user = result.user
        st.query_params.clear()
        st.rerun()
    except Exception:
        st.error("Email verification failed. Please try signing up again.")

# Customer authentication
if "user" not in st.session_state:
    st.session_state.user = None

if st.session_state.user is None:
    st.title("📊 ProductPulse AI")
    st.subheader("Welcome! Log in or create an account.")

        login_tab, signup_tab = st.tabs(["Log In", "Sign Up"])

    with login_tab:
        email = st.text_input("Email address", key="login_email")
        password = st.text_input(
            "Password", type="password", key="login_password"
        )

        if st.button("Log In"):
            try:
                result = supabase.auth.sign_in_with_password({
                    "email": email,
                    "password": password
                })
                st.session_state.user = result.user
                st.rerun()
            except Exception:
                st.error("Login failed. Check your email and password.")

        st.divider()
        st.subheader("Forgot your password?")

        reset_email = st.text_input(
            "Enter your account email",
            key="reset_email"
        )

        if st.button("Send Password Reset Email"):
            try:
                supabase.auth.reset_password_for_email(
                    reset_email,
                    options={
                        "redirect_to": "https://frvq8wzls62ycycdmnwc3t.streamlit.app"
                    }
                )
                st.success("Password reset email sent. Check your inbox.")
            except Exception:
                st.error("Could not send reset email. Check your email address.")

    with signup_tab:
        new_email = st.text_input("Email address", key="signup_email")
        new_password = st.text_input(
            "Create password", type="password", key="signup_password"
        )

        if st.button("Create Account"):
            try:
                result = supabase.auth.sign_up({
                    "email": new_email,
                    "password": new_password
                })
                if result.session:
                    st.session_state.user = result.user
                    st.rerun()
                else:
                    st.success("Check your email to confirm your account.")
            except Exception:
                st.error("Signup failed. Check your details and try again.")

    st.stop()

user_email = getattr(st.session_state.user, "email", None)
if isinstance(st.session_state.user, dict):
    user_email = st.session_state.user.get("email")

st.sidebar.write("Logged in as:", user_email or "Account")

if st.sidebar.button("Log Out"):
    supabase.auth.sign_out()
    st.session_state.user = None
    st.rerun()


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

    c1, c2, c3 = st.columns(3)

    with c1:
        st.link_button("Search Amazon", f"https://www.amazon.com/s?k={encoded}")

    with c2:
        st.link_button("Search Walmart", f"https://www.walmart.com/search?q={encoded}")

    with c3:
        st.link_button("Search Best Buy", f"https://www.bestbuy.com/site/searchpage.jsp?st={encoded}")

    st.info("Search results are links to marketplaces. Enter competitor information below after checking the listings yourself.")

    st.divider()
    st.subheader("Competitor Research")

    st.write("Enter products you have independently verified.")

    if "competitors" not in st.session_state:
        st.session_state.competitors = []

    with st.form("competitor_form"):
        brand = st.text_input("Competitor brand or seller")
        competitor_price = st.number_input("Competitor price ($)", min_value=0.0, value=0.0)
        rating = st.number_input("Customer rating (0–5)", min_value=0.0, max_value=5.0, value=0.0, step=0.1)
        reviews = st.number_input("Number of reviews", min_value=0, value=0)
        source = st.selectbox("Marketplace", ["Amazon", "Walmart", "Best Buy", "Other"])
        submitted = st.form_submit_button("Add competitor")

        if submitted:
            if brand.strip() and competitor_price > 0:
                st.session_state.competitors.append({
                    "Brand": brand,
                    "Price": competitor_price,
                    "Rating": rating,
                    "Reviews": reviews,
                    "Marketplace": source
                })
                st.success("Competitor added!")
            else:
                st.warning("Enter a competitor name and a price greater than zero.")

    competitors = pd.DataFrame(st.session_state.competitors)

    if not competitors.empty:
        st.subheader("Competitor Comparison")
        st.dataframe(competitors, use_container_width=True)

        average_price = competitors["Price"].mean()
        lowest_price = competitors["Price"].min()
        highest_price = competitors["Price"].max()

        a, b, c = st.columns(3)
        a.metric("Average competitor price", f"${average_price:.2f}")
        b.metric("Lowest competitor price", f"${lowest_price:.2f}")
        c.metric("Highest competitor price", f"${highest_price:.2f}")

        st.caption("These figures summarize only the competitor listings you entered. They are not a complete marketplace average.")

    st.divider()
    st.subheader("Profit Calculator")

    col1, col2 = st.columns(2)

    with col1:
        selling_price = st.number_input("Your selling price ($)", min_value=0.0, value=49.99)
        product_cost = st.number_input("Product cost ($)", min_value=0.0, value=15.0)

    with col2:
        shipping = st.number_input("Shipping cost ($)", min_value=0.0, value=5.0)
        fees = st.number_input("Marketplace and payment fees ($)", min_value=0.0, value=5.0)

    profit = selling_price - product_cost - shipping - fees
    margin = profit / selling_price * 100 if selling_price > 0 else 0
    
    st.divider()
    st.subheader("🚀 Product Opportunity Score")

    st.write("Enter research estimates to calculate your product score.")

   
    try:
        pytrends = TrendReq(hl="en-US", tz=300)

        pytrends.build_payload(
            [product],
            cat=0,
            timeframe="today 12-m",
            geo="US"
        )

        trends_data = pytrends.interest_over_time()

        if not trends_data.empty:
            values = trends_data[product].dropna()
            trends_score = int(round(values.tail(13).mean()))

            st.metric(
                "Google Trends Search Interest",
                f"{trends_score}/100"
            )

            st.caption(
                "Based on recent Google Trends interest. "
                "This measures relative search interest, not sales."
            )
        else:
            trends_score = 0
            st.warning("Google Trends returned no data.")

    except Exception:
        trends_score = 0
        st.warning(
            "Google Trends is temporarily unavailable. "
            "The opportunity score will use zero for demand."
        )
    

    competition_score = st.slider(
        "Competition opportunity score",
        0, 100, 50,
        help="Higher means less competition and more opportunity."
    )

    price_score = 50
    if not competitors.empty:
        if selling_price > 0:
            price_score = max(0, min(100, int(
                50 + ((average_price - selling_price) / selling_price) * 100
            )))

    profit_score = max(0, min(100, int(margin * 2)))

    opportunity_score = int(
        trends_score * 0.30
        + profit_score * 0.35
        + competition_score * 0.20
        + price_score * 0.15
    )

    st.metric("Estimated Product Opportunity Score", f"{opportunity_score}/100")

    if opportunity_score >= 75:
        st.success("Strong estimated opportunity. Verify the market before investing.")
    elif opportunity_score >= 50:
        st.info("Moderate estimated opportunity. More research is recommended.")
    else:
        st.warning("Weak estimated opportunity. Review pricing, demand, and costs.")



    a, b = st.columns(2)
    a.metric("Estimated profit per sale", f"${profit:.2f}")
    b.metric("Estimated profit margin", f"{margin:.1f}%")

    if not competitors.empty:
        st.write("Your price compared with entered competitors:")
        st.metric("Difference from average competitor price", f"${selling_price - average_price:.2f}")

    st.divider()
    st.subheader("Google Trends Research")

    trends_url = "https://trends.google.com/trends/explore?geo=US&q=" + encoded
    st.link_button("Explore Google Trends", trends_url)

    report = pd.DataFrame([{
        "Product": product,
        "Research Date": str(date.today()),
        "Selling Price": selling_price,
        "Product Cost": product_cost,
        "Shipping": shipping,
        "Fees": fees,
        "Estimated Profit": round(profit, 2),
        "Estimated Margin": round(margin, 2),
        "Competitors Entered": len(competitors),
        "Average Competitor Price": round(average_price, 2) if not competitors.empty else None,
        "Data Status": "Competitor information manually entered"
    }])

    st.subheader("Your Research Report")
    st.dataframe(report, use_container_width=True)

    st.download_button(
        "Download Product Report",
        report.to_csv(index=False),
        file_name="ProductPulse_Report.csv",
        mime="text/csv"
    )

    if not competitors.empty:
        st.download_button(
            "Download Competitor Data",
            competitors.to_csv(index=False),
            file_name="ProductPulse_Competitors.csv",
            mime="text/csv"
        )

else:
    st.info("Enter a product above to begin your research.")

st.divider()
st.caption("ProductPulse AI | Early Access | Research estimates are not guarantees.")
