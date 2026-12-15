import streamlit as st
import pandas as pd
from supabase import create_client
from pytrends.request import TrendReq
from urllib.parse import quote_plus
from datetime import date, datetime, timezone
import json

APP_URL = "https://frvq8wzls62ycycdmnwc3t.streamlit.app"

st.set_page_config(
    page_title="ProductPulse AI",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------- Styling ----------
st.markdown(
    """
    <style>
    .block-container {padding-top: 2rem; padding-bottom: 3rem; max-width: 1200px;}
    [data-testid="stMetric"] {
        background: rgba(128,128,128,.08);
        border: 1px solid rgba(128,128,128,.18);
        padding: 14px 16px;
        border-radius: 12px;
    }
    .hero {
        padding: 1.5rem 1.6rem;
        border: 1px solid rgba(128,128,128,.2);
        border-radius: 16px;
        margin-bottom: 1.2rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------- Supabase ----------
# Keep a separate Supabase client in each Streamlit browser session.
# A globally cached client could accidentally share authentication state between users.
try:
    if "supabase_client" not in st.session_state:
        st.session_state.supabase_client = create_client(
            st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"]
        )
    supabase = st.session_state.supabase_client
except Exception:
    st.error("ProductPulse could not connect to its database. Check the SUPABASE_URL and SUPABASE_KEY app secrets.")
    st.stop()

if "user" not in st.session_state:
    st.session_state.user = None
if "auth_error" not in st.session_state:
    st.session_state.auth_error = None
if "recovery_mode" not in st.session_state:
    st.session_state.recovery_mode = False

# ---------- Auth callback handling ----------
# Supabase email confirmation and password recovery use a PKCE ?code=... callback.
auth_code = st.query_params.get("code")
if auth_code and not st.session_state.get("auth_code_handled"):
    try:
        auth_result = supabase.auth.exchange_code_for_session({"auth_code": auth_code})
        st.session_state.user = auth_result.user
        st.session_state.auth_code_handled = True
        st.session_state.recovery_mode = st.query_params.get("type") == "recovery"
        st.query_params.clear()
        st.rerun()
    except Exception:
        # Some supabase-py versions accept the code as a positional string.
        try:
            auth_result = supabase.auth.exchange_code_for_session(auth_code)
            st.session_state.user = auth_result.user
            st.session_state.auth_code_handled = True
            st.session_state.recovery_mode = st.query_params.get("type") == "recovery"
            st.query_params.clear()
            st.rerun()
        except Exception:
            st.session_state.auth_error = "The email link could not be verified. Request a fresh link and open it in the same browser."

# ---------- Login / signup / recovery ----------
def show_auth():
    st.markdown(
        """
        <div class="hero">
          <h1>📊 ProductPulse AI</h1>
          <p>Research products. Understand competition. Make smarter decisions.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.caption("Create an account or sign in to keep your research private.")

    if st.session_state.auth_error:
        st.error(st.session_state.auth_error)

    if st.session_state.recovery_mode and st.session_state.user is not None:
        st.subheader("Choose a new password")
        with st.form("new_password_form"):
            new_password = st.text_input("New password", type="password")
            confirm_password = st.text_input("Confirm new password", type="password")
            submitted = st.form_submit_button("Update password", type="primary")
        if submitted:
            if len(new_password) < 8:
                st.warning("Use a password with at least 8 characters.")
            elif new_password != confirm_password:
                st.warning("The passwords do not match.")
            else:
                try:
                    supabase.auth.update_user({"password": new_password})
                    st.session_state.recovery_mode = False
                    st.success("Your password has been updated. You are signed in.")
                    st.rerun()
                except Exception:
                    st.error("Password update failed. Request a new reset email and try again.")
        return

    login_tab, signup_tab = st.tabs(["Log In", "Create Account"])
    with login_tab:
        with st.form("login_form"):
            email = st.text_input("Email address", key="login_email")
            password = st.text_input("Password", type="password", key="login_password")
            login_clicked = st.form_submit_button("Log In", type="primary")
        if login_clicked:
            try:
                result = supabase.auth.sign_in_with_password({"email": email.strip(), "password": password})
                st.session_state.user = result.user
                st.session_state.auth_error = None
                st.rerun()
            except Exception:
                st.error("Login failed. Check your email and password.")

        st.divider()
        st.subheader("Forgot your password?")
        with st.form("reset_form"):
            reset_email = st.text_input("Account email", key="reset_email")
            reset_clicked = st.form_submit_button("Send password reset email")
        if reset_clicked:
            if not reset_email.strip():
                st.warning("Enter the email address for your account.")
            else:
                try:
                    supabase.auth.reset_password_for_email(
                        reset_email.strip(),
                        options={"redirect_to": APP_URL},
                    )
                    st.success("If that account exists, a password-reset email has been sent. Open the link in this same browser.")
                except Exception:
                    st.error("Could not send the reset email. Check the address and try again.")

    with signup_tab:
        with st.form("signup_form"):
            new_email = st.text_input("Email address", key="signup_email")
            new_password = st.text_input("Create password (8+ characters)", type="password", key="signup_password")
            signup_clicked = st.form_submit_button("Create Account", type="primary")
        if signup_clicked:
            if len(new_password) < 8:
                st.warning("Use a password with at least 8 characters.")
            else:
                try:
                    result = supabase.auth.sign_up({"email": new_email.strip(), "password": new_password})
                    if result.session:
                        st.session_state.user = result.user
                        st.rerun()
                    else:
                        st.success("Account created. Check your email and confirm your address before logging in.")
                except Exception:
                    st.error("Signup failed. Check your email and password requirements.")

if st.session_state.user is None or st.session_state.recovery_mode:
    show_auth()
    st.stop()

user = st.session_state.user
user_id = getattr(user, "id", None)
user_email = getattr(user, "email", None)
if not user_id:
    st.error("Your login session could not be identified. Please log out and sign in again.")
    st.stop()

# ---------- Data access ----------
def load_competitors(product_name):
    try:
        response = (
            supabase.table("competitors")
            .select("id, product, brand, price, rating, reviews, marketplace, created_at")
            .eq("user_id", user_id)
            .eq("product", product_name)
            .order("created_at", desc=True)
            .execute()
        )
        return response.data or []
    except Exception:
        st.error("Could not load saved competitors. Confirm that the ProductPulse database migration has been run.")
        return []

def save_competitor(product_name, brand, price, rating, reviews, marketplace):
    row = {
        "user_id": user_id,
        "product": product_name,
        "brand": brand.strip(),
        "price": float(price),
        "rating": float(rating),
        "reviews": int(reviews),
        "marketplace": marketplace,
    }
    supabase.table("competitors").insert(row).execute()

def load_reports():
    try:
        return (
            supabase.table("research_reports")
            .select("id, product, report, created_at")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .limit(50)
            .execute()
        ).data or []
    except Exception:
        return []

def save_report(product_name, report_data):
    supabase.table("research_reports").insert({
        "user_id": user_id,
        "product": product_name,
        "report": report_data,
    }).execute()

# ---------- Sidebar ----------
with st.sidebar:
    st.markdown("## 📊 ProductPulse AI")
    st.caption(f"Signed in as {user_email or 'Account'}")
    if st.button("Log Out", use_container_width=True):
        try:
            supabase.auth.sign_out()
        finally:
            st.session_state.user = None
            st.session_state.recovery_mode = False
            st.session_state.auth_code_handled = False
            st.rerun()
    st.divider()
    st.caption("Your saved research is private to your account.")

# ---------- Main page ----------
st.title("Product Research")
st.write("Research a product, compare listings you verify yourself, and estimate unit economics.")

product = st.text_input("What product are you researching?", placeholder="Example: Walking pad")
if not product.strip():
    st.info("Enter a product above to begin.")
    st.stop()

product = product.strip()
encoded = quote_plus(product)

st.subheader("Marketplace research")
st.caption("These buttons open live marketplace searches. ProductPulse does not automatically verify marketplace prices, sales, or ratings.")
c1, c2, c3 = st.columns(3)
with c1:
    st.link_button("Search Amazon", f"https://www.amazon.com/s?k={encoded}", use_container_width=True)
with c2:
    st.link_button("Search Walmart", f"https://www.walmart.com/search?q={encoded}", use_container_width=True)
with c3:
    st.link_button("Search Best Buy", f"https://www.bestbuy.com/site/searchpage.jsp?st={encoded}", use_container_width=True)

st.divider()
st.subheader("Competitor tracker")
st.caption("Add competitor details after checking the listing yourself. These entries are saved to your account.")
with st.form("competitor_form", clear_on_submit=True):
    brand = st.text_input("Competitor brand or seller")
    cc1, cc2 = st.columns(2)
    with cc1:
        competitor_price = st.number_input("Price ($)", min_value=0.0, value=0.0, step=0.01)
        competitor_rating = st.number_input("Rating (0–5)", min_value=0.0, max_value=5.0, value=0.0, step=0.1)
    with cc2:
        competitor_reviews = st.number_input("Number of reviews", min_value=0, value=0, step=1)
        marketplace = st.selectbox("Marketplace", ["Amazon", "Walmart", "Best Buy", "Other"])
    add_competitor = st.form_submit_button("Save competitor", type="primary")
if add_competitor:
    if not brand.strip() or competitor_price <= 0:
        st.warning("Enter a competitor name and a price greater than zero.")
    else:
        try:
            save_competitor(product, brand, competitor_price, competitor_rating, competitor_reviews, marketplace)
            st.success("Competitor saved to your account.")
            st.rerun()
        except Exception:
            st.error("Could not save competitor. Check that the database migration has been run.")

saved_competitors = load_competitors(product)
competitors = pd.DataFrame(saved_competitors)
if not competitors.empty:
    display_competitors = competitors.rename(columns={
        "brand": "Brand", "price": "Price ($)", "rating": "Rating",
        "reviews": "Reviews", "marketplace": "Marketplace"
    })
    st.dataframe(display_competitors[["Brand", "Price ($)", "Rating", "Reviews", "Marketplace"]], use_container_width=True, hide_index=True)
    avg_price = float(competitors["price"].mean())
    m1, m2, m3 = st.columns(3)
    m1.metric("Average entered price", f"${avg_price:.2f}")
    m2.metric("Lowest entered price", f"${float(competitors['price'].min()):.2f}")
    m3.metric("Highest entered price", f"${float(competitors['price'].max()):.2f}")
    st.caption("Statistics reflect only the listings you saved; they are not a complete marketplace sample.")
else:
    avg_price = None
    st.info("No saved competitors for this product yet.")

st.divider()
st.subheader("Profit calculator")
p1, p2 = st.columns(2)
with p1:
    selling_price = st.number_input("Your selling price ($)", min_value=0.0, value=49.99, step=0.01)
    product_cost = st.number_input("Product cost ($)", min_value=0.0, value=15.0, step=0.01)
with p2:
    shipping = st.number_input("Shipping cost ($)", min_value=0.0, value=5.0, step=0.01)
    fees = st.number_input("Marketplace and payment fees ($)", min_value=0.0, value=5.0, step=0.01)

profit = selling_price - product_cost - shipping - fees
margin = (profit / selling_price * 100) if selling_price > 0 else 0.0
q1, q2 = st.columns(2)
q1.metric("Estimated profit per sale", f"${profit:.2f}")
q2.metric("Estimated profit margin", f"{margin:.1f}%")

st.divider()
st.subheader("Demand signal")
st.caption("Google Trends measures relative search interest, not product sales or purchase intent.")
trends_score = 0
try:
    trends = TrendReq(hl="en-US", tz=300, timeout=(10, 25), retries=1, backoff_factor=0.2)
    trends.build_payload([product], cat=0, timeframe="today 12-m", geo="US")
    trend_data = trends.interest_over_time()
    if not trend_data.empty and product in trend_data:
        trend_values = trend_data[product].dropna()
        if not trend_values.empty:
            trends_score = int(round(float(trend_values.tail(13).mean())))
            st.metric("Recent Google Trends interest", f"{trends_score}/100")
            st.line_chart(trend_values)
        else:
            st.warning("Google Trends returned no usable values.")
    else:
        st.warning("Google Trends returned no data for this search.")
except Exception:
    st.warning("Google Trends is temporarily unavailable. Demand is not scored for this report.")

st.divider()
st.subheader("Opportunity estimate")
st.warning("This is an experimental planning estimate, not verified market intelligence or a prediction of sales.")
competition_score = st.slider(
    "Your competition assessment (higher = more opportunity)",
    min_value=0, max_value=100, value=50,
    help="Your own estimate based on the competitors you reviewed."
)
price_score = 50
if avg_price is not None and selling_price > 0:
    price_score = max(0, min(100, int(50 + ((avg_price - selling_price) / selling_price) * 100)))
profit_score = max(0, min(100, int(margin * 2)))
opportunity_score = int(
    trends_score * 0.30 + profit_score * 0.35 +
    competition_score * 0.20 + price_score * 0.15
)
st.metric("Experimental opportunity estimate", f"{opportunity_score}/100")
st.caption("Weighted heuristic: Google Trends 30%, estimated margin 35%, your competition assessment 20%, entered competitor pricing 15%. Missing or estimated inputs can materially affect this score.")

# ---------- Save report ----------
report_data = {
    "research_date": str(date.today()),
    "selling_price": round(selling_price, 2),
    "product_cost": round(product_cost, 2),
    "shipping": round(shipping, 2),
    "fees": round(fees, 2),
    "estimated_profit": round(profit, 2),
    "estimated_margin_percent": round(margin, 2),
    "competitors_entered": len(competitors),
    "average_entered_competitor_price": round(avg_price, 2) if avg_price is not None else None,
    "google_trends_interest": trends_score,
    "competition_assessment": competition_score,
    "experimental_opportunity_estimate": opportunity_score,
    "data_status": "Marketplace details manually entered by the user; Google Trends is relative search interest; profit and score are estimates.",
}
report_frame = pd.DataFrame([{
    "Product": product,
    "Research Date": report_data["research_date"],
    "Selling Price": report_data["selling_price"],
    "Product Cost": report_data["product_cost"],
    "Shipping": report_data["shipping"],
    "Fees": report_data["fees"],
    "Estimated Profit": report_data["estimated_profit"],
    "Estimated Margin (%)": report_data["estimated_margin_percent"],
    "Competitors Entered": report_data["competitors_entered"],
    "Average Entered Competitor Price": report_data["average_entered_competitor_price"],
    "Google Trends Interest": trends_score,
    "Experimental Opportunity Estimate": opportunity_score,
    "Data Status": report_data["data_status"],
}])
st.subheader("Research report")
st.dataframe(report_frame, use_container_width=True, hide_index=True)
st.download_button(
    "Download report (CSV)",
    report_frame.to_csv(index=False),
    file_name=f"ProductPulse_{quote_plus(product).replace('+', '_')}_Report.csv",
    mime="text/csv",
)
if st.button("Save this research to my account", type="primary"):
    try:
        save_report(product, report_data)
        st.success("Research report saved to your account.")
    except Exception:
        st.error("Could not save the report. Confirm that the database migration has been run.")

with st.expander("My saved research"):
    reports = load_reports()
    if reports:
        for item in reports:
            created = item.get("created_at", "")
            label = f"{item.get('product', 'Product')} — {created[:10]}"
            with st.expander(label):
                st.json(item.get("report", {}))
    else:
        st.caption("No saved reports yet.")

st.divider()
st.caption("ProductPulse AI · Early access · Research estimates are not guarantees. Always verify suppliers, costs, marketplace rules, and demand before investing.")
