import base64
import hashlib
import json
from io import BytesIO
from xml.sax.saxutils import escape
from datetime import date
from pathlib import Path
from urllib.parse import quote_plus

import pandas as pd
import streamlit as st
from pytrends.request import TrendReq
from supabase import create_client
from stripe import StripeClient
from openai import OpenAI
from productpulse_logic import calculate_opportunity_estimate, calculate_unit_economics, comparison_score_label, missing_comparison_assessments, research_widget_key, safe_csv_export
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

APP_URL = st.secrets.get("APP_URL", "https://frvq8wzls62ycycdmnwc3t.streamlit.app")
APP_NAME = "ProductPulse AI"

st.set_page_config(page_title=APP_NAME, page_icon="📈", layout="wide", initial_sidebar_state="expanded")

# ---------- Visual system ----------
st.markdown(
    """
    <style>
    :root { --pp-navy: #102544; --pp-navy-deep: #0b1b33; --pp-blue: #2563eb; --pp-blue-hover: #1d4ed8; --pp-muted: #64748b; --pp-border: rgba(16,37,68,.16); --pp-surface: rgba(16,37,68,.045); }
    .stApp { background: linear-gradient(180deg, rgba(37,99,235,.045), transparent 340px); color: var(--pp-navy); }
    .block-container { max-width: 1180px; padding-top: 1.8rem; padding-bottom: 3.5rem; }
    [data-testid="stHeader"] { background: transparent; }
    /* Hide Streamlit's developer toolbar so visitors only see ProductPulse. */
    [data-testid="stToolbar"] { display: none !important; }
    #MainMenu { visibility: hidden !important; }
    footer { visibility: hidden !important; }
    [data-testid="stSidebar"] { border-right: 1px solid var(--pp-border); }
    [data-testid="stMetric"] { background: var(--pp-surface); border: 1px solid var(--pp-border); padding: 16px 18px; border-radius: 15px; }
    [data-testid="stMetricLabel"] p { color: var(--pp-muted); font-weight: 600; }
    [data-testid="stMetricValue"] { letter-spacing: -.035em; }
    .pp-hero { padding: clamp(1.35rem,4vw,2.6rem); border-radius: 24px; border: 1px solid rgba(16,37,68,.16); background: linear-gradient(125deg,rgba(16,37,68,.10),rgba(37,99,235,.075) 58%,rgba(255,255,255,.02)); margin: .4rem 0 1.3rem; }
    .pp-eyebrow { text-transform: uppercase; letter-spacing: .13em; font-size: .74rem; font-weight: 800; color: var(--pp-blue); margin-bottom: .65rem; }
    .pp-hero h1 { font-size: clamp(2rem,5vw,3.15rem); line-height: 1.06; letter-spacing: -.055em; margin: 0 0 .8rem; }
    .pp-hero p { color: var(--pp-muted); font-size: 1.04rem; max-width: 690px; margin-bottom: 0; }
    .pp-card { border: 1px solid var(--pp-border); border-radius: 17px; padding: 1.05rem 1.15rem; background: var(--pp-surface); height: 100%; }
    .pp-card h3 { margin: 0 0 .35rem; font-size: 1.02rem; }
    .pp-card p { color: var(--pp-muted); margin: 0; font-size: .92rem; }
    .pp-step { color: var(--pp-blue); font-weight: 800; font-size: .78rem; letter-spacing: .08em; }
    div.stButton > button, div.stDownloadButton > button, div.stLinkButton > a { border-radius: 11px; font-weight: 700; min-height: 2.7rem; border-color: var(--pp-blue); }
    div.stButton > button[kind="primary"], div.stFormSubmitButton > button[kind="primary"] { background: var(--pp-blue) !important; color: #fff !important; border: 1px solid var(--pp-blue) !important; }
    div.stButton > button[kind="primary"]:hover, div.stFormSubmitButton > button[kind="primary"]:hover { background: var(--pp-blue-hover) !important; border-color: var(--pp-blue-hover) !important; }
    [data-testid="stSidebar"] { background: linear-gradient(180deg, rgba(16,37,68,.055), transparent 260px); }
    [data-testid="stSidebar"] h2 { color: var(--pp-navy); }
    div[data-testid="stForm"] { border: 1px solid var(--pp-border); border-radius: 15px; padding: 1rem; }
    /* Clear keyboard focus and consistent form controls. */
    button:focus-visible, a:focus-visible, input:focus-visible, textarea:focus-visible, [role="combobox"]:focus-visible {
        outline: 3px solid var(--pp-blue) !important;
        outline-offset: 2px !important;
    }
    [data-testid="stTextInput"] input, [data-testid="stNumberInput"] input, [data-testid="stTextArea"] textarea {
        border-radius: 10px;
    }
    div.stButton > button:hover, div.stDownloadButton > button:hover, div.stLinkButton > a:hover {
        filter: brightness(.97);
        transform: translateY(-1px);
        transition: transform .15s ease, filter .15s ease;
    }
    @media (max-width:700px) {
        .block-container { padding: 1rem .85rem 2.5rem; }
        .pp-hero { border-radius: 18px; }
        .pp-hero h1 { font-size: clamp(1.85rem, 8vw, 2.5rem); }
        [data-testid="stMetric"] { padding: 12px; }
        div[data-testid="stForm"] { padding: .8rem; }
    }
    /* ProductPulse dashboard polish */
    [data-testid="stSidebar"] > div:first-child { padding-top: 1.2rem; }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h2 { letter-spacing: -.04em; font-weight: 800; }
    [data-testid="stSidebar"] [role="radiogroup"] label { border-radius: 10px; padding: .35rem .55rem; }
    [data-testid="stDataFrame"], [data-testid="stTable"] { border: 1px solid var(--pp-border); border-radius: 12px; overflow: hidden; }
    [data-testid="stExpander"] { border: 1px solid var(--pp-border); border-radius: 12px; }
    h1, h2, h3 { letter-spacing: -.035em; }
    .pp-section-label { color: var(--pp-blue); font-size: .72rem; font-weight: 800; letter-spacing: .12em; text-transform: uppercase; margin-bottom: .25rem; }
    .pp-note { border-left: 3px solid var(--pp-blue); padding: .65rem .85rem; background: var(--pp-surface); border-radius: 0 10px 10px 0; color: var(--pp-muted); font-size: .9rem; }
    @media (prefers-reduced-motion: reduce) {
        *, *::before, *::after { scroll-behavior: auto !important; transition-duration: .01ms !important; animation-duration: .01ms !important; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------- Session state ----------
for key, default in {
    "user": None, "auth_error": None, "recovery_mode": False,
    "auth_code_handled": False, "active_product": "", "page": "Overview", "checkout_url": None,
    "pending_confirmation_email": None,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

# ---------- Supabase connection ----------
try:
    if st.session_state.get("supabase_client") is None:
        supabase_key = st.secrets["SUPABASE_KEY"]
        if supabase_key.startswith("sb_secret_"):
            raise ValueError("Use the Supabase publishable/anon key in Streamlit, never the secret/service-role key.")
        if supabase_key.startswith("eyJ"):
            try:
                payload_part = supabase_key.split(".")[1]
                payload_part += "=" * (-len(payload_part) % 4)
                key_payload = json.loads(base64.urlsafe_b64decode(payload_part.encode("utf-8")))
                if key_payload.get("role") == "service_role":
                    raise ValueError("Use the Supabase anon/publishable key in Streamlit, never the service-role key.")
            except ValueError:
                raise
            except Exception:
                pass
        st.session_state.supabase_client = create_client(st.secrets["SUPABASE_URL"], supabase_key)
    supabase = st.session_state.supabase_client
except Exception:
    st.markdown(
        '<div class="pp-hero"><div class="pp-eyebrow">Product research workspace</div><h1>Make your next product decision with more clarity.</h1><p>Compare listings, understand demand signals, and estimate unit economics in one organized workspace.</p></div>',
        unsafe_allow_html=True,
    )
    st.error("ProductPulse could not connect to its database. The app owner needs to check the SUPABASE_URL and SUPABASE_KEY secrets in Streamlit.")
    st.stop()

# ---------- Authentication callbacks ----------
# Use token-hash email links: PKCE codes cannot reliably be exchanged by a
# Streamlit server because the browser's original code verifier is not shared.
auth_token_hash = st.query_params.get("token_hash")
auth_type = str(st.query_params.get("type", "")).lower()
auth_error_code = st.query_params.get("error_code")

if auth_error_code:
    st.session_state.auth_error = "This email link is invalid or expired. Request a fresh link and open it in the same browser."
    st.query_params.clear()
elif auth_token_hash and not st.session_state.auth_code_handled:
    recovery_type = auth_type == "recovery"
    try:
        if auth_type not in {"recovery", "email", "signup", "magiclink", "invite", "email_change"}:
            raise ValueError("Unsupported email verification link type.")
        auth_result = supabase.auth.verify_otp({
            "token_hash": str(auth_token_hash),
            "type": auth_type,
        })
        verified_user = getattr(auth_result, "user", None)
        if verified_user is None:
            verified_session = getattr(auth_result, "session", None)
            verified_user = getattr(verified_session, "user", None) if verified_session else None
        if verified_user is None:
            raise ValueError("Supabase did not return an authenticated user.")
        st.session_state.user = verified_user
        st.session_state.auth_code_handled = True
        st.session_state.recovery_mode = recovery_type
        st.session_state.auth_error = None
        st.query_params.clear()
        st.rerun()
    except Exception as exc:
        # Keep the failure actionable without exposing tokens or provider internals.
        st.session_state.auth_error = (
            "We couldn't verify this email link. It may be expired, already used, "
            "or the Supabase email template is not using the ProductPulse token-hash link. "
            "Request a fresh email and try again."
        )
        st.query_params.clear()

def show_auth():
    st.markdown(
        """
        <div class="pp-hero"><div class="pp-eyebrow">PRODUCT RESEARCH · PROFIT PLANNING · EARLY ACCESS</div>
        <h1>Make your next product decision with more clarity.</h1>
        <p>Compare the listings you find, pressure-test your costs, review search-interest signals, and keep your research organized — before you commit money to inventory or ads.</p></div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        """
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px;margin:0 0 1.2rem">
          <div class="pp-card"><div class="pp-step">01 · COMPARE</div><h3>Keep competitor research together</h3><p>Record prices, ratings, review counts, and marketplace observations you verify yourself.</p></div>
          <div class="pp-card"><div class="pp-step">02 · CALCULATE</div><h3>See the cost behind the sale</h3><p>Estimate profit per order after product, fulfillment, and marketplace costs.</p></div>
          <div class="pp-card"><div class="pp-step">03 · ORGANIZE</div><h3>Save a reusable research report</h3><p>Export your work and return to saved product research from your account.</p></div>
        </div>
        <div class="pp-card" style="margin-bottom:1rem">
          <h3>Simple early-access pricing</h3>
          <p><strong>Free:</strong> $0 — product research, profit calculator, manual competitor tracker, downloads, 2 saved reports/month, and comparisons for up to 2 products.</p>
          <p style="margin-top:.35rem"><strong>Premium (planned):</strong> $14.99/month or $149.99/year (about $12.50/month, billed annually) — unlimited saved reports, saved product comparisons, product watchlists, searchable research history, and deeper AI product assessments.</p>
          <p style="margin-top:.45rem;font-size:.82rem">Premium checkout is not available until billing setup and testing are complete. No card is needed to create a Free account.</p>
        </div>
        <p style="font-size:.86rem;color:var(--pp-muted);margin:.5rem 0 1rem"><strong>Clear about the data:</strong> competitor details are entered by you; Google Trends is relative search interest, not sales volume; profit and opportunity scores are estimates. ProductPulse does not promise winning products or guaranteed income.</p>
        """,
        unsafe_allow_html=True,
    )
    st.write("")
    if st.session_state.auth_error:
        st.error(st.session_state.auth_error)

    if st.session_state.recovery_mode and st.session_state.user is not None:
        st.subheader("Choose a new password")
        with st.form("new_password_form"):
            new_password = st.text_input("New password", type="password")
            confirm_password = st.text_input("Confirm new password", type="password")
            submitted = st.form_submit_button("Update password", type="primary", use_container_width=True)
        if submitted:
            if len(new_password) < 8:
                st.warning("Use a password with at least 8 characters.")
            elif new_password != confirm_password:
                st.warning("The passwords do not match.")
            else:
                try:
                    supabase.auth.update_user({"password": new_password})
                    st.session_state.recovery_mode = False
                    st.success("Your password has been updated.")
                    st.rerun()
                except Exception:
                    st.error("Password update failed. Request a new reset email and try again.")
        return

    login_tab, signup_tab = st.tabs(["Log in", "Create account"])
    with login_tab:
        with st.form("login_form"):
            email = st.text_input("Email address", placeholder="you@example.com")
            password = st.text_input("Password", type="password")
            login_clicked = st.form_submit_button("Log in", type="primary", use_container_width=True)
        if login_clicked:
            if not email.strip() or not password:
                st.warning("Enter both your email address and password.")
            else:
                try:
                    result = supabase.auth.sign_in_with_password({"email": email.strip().lower(), "password": password})
                    st.session_state.user = result.user
                    st.session_state.auth_error = None
                    st.rerun()
                except Exception:
                    st.error("We couldn't sign you in. Check your details and try again.")
        with st.expander("Forgot your password?"):
            with st.form("reset_form"):
                reset_email = st.text_input("Account email", key="reset_email", placeholder="you@example.com")
                reset_clicked = st.form_submit_button("Send password reset email", use_container_width=True)
            if reset_clicked:
                if not reset_email.strip():
                    st.warning("Enter the email address for your account.")
                else:
                    try:
                        # The recovery email template uses the RedirectTo value and
                        # sends token_hash back to this Streamlit app, which verifies it
                        # server-side before allowing a password update.
                        supabase.auth.reset_password_for_email(
                            reset_email.strip().lower(),
                            options={"redirect_to": APP_URL},
                        )
                        st.success("If that account exists, a reset email has been requested. Check your inbox and spam folder. Open the newest link in the same browser.")
                    except Exception as exc:
                        error_text = str(exc).lower()
                        if "rate limit" in error_text or "too many requests" in error_text:
                            st.warning("Too many password-reset requests were made recently. Wait before requesting another email, then use the newest link.")
                        else:
                            st.error("We couldn't request a reset email. Check the account email and try again later.")

    with signup_tab:
        with st.form("signup_form"):
            new_email = st.text_input("Email address", key="signup_email", placeholder="you@example.com")
            new_password = st.text_input("Create password (8+ characters)", type="password", key="signup_password")
            confirm_signup = st.text_input("Confirm password", type="password", key="signup_confirm")
            signup_clicked = st.form_submit_button("Create account", type="primary", use_container_width=True)
        if signup_clicked:
            if not new_email.strip() or not new_password:
                st.warning("Enter an email address and password.")
            elif len(new_password) < 8:
                st.warning("Use a password with at least 8 characters.")
            elif new_password != confirm_signup:
                st.warning("Your passwords do not match.")
            else:
                try:
                    result = supabase.auth.sign_up({
                        "email": new_email.strip().lower(),
                        "password": new_password,
                        "options": {"email_redirect_to": APP_URL},
                    })
                    if result.session:
                        st.session_state.user = result.user
                        st.rerun()
                    else:
                        st.session_state.pending_confirmation_email = new_email.strip().lower()
                        st.success("Your account request was accepted. Check your inbox and spam folder for the confirmation email. Open the newest confirmation link in the same browser, then return here to log in.")
                        st.info("If no email arrives, use the resend button below. For customer-facing delivery, the project owner must configure custom SMTP in Supabase.")
                except Exception as exc:
                    error_text = str(exc).lower()
                    if "rate limit" in error_text or "too many requests" in error_text:
                        st.warning("Too many account-creation attempts were made recently. Wait a little and try again.")
                    else:
                        # Keep provider internals and account-existence details out of the public UI.
                        st.error("We couldn't create your account. Check the email and password, then try again. If the problem continues, contact ProductPulse support.")
        if st.session_state.pending_confirmation_email:
            if st.button("Resend confirmation email", use_container_width=True, key="resend_confirmation"):
                try:
                    supabase.auth.resend({
                        "type": "signup",
                        "email": st.session_state.pending_confirmation_email,
                        "options": {"email_redirect_to": APP_URL},
                    })
                    st.success("A new confirmation email was requested. Use the newest message; older links may no longer work.")
                except Exception:
                    st.error("We couldn't resend the confirmation email. Check Supabase Auth email delivery and try again later.")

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
            .eq("user_id", user_id).eq("product", product_name)
            .order("created_at", desc=True).execute()
        )
        return response.data or []
    except Exception:
        # A failed read is not the same as a successfully loaded empty list.
        return None

def save_competitor(product_name, brand, price, rating, reviews, marketplace):
    supabase.table("competitors").insert({
        "user_id": user_id, "product": product_name, "brand": brand.strip(),
        "price": float(price), "rating": float(rating), "reviews": int(reviews),
        "marketplace": marketplace,
    }).execute()

def load_reports():
    """Load account-owned reports, or return None if the read fails."""
    try:
        rows = []
        page_size = 500
        offset = 0
        while True:
            response = (
                supabase.table("research_reports")
                .select("id, product, report, created_at")
                .eq("user_id", user_id).order("created_at", desc=True)
                .range(offset, offset + page_size - 1).execute()
            )
            batch = response.data or []
            rows.extend(batch)
            if len(batch) < page_size:
                break
            offset += page_size
        return rows
    except Exception:
        # A failed read is not the same as a successfully loaded empty library.
        return None

def save_report(product_name, report_data):
    supabase.table("research_reports").insert({
        "user_id": user_id, "product": product_name, "report": report_data,
    }).execute()

def delete_report(report_id):
    """Delete only a report owned by the currently signed-in account."""
    supabase.table("research_reports").delete().eq("user_id", user_id).eq("id", report_id).execute()

def load_comparison_candidates():
    try:
        response = (
            supabase.table("product_comparison_candidates")
            .select("id, name, selling_price, supplier_cost, shipping, fees, ads, returns_cost, other_costs, competitor_price, demand_rating, competition_rating, created_at")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .limit(8)
            .execute()
        )
        return response.data or []
    except Exception:
        # A failed read is not the same as a successfully loaded empty list.
        return None

def save_comparison_candidate(candidate):
    supabase.table("product_comparison_candidates").insert({
        "user_id": user_id,
        **candidate,
    }).execute()

def delete_comparison_candidate(candidate_id):
    supabase.table("product_comparison_candidates").delete().eq("user_id", user_id).eq("id", candidate_id).execute()

def clear_comparison_candidates():
    supabase.table("product_comparison_candidates").delete().eq("user_id", user_id).execute()

def load_watchlist():
    try:
        return (
            supabase.table("product_watchlist")
            .select("id, product, target_price, notes, created_at")
            .eq("user_id", user_id).order("created_at", desc=True).execute()
        ).data or []
    except Exception:
        # A failed read is not the same as a successfully loaded empty list.
        return None

def add_watchlist_item(product_name, target_price, notes):
    supabase.table("product_watchlist").insert({
        "user_id": user_id,
        "product": product_name.strip(),
        "target_price": float(target_price) if target_price and float(target_price) > 0 else None,
        "notes": notes.strip()[:1000],
    }).execute()

def delete_watchlist_item(item_id):
    supabase.table("product_watchlist").delete().eq("user_id", user_id).eq("id", item_id).execute()

def get_subscription():
    try:
        result = (
            supabase.table("subscriptions")
            .select("stripe_customer_id, stripe_subscription_id, stripe_price_id, status, current_period_end, cancel_at_period_end")
            .eq("user_id", user_id).limit(1).execute()
        )
        return result.data[0] if result.data else None
    except Exception:
        return None

def premium_active(subscription):
    return bool(subscription and subscription.get("status") in ("active", "trialing"))

def beta_features_enabled():
    """Keep premium previews open during the explicitly configured public beta."""
    return str(st.secrets.get("PUBLIC_BETA_MODE", "true")).lower() == "true"

def premium_features_available(subscription=None):
    return premium_active(subscription if subscription is not None else get_subscription()) or beta_features_enabled()

def stripe_secret():
    return st.secrets.get("STRIPE_SECRET_KEY", "")

def create_checkout(price_id):
    secret = stripe_secret()
    if not secret or not price_id:
        raise RuntimeError("Stripe billing is not configured yet.")
    client = StripeClient(secret)
    session = client.v1.checkout.sessions.create({
        "mode": "subscription",
        "line_items": [{"price": price_id, "quantity": 1}],
        "success_url": APP_URL + "?checkout=success&session_id={CHECKOUT_SESSION_ID}",
        "cancel_url": APP_URL + "?checkout=cancelled",
        "client_reference_id": user_id,
        "customer_email": user_email,
        "metadata": {"supabase_user_id": user_id},
        "subscription_data": {"metadata": {"supabase_user_id": user_id}},
        "allow_promotion_codes": True,
    })
    return session.url

def create_billing_portal(customer_id):
    secret = stripe_secret()
    if not secret:
        raise RuntimeError("Stripe billing is not configured yet.")
    client = StripeClient(secret)
    return client.v1.billing_portal.sessions.create({
        "customer": customer_id,
        "return_url": APP_URL,
    }).url


def build_pdf_report(report_data):
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer, pagesize=letter, rightMargin=48, leftMargin=48,
        topMargin=48, bottomMargin=48,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ProductPulseTitle", parent=styles["Title"], fontName="Helvetica-Bold",
        fontSize=23, leading=28, textColor=colors.HexColor("#183153"),
        alignment=0, spaceAfter=8,
    )
    subtitle_style = ParagraphStyle(
        "ProductPulseSubtitle", parent=styles["Normal"], fontSize=10,
        leading=15, textColor=colors.HexColor("#64748b"), spaceAfter=18,
    )
    body_style = ParagraphStyle(
        "ProductPulseBody", parent=styles["BodyText"], fontSize=9,
        leading=13, textColor=colors.HexColor("#334155"),
    )

    def format_money(value):
        return "Not calculated" if value is None else "$" + f"{float(value):,.2f}"

    def format_percent(value):
        return "Not calculated" if value is None else f"{float(value):.1f}%"

    def format_score(value, unavailable_label):
        return unavailable_label if value is None else f"{int(value)}/100"
    story = [
        Paragraph("ProductPulse AI", title_style),
        Paragraph(
            "Product research report · " + escape(str(report_data.get("research_date", ""))),
            subtitle_style,
        ),
        Paragraph("Product: " + escape(str(report_data.get("product", ""))), body_style),
        Spacer(1, 12),
    ]
    rows = [
        ["RESEARCH METRIC", "RESULT"],
        ["Selling price", format_money(report_data.get("selling_price", 0))],
        ["Product / supplier cost", format_money(report_data.get("product_cost", 0))],
        ["Shipping / fulfillment", format_money(report_data.get("shipping", 0))],
        ["Marketplace / payment fees", format_money(report_data.get("fees", 0))],
        ["Advertising per sale", format_money(report_data.get("advertising_per_sale", 0))],
        ["Returns / damage allowance per sale", format_money(report_data.get("returns_allowance_per_sale", 0))],
        ["Other variable costs per sale", format_money(report_data.get("other_variable_costs_per_sale", 0))],
        ["Total variable cost per sale", format_money(report_data.get("total_variable_cost_per_sale"))],
        ["Target selling price", format_money(report_data.get("target_selling_price"))],
        ["Estimated profit per sale", format_money(report_data.get("estimated_profit"))],
        ["Estimated profit margin", format_percent(report_data.get("estimated_margin_percent"))],
        ["Competitor listings entered", (
            "Unavailable" if report_data.get("competitors_entered") is None
            else str(report_data.get("competitors_entered", 0))
        )],
        ["Average entered competitor price", (
            "Not available" if report_data.get("average_entered_competitor_price") is None
            else "$" + f'{report_data.get("average_entered_competitor_price", 0):,.2f}'
        )],
        ["Google Trends relative interest", format_score(report_data.get("google_trends_interest"), "Not available")],
        ["Experimental opportunity estimate", format_score(report_data.get("experimental_opportunity_estimate"), "Not calculated")],
    ]
    table = Table(rows, colWidths=[3.55 * inch, 2.45 * inch], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#183153")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("TEXTCOLOR", (0, 1), (-1, -1), colors.HexColor("#26364b")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#dbe3ed")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.extend([
        table,
        Spacer(1, 18),
        Paragraph("<b>Important context</b>", styles["Heading3"]),
        Paragraph(escape(str(report_data.get("data_status", ""))), body_style),
        Spacer(1, 8),
        Paragraph(
            "This report contains user-entered competitor information and estimates. "
            "Google Trends is relative search interest, not sales volume. Verify suppliers, "
            "fees, demand, marketplace policies, and all business costs independently. "
            "No sales or profit outcome is guaranteed.",
            body_style,
        ),
    ])
    document.build(story)
    return buffer.getvalue()

@st.cache_data(ttl=1800, show_spinner=False)
def get_trends(keyword):
    trends = TrendReq(hl="en-US", tz=300, timeout=(8, 15), retries=1, backoff_factor=0.2)
    trends.build_payload([keyword], cat=0, timeframe="today 12-m", geo="US")
    data = trends.interest_over_time()
    if data.empty or keyword not in data:
        return None, pd.DataFrame()
    series = data[keyword].dropna()
    if series.empty:
        return None, pd.DataFrame()
    return int(round(float(series.tail(13).mean()))), series.rename("Search interest").to_frame()

# ---------- Navigation ----------
def logout_user():
    """End authentication and clear all account-specific browser session state."""
    try:
        supabase.auth.sign_out()
    except Exception:
        pass
    # Clear widget values, unsaved research, AI reviews, confirmation email state,
    # and Stripe URLs so another account on this browser cannot inherit them.
    st.session_state.clear()


def navigate_to(page_name):
    # Streamlit executes button callbacks before rerunning the script, so the
    # radio widget state is updated before the widget is instantiated again.
    st.session_state.page = page_name

with st.sidebar:
    st.markdown("## 📈 ProductPulse")
    st.caption("SMARTER PRODUCT DECISIONS")
    st.markdown('<div class="pp-note">Research before you invest.</div>', unsafe_allow_html=True)
    st.divider()
    page = st.radio("Workspace", ["Overview", "Research", "Product comparison", "Product watchlist", "Saved reports", "Plans & billing", "Legal & support", "Account"], key="page", label_visibility="collapsed")
    st.divider()
    st.caption("SIGNED IN AS")
    st.caption(user_email or "Account")
    st.button("Log out", use_container_width=True, on_click=logout_user)
    st.caption("Your research is associated with your account. Database access policies must also be enabled by the app owner.")

# ---------- Overview ----------
if page == "Overview":
    st.markdown(
        """
        <div class="pp-hero"><div class="pp-eyebrow">PRODUCT RESEARCH · PROFIT PLANNING</div>
        <h1>Find clarity before you commit.</h1>
        <p>Research products, compare the listings you verify, model your costs, and keep every decision organized in one workspace.</p></div>
        """,
        unsafe_allow_html=True,
    )
    reports = load_reports()
    all_products = (
        sorted({str(r.get("product", "")).strip() for r in reports if r.get("product")})
        if reports is not None else []
    )
    c1, c2, c3 = st.columns(3)
    c1.metric("Saved reports", len(reports) if reports is not None else "Unavailable")
    c2.metric("Products researched", len(all_products) if reports is not None else "Unavailable")
    c3.metric("Account", "Active")
    if reports is None:
        st.warning("Saved reports are temporarily unavailable. A loading problem does not mean your reports were deleted.")
    elif reports:
        st.write("")
        st.subheader("Recently researched")
        for recent_index, recent_item in enumerate(reports[:3]):
            recent_data = recent_item.get("report", {}) or {}
            recent_name = str(recent_item.get("product") or recent_data.get("product") or "Untitled product")
            recent_date = str(recent_item.get("created_at", ""))[:10] or str(recent_data.get("research_date", ""))
            recent_profit = recent_data.get("estimated_profit")
            recent_margin = recent_data.get("estimated_margin_percent")
            recent_cols = st.columns([2.2, 1, 1])
            recent_cols[0].markdown(f"**{recent_name}**")
            recent_cols[0].caption(recent_date or "Saved report")
            recent_cols[1].metric(
                "Profit / sale",
                f"${float(recent_profit):,.2f}" if isinstance(recent_profit, (int, float)) else "—",
            )
            recent_cols[2].metric(
                "Margin",
                f"{float(recent_margin):.1f}%" if isinstance(recent_margin, (int, float)) else "—",
            )
        st.button("View all saved reports", on_click=navigate_to, args=("Saved reports",))
    else:
        st.caption("Your recent reports will appear here after you save your first product research session.")
    st.write("")
    st.markdown('<div class="pp-section-label">HOW IT WORKS</div>', unsafe_allow_html=True)
    st.subheader("A simple research workflow")
    a, b, c = st.columns(3)
    with a:
        st.markdown('<div class="pp-card"><div class="pp-step">STEP 01</div><h3>Choose a product</h3><p>Enter a product idea and open marketplace searches to review current listings.</p></div>', unsafe_allow_html=True)
    with b:
        st.markdown('<div class="pp-card"><div class="pp-step">STEP 02</div><h3>Check the numbers</h3><p>Record competitor prices and calculate estimated profit after costs and fees.</p></div>', unsafe_allow_html=True)
    with c:
        st.markdown('<div class="pp-card"><div class="pp-step">STEP 03</div><h3>Save your findings</h3><p>Download a CSV or save a report to your account for later.</p></div>', unsafe_allow_html=True)
    st.write("")
    st.button("Start product research", type="primary", use_container_width=True, on_click=navigate_to, args=("Research",))
    st.caption("ProductPulse provides research tools and planning estimates. It does not guarantee demand, sales, supplier quality, or profitability.")

# ---------- Research ----------
elif page == "Research":
    st.markdown(
        '<div class="pp-hero"><div class="pp-eyebrow">RESEARCH WORKSPACE</div><h1>Research before you invest.</h1><p>Bring competitor observations, demand signals, and real cost assumptions together before making a product decision.</p></div>',
        unsafe_allow_html=True,
    )
    st.markdown('<div class="pp-section-label">01 · CHOOSE A PRODUCT</div>', unsafe_allow_html=True)
    st.title("Product research")
    st.write("Build a practical snapshot of competition, demand signals, and estimated unit economics.")
    with st.form("product_form"):
        product_entry = st.text_input("What product are you researching?", value=st.session_state.active_product[:120], placeholder="Example: walking pad", max_chars=120)
        start_research = st.form_submit_button("Open research workspace", type="primary")
    if start_research:
        if not product_entry.strip():
            st.warning("Enter a product name to begin.")
        else:
            st.session_state.active_product = product_entry.strip()[:120]
            st.rerun()

    product = st.session_state.active_product.strip()
    if not product:
        st.info("Enter a product name above, then select Open research workspace.")
        st.stop()

    encoded = quote_plus(product)

    def research_key(field):
        return research_widget_key(product, field)

    st.markdown(f'<div class="pp-card" style="margin:.8rem 0 1rem"><div class="pp-section-label">ACTIVE RESEARCH</div><h3 style="font-size:1.25rem;margin:.15rem 0">{escape(product)}</h3><p>Marketplace links open live search results. Verify listing details yourself before entering them.</p></div>', unsafe_allow_html=True)
    st.caption("Research inputs and AI data-consent choices are kept separate for each product in this browser session. Save a report to keep a copy in your account.")
    st.markdown('<div class="pp-section-label">02 · REVIEW THE MARKET</div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    with c1:
        st.link_button("Search Amazon ↗", f"https://www.amazon.com/s?k={encoded}", use_container_width=True)
    with c2:
        st.link_button("Search Walmart ↗", f"https://www.walmart.com/search?q={encoded}", use_container_width=True)
    with c3:
        st.link_button("Search Best Buy ↗", f"https://www.bestbuy.com/site/searchpage.jsp?st={encoded}", use_container_width=True)

    st.divider()
    st.subheader("Competitor tracker")
    st.caption("Add details from listings you personally reviewed. ProductPulse does not automatically verify marketplace prices, ratings, or sales.")
    with st.form("competitor_form", clear_on_submit=True):
        brand = st.text_input("Competitor brand or seller", max_chars=100, key=research_key("competitor_brand"))
        cc1, cc2 = st.columns(2)
        with cc1:
            competitor_price = st.number_input("Listing price ($)", min_value=0.0, value=0.0, step=0.50, key=research_key("competitor_price"))
            competitor_rating = st.number_input("Rating (0–5)", min_value=0.0, max_value=5.0, value=0.0, step=0.1, key=research_key("competitor_rating"))
        with cc2:
            competitor_reviews = st.number_input("Number of reviews", min_value=0, value=0, step=1, key=research_key("competitor_reviews"))
            marketplace = st.selectbox("Marketplace", ["Amazon", "Walmart", "Best Buy", "Other"], key=research_key("competitor_marketplace"))
        add_competitor = st.form_submit_button("Save competitor", type="primary", use_container_width=True)
    if add_competitor:
        if not brand.strip() or competitor_price <= 0:
            st.warning("Enter a competitor name and a listing price greater than zero.")
        else:
            try:
                save_competitor(product, brand, competitor_price, competitor_rating, competitor_reviews, marketplace)
                st.success("Competitor saved.")
                st.rerun()
            except Exception:
                st.error("Could not save this competitor. Check the database table and your account's insert permissions.")

    saved_competitors = load_competitors(product)
    if saved_competitors is None:
        competitors = pd.DataFrame()
        avg_price = None
        st.warning("Saved competitor observations are temporarily unavailable. A loading problem does not mean your entries were deleted.")
    else:
        competitors = pd.DataFrame(saved_competitors)
        if not competitors.empty:
            display = competitors.rename(columns={"brand":"Brand","price":"Price ($)","rating":"Rating","reviews":"Reviews","marketplace":"Marketplace"})
            st.dataframe(display[["Brand","Price ($)","Rating","Reviews","Marketplace"]], use_container_width=True, hide_index=True)
            avg_price = float(competitors["price"].mean())
            m1, m2, m3 = st.columns(3)
            m1.metric("Average entered price", "$" + f"{avg_price:,.2f}")
            m2.metric("Lowest entered price", "$" + f"{float(competitors['price'].min()):,.2f}")
            m3.metric("Highest entered price", "$" + f"{float(competitors['price'].max()):,.2f}")
            st.caption("These statistics describe only the listings you entered, not the entire marketplace.")
        else:
            avg_price = None
            st.info("No competitor listings saved for this product yet.")

    st.divider()
    st.markdown('<div class="pp-section-label">03 · UNDERSTAND YOUR UNIT ECONOMICS</div>', unsafe_allow_html=True)
    st.subheader("Profit calculator")
    st.caption("Model the costs that reduce what you keep from each sale. Use a per-unit estimate for advertising, returns, and other variable expenses.")
    st.caption("Start with your own expected selling price and supplier quote. All fields begin at $0 so sample assumptions are not mistaken for your actual economics.")
    p1, p2, p3 = st.columns(3)
    with p1:
        selling_price = st.number_input("Your selling price ($)", min_value=0.0, value=0.0, step=0.50, key=research_key("selling_price_v2"))
        product_cost = st.number_input("Product / supplier cost ($)", min_value=0.0, value=0.0, step=0.50, key=research_key("product_cost_v2"))
    with p2:
        shipping = st.number_input("Shipping / fulfillment ($)", min_value=0.0, value=0.0, step=0.50, key=research_key("shipping_v2"))
        fees = st.number_input("Marketplace / payment fees ($)", min_value=0.0, value=0.0, step=0.50, key=research_key("fees_v2"))
    with p3:
        ad_cost = st.number_input("Advertising per sale ($)", min_value=0.0, value=0.0, step=0.50, key=research_key("ad_cost_v2"))
        returns_cost = st.number_input("Returns / damage allowance ($)", min_value=0.0, value=0.0, step=0.50, key=research_key("returns_cost_v2"))
    other_costs = st.number_input("Other variable costs per sale ($)", min_value=0.0, value=0.0, step=0.50, key=research_key("other_costs_v2"))
    target_margin = st.slider("Target profit margin", min_value=10, max_value=70, value=30, step=5, key=research_key("target_margin"))
    economics = calculate_unit_economics(
        selling_price=selling_price,
        product_cost=product_cost,
        shipping=shipping,
        fees=fees,
        ad_cost=ad_cost,
        returns_cost=returns_cost,
        other_costs=other_costs,
        target_margin=target_margin,
    )
    calculator_ready = economics["ready"]
    total_unit_cost = economics["total_variable_cost_per_sale"]
    profit = economics["estimated_profit"]
    margin = economics["estimated_margin_percent"]
    target_price = economics["target_selling_price"]
    q1, q2, q3, q4 = st.columns(4)
    if calculator_ready:
        q1.metric("Estimated profit per sale", "$" + f"{profit:,.2f}")
        q2.metric("Estimated profit margin", f"{margin:.1f}%")
        q3.metric("Break-even selling price", "$" + f"{total_unit_cost:,.2f}")
        q4.metric(f"Price for {target_margin}% margin", "$" + f"{target_price:,.2f}")
        if profit < 0:
            st.warning("Your current inputs show a loss per sale. Review your price and cost assumptions.")
        else:
            st.success("Positive estimated contribution based on the costs entered. Add every relevant expense before relying on this estimate.")
    else:
        q1.metric("Estimated profit per sale", "—")
        q2.metric("Estimated profit margin", "—")
        q3.metric("Break-even selling price", "—")
        q4.metric(f"Price for {target_margin}% margin", "—")
        st.info("Enter a selling price and product / supplier cost to calculate unit economics.")
    st.caption("This is a simple estimate, not accounting, tax, or investment advice. Actual results depend on all costs and operating conditions.")

    st.divider()
    st.markdown('<div class="pp-section-label">04 · CHECK DEMAND SIGNALS</div>', unsafe_allow_html=True)
    st.subheader("Demand signal")
    st.caption("Google Trends reports relative search interest, not units sold, buyer intent, or guaranteed demand.")
    trends_score = None
    trend_series = pd.DataFrame()
    try:
        with st.spinner("Checking Google Trends…"):
            trends_score, trend_series = get_trends(product)
        if not trend_series.empty:
            st.metric("Recent search interest", f"{trends_score}/100")
            st.line_chart(trend_series, use_container_width=True)
        else:
            st.info("No usable Google Trends data was returned for this phrase. Low search volume or temporary provider limits may be the cause; try a broader phrase later. Demand remains unverified.")
    except Exception:
        st.warning("Google Trends is temporarily unavailable. You can still complete the competitor and profit analysis.")

    st.divider()
    st.markdown('<div class="pp-section-label">05 · PRESSURE-TEST THE IDEA</div>', unsafe_allow_html=True)
    st.subheader("Opportunity assessment")
    st.caption("This score is a transparent planning heuristic based partly on your own assessment. It is not a validated market forecast.")
    competition_score = st.slider("How attractive does the competitive landscape look?", min_value=0, max_value=100, value=50, help="Your judgment after reviewing listings. Higher means you believe the opportunity is more attractive.", key=research_key("competition_score"))
    competition_review_fingerprint = hashlib.sha256(
        json.dumps(
            {"product": product, "competitors": saved_competitors, "rating": competition_score},
            sort_keys=True,
            default=str,
        ).encode("utf-8")
    ).hexdigest()[:16]
    competition_reviewed = st.checkbox(
        "I reviewed the available competing listings and intentionally selected this rating.",
        key=f"research_competition_reviewed_{competition_review_fingerprint}",
    )
    if not competition_reviewed:
        st.caption("This competition rating is excluded from the opportunity estimate until you confirm the review.")

    opportunity = calculate_opportunity_estimate(
        trends_interest=trends_score if not trend_series.empty else None,
        estimated_margin_percent=margin if calculator_ready else None,
        competition_assessment=competition_score if competition_reviewed else None,
        average_competitor_price=avg_price,
        selling_price=selling_price,
    )
    opportunity_score = opportunity["score"]
    if opportunity_score is not None:
        st.metric("Experimental opportunity estimate", f"{opportunity_score}/100")
        signal_caption = (
            f"Based on {opportunity['signal_count']} available signals: "
            f"{', '.join(opportunity['signals'])}. Missing signals are excluded and remaining weights are rescaled; "
            "this is still a planning heuristic, not a market forecast."
        )
        if not competition_reviewed:
            signal_caption += " Your competition rating is excluded until you confirm the review."
        st.caption(signal_caption)
    else:
        if not competition_reviewed:
            st.info("Review the available competing listings and confirm your rating. An opportunity estimate appears only when at least two usable signals are available.")
        else:
            st.info("Not enough usable information to calculate an opportunity estimate yet. Add real cost inputs and competitor listings, and try the demand signal again.")

    # ---------- Export and save ----------
    st.subheader("Organize this research")
    research_group = st.text_input("Research group / tag (optional)", placeholder="e.g. Fitness, Home, Seasonal", max_chars=60, key=research_key("research_group_tag"))
    research_notes = st.text_area("Your research notes (optional)", placeholder="Supplier follow-up, customer feedback, open questions…", key=research_key("research_notes_text"), height=80, max_chars=1500)
    report_data = {
        "research_date": str(date.today()), "product": product,
        "research_group": research_group.strip()[:60], "research_notes": research_notes.strip()[:1500],
        "selling_price": round(selling_price, 2), "product_cost": round(product_cost, 2),
        "shipping": round(shipping, 2), "fees": round(fees, 2),
        "advertising_per_sale": round(ad_cost, 2),
        "returns_allowance_per_sale": round(returns_cost, 2),
        "other_variable_costs_per_sale": round(other_costs, 2),
        "total_variable_cost_per_sale": round(total_unit_cost, 2) if calculator_ready else None,
        "target_margin_percent": target_margin,
        "target_selling_price": round(target_price, 2) if calculator_ready else None,
        "estimated_profit": round(profit, 2) if calculator_ready else None,
        "estimated_margin_percent": round(margin, 2) if calculator_ready else None,
        "competitors_entered": len(competitors) if saved_competitors is not None else None,
        "average_entered_competitor_price": round(avg_price, 2) if avg_price is not None else None,
        "google_trends_interest": trends_score if not trend_series.empty else None,
        "competitive_assessment": competition_score if competition_reviewed else None,
        "competitive_assessment_reviewed": bool(competition_reviewed),
        "experimental_opportunity_estimate": opportunity_score,
        "data_status": (
            "Marketplace information is manually entered; Google Trends is relative search interest, not sales volume. "
            + (
                "Saved competitor observations could not be loaded; prior entries were not assessed. "
                if saved_competitors is None
                else ""
            )
            + (
                "Unit economics are estimates based on the entered costs. "
                if calculator_ready
                else "Unit economics are not calculated until both selling price and product / supplier cost are entered. "
            )
            + (
                "Google Trends data was unavailable for this research phrase. "
                if trend_series.empty
                else ""
            )
            + (
                "The competitive assessment was excluded because its review was not confirmed. "
                if not competition_reviewed
                else ""
            )
            + (
                "The opportunity estimate was not calculated because fewer than two signals were available."
                if opportunity_score is None
                else "The opportunity estimate is a planning heuristic, not a market forecast."
            )
        ),
    }
    # A transparent, deterministic synthesis is available even when the optional AI key is not configured.
    demand_read = (
        f"Google Trends recent relative-interest index: {trends_score}/100. This is search interest, not sales volume."
        if not trend_series.empty else
        "No usable Google Trends result was returned; demand remains unverified."
    )
    if saved_competitors is None:
        competition_read = "Saved competitor observations could not be loaded; prior entries were not assessed."
    elif len(competitors) >= 3 and avg_price is not None:
        competition_read = f"{len(competitors)} manually entered competitor observations; average entered price ${avg_price:,.2f}. This is only the user's sample, not the full marketplace."
    elif len(competitors) > 0 and avg_price is not None:
        competition_read = f"Only {len(competitors)} manually entered competitor observation(s); average entered price ${avg_price:,.2f}. The sample is too small to characterize the market."
    else:
        competition_read = "No competitor listings have been entered; competition is not yet assessed from listing observations."
    if calculator_ready:
        if profit < 0:
            profit_read = f"Estimated loss of ${abs(profit):,.2f} per sale at the entered assumptions; revise pricing or costs before proceeding."
        elif margin < 20:
            profit_read = f"Positive estimated contribution of ${profit:,.2f} per sale, but the {margin:.1f}% margin is relatively thin and may not absorb omitted costs."
        else:
            profit_read = f"Estimated contribution of ${profit:,.2f} per sale and {margin:.1f}% margin based on the entered cost assumptions; verify every fee and return allowance."
    else:
        profit_read = "Profitability cannot be assessed until both selling price and supplier cost are entered."
    st.subheader("Combined preliminary assessment")
    assessment_cols = st.columns(3)
    assessment_cols[0].markdown("**Demand**")
    assessment_cols[0].write(demand_read)
    assessment_cols[1].markdown("**Competition**")
    assessment_cols[1].write(competition_read)
    assessment_cols[2].markdown("**Profitability**")
    assessment_cols[2].write(profit_read)
    st.caption("This is a transparent rules-based summary of the available inputs. It does not establish market demand, verified competitor pricing, or guaranteed profit.")
    report_data["combined_preliminary_assessment"] = {
        "demand": demand_read,
        "competition": competition_read,
        "profitability": profit_read,
        "source_note": "Trends is relative search interest; competitor observations are user-entered; unit economics are calculated estimates.",
    }

    st.divider()
    st.markdown('<div class="pp-section-label">06 · GET A SECOND OPINION</div>', unsafe_allow_html=True)
    st.subheader("AI research review")
    active_subscription = get_subscription()
    ai_feature_access = premium_features_available(active_subscription)
    ai_key = str(st.secrets.get("OPENAI_API_KEY", "")).strip()
    ai_key_is_placeholder = ai_key.lower() in {
        "your_openai_api_key", "replace_with_your_openai_api_key", "paste_your_openai_api_key"
    }
    if not ai_feature_access:
        st.markdown("**Premium feature · AI product assessment**")
        st.write("Get a structured second opinion that weighs demand signals, competition, unit economics, strengths, weaknesses, and next steps together.")
        st.button("Explore Premium", type="primary", use_container_width=True, on_click=navigate_to, args=("Plans & billing",), key="ai_upgrade_prompt")
    elif not ai_key or ai_key_is_placeholder:
        st.info("AI review is not configured yet. The app owner must add a real OpenAI API key to Streamlit secrets; a placeholder value does not activate AI. The rest of the research workspace remains available.")
    else:
        st.caption("The deeper assessment combines research signals, manually entered competitor observations, and calculated estimates. It adds evidence-quality checks, downside scenarios, break-even considerations, and a practical validation plan. It does not verify listings, estimate sales volume, or predict outcomes.")
        ai_state_key = "ai_review_" + quote_plus(product).replace("+", "_")[:70]
        ai_payload = {
            "product": report_data,
            "competitor_data": {
                "source": "MANUALLY ENTERED BY USER; NOT INDEPENDENTLY VERIFIED",
                "availability": "unavailable" if saved_competitors is None else "loaded",
                "sample_size": len(saved_competitors) if saved_competitors is not None else None,
                "observations": (
                    [
                        {"brand_or_seller": str(row.get("brand", ""))[:100], "price_usd": row.get("price"),
                         "rating_out_of_5": row.get("rating"), "review_count": row.get("reviews"),
                         "marketplace": str(row.get("marketplace", ""))[:40]}
                        for row in saved_competitors[:12]
                    ]
                    if saved_competitors is not None
                    else []
                ),
            },
            "demand_data": {
                "source": "GOOGLE TRENDS, IF PRESENT; RELATIVE SEARCH INTEREST, NOT SALES OR BUYER INTENT",
                "recent_interest_index": report_data.get("google_trends_interest"),
            },
            "economics_source": "CALCULATED FROM USER-ENTERED ASSUMPTIONS; NOT A VERIFIED QUOTE OR GUARANTEE",
        }
        ai_payload_fingerprint = hashlib.sha256(
            json.dumps(ai_payload, sort_keys=True, default=str).encode("utf-8")
        ).hexdigest()
        ai_consent_key = research_widget_key(product, f"ai_data_consent_{ai_payload_fingerprint[:12]}")
        with st.form("ai_review_consent_form", clear_on_submit=True):
            ai_data_consent = st.checkbox(
                "I understand this request sends my current product research (including notes, price/cost assumptions, and available Google Trends data) plus manually entered competitor observations to OpenAI's API.",
                value=False,
                key=ai_consent_key,
            )
            st.caption("ProductPulse does not add your account email, password, or payment details to this AI request. Do not put personal or confidential information in research notes. See the draft privacy notice under Legal & support.")
            generate_ai_review = st.form_submit_button(
                "Generate deeper AI product assessment",
                type="primary",
                use_container_width=True,
            )
        if generate_ai_review and not ai_data_consent:
            st.warning("Confirm the data-sharing notice before generating an AI assessment.")
        elif generate_ai_review:
            try:
                with st.spinner("Combining demand, competition, and profitability signals…"):
                    ai_client = OpenAI(api_key=ai_key)
                    ai_response = ai_client.chat.completions.create(
                        model=st.secrets.get("OPENAI_MODEL", "gpt-4o-mini"),
                        temperature=0.2,
                        max_tokens=1500,
                        messages=[
                            {"role": "system", "content": (
                                "You are ProductPulse AI, a cautious ecommerce research analyst. Produce a decision-grade "
                                "product assessment using only the supplied data. Never invent sales, market size, growth, "
                                "conversion rates, supplier quality, competitor facts, fees, or customer demand. Explicitly label "
                                "manually entered competitor observations, Google Trends relative interest, user assumptions, "
                                "and calculated estimates as different evidence types. Never treat review counts as sales. "
                                "Structure the response with these sections: "
                                "1) Executive verdict: promising, mixed, weak, or insufficient evidence, with a short reason; "
                                "2) Evidence quality: what is known, what is only assumed, sample-size limitations, and missing data; "
                                "3) Demand review: interpret Trends cautiously and list evidence still needed to establish buyer intent; "
                                "4) Competition review: compare only supplied observations, identify price positioning and gaps, "
                                "and avoid claiming a competitor advantage without evidence; "
                                "5) Unit economics: explain estimated profit and margin, identify the largest cost drivers, "
                                "and state whether the target margin is met; "
                                "6) Downside sensitivity: where inputs permit, calculate an illustrative case with selling price "
                                "10% lower and variable costs 10% higher. Show assumptions and resulting profit/margin; "
                                "if inputs are incomplete, say this scenario cannot be calculated; "
                                "7) Break-even and ad-cost headroom: calculate only when supplied values support it; "
                                "8) Risk register: rank the three most important risks and explain why; "
                                "9) Validation plan: give three specific, low-cost checks to complete before buying inventory. "
                                "Separate calculations from qualitative judgment. Show formulas or arithmetic for derived "
                                "scenario values. If a value is missing, say it is unavailable rather than guessing. "
                                "If any source is marked unavailable, state that explicitly and do not interpret it as an empty result or zero observations. "
                                "Do not guarantee results or present the opportunity heuristic as a forecast."
                            )},
                            {"role": "user", "content": json.dumps(ai_payload, default=str)},
                        ],
                    )
                    ai_text = ai_response.choices[0].message.content or "The AI assessment returned no text."
                    st.session_state[ai_state_key] = {
                        "fingerprint": ai_payload_fingerprint,
                        "text": ai_text,
                    }
            except Exception as exc:
                error_text = str(exc).lower()
                if "invalid_api_key" in error_text or "incorrect api key" in error_text or "401" in error_text:
                    st.error("OpenAI rejected the API key. Replace OPENAI_API_KEY in Streamlit secrets with a valid API key. Never paste it into chat or GitHub.")
                elif "insufficient_quota" in error_text or "billing" in error_text or "quota" in error_text:
                    st.error("The OpenAI API account appears to have no available API credit or billing capacity. Check API billing and usage; ChatGPT subscriptions do not include API credit.")
                elif "model_not_found" in error_text or "does not exist" in error_text:
                    st.error("The configured OpenAI model is unavailable to this API project. Check OPENAI_MODEL and the model access on the OpenAI API account.")
                elif "rate_limit" in error_text or "429" in error_text:
                    st.error("The OpenAI API rate limit was reached. Wait briefly and try again; check usage limits if it continues.")
                else:
                    st.error("The AI assessment could not be generated. Check the OpenAI API key, API billing, model setting, and Streamlit app logs. Sensitive error details are not shown here.")
        saved_ai_review = st.session_state.get(ai_state_key)
        if isinstance(saved_ai_review, dict) and saved_ai_review.get("fingerprint") == ai_payload_fingerprint:
            st.markdown(saved_ai_review["text"])
            report_data["ai_product_assessment"] = saved_ai_review["text"]
        elif saved_ai_review:
            st.info("Your research inputs have changed since this AI review was generated. Generate a new assessment before saving an AI review with the current report.")
    report_frame = pd.DataFrame([{
        "Product": product, "Research Date": report_data["research_date"],
        "Selling Price ($)": report_data["selling_price"], "Product Cost ($)": report_data["product_cost"],
        "Shipping ($)": report_data["shipping"], "Fees ($)": report_data["fees"],
        "Advertising / sale ($)": report_data["advertising_per_sale"],
        "Returns allowance / sale ($)": report_data["returns_allowance_per_sale"],
        "Other variable costs / sale ($)": report_data["other_variable_costs_per_sale"],
        "Total variable cost / sale ($)": report_data["total_variable_cost_per_sale"],
        "Target margin (%)": report_data["target_margin_percent"],
        "Target selling price ($)": report_data["target_selling_price"],
        "Estimated Profit ($)": report_data["estimated_profit"], "Estimated Margin (%)": report_data["estimated_margin_percent"],
        "Competitors Entered": report_data["competitors_entered"],
        "Average Entered Competitor Price ($)": report_data["average_entered_competitor_price"],
        "Google Trends Interest": report_data["google_trends_interest"],
        "Experimental Opportunity Estimate": report_data["experimental_opportunity_estimate"],
        "Data Status": report_data["data_status"],
    }])
    st.subheader("Your research report")
    st.dataframe(report_frame, use_container_width=True, hide_index=True)
    safe_filename = quote_plus(product).replace("+", "_")[:60] or "product"
    d1, d2, d3 = st.columns(3)
    with d1:
        st.download_button("Download PDF report", build_pdf_report(report_data), file_name=f"ProductPulse_{safe_filename}_Report.pdf", mime="application/pdf", use_container_width=True)
    with d2:
        st.download_button("Download CSV report", safe_csv_export(report_frame), file_name=f"ProductPulse_{safe_filename}_Report.csv", mime="text/csv", use_container_width=True)
    with d3:
        st.download_button("Download JSON report", json.dumps(report_data, indent=2), file_name=f"ProductPulse_{safe_filename}_Report.json", mime="application/json", use_container_width=True)
    active_subscription = get_subscription()
    paid_member = premium_features_available(active_subscription)
    reports_this_month = None
    if not paid_member:
        saved_reports_for_quota = load_reports()
        if saved_reports_for_quota is None:
            st.warning(
                "We couldn't verify your saved-report history, so Free-plan saving is paused. "
                "You can still download this report and try again later."
            )
        else:
            current_month = date.today().strftime("%Y-%m")
            reports_this_month = sum(
                1 for saved in saved_reports_for_quota
                if str(saved.get("created_at", "")).startswith(current_month)
            )
            st.caption(f"Free plan: {reports_this_month}/2 reports saved this month.")
    if st.button("Save this research to my account", type="primary", use_container_width=True):
        if not paid_member and reports_this_month is None:
            st.error("Your saved-report history could not be checked, so this report was not saved. Please try again later.")
        elif not paid_member and reports_this_month >= 2:
            st.warning("You've reached the Free plan's 2 saved reports for this month. Upgrade to Premium for unlimited saved reports.")
            st.button("View Premium plans", type="primary", on_click=navigate_to, args=("Plans & billing",))
        else:
            try:
                save_report(product, report_data)
                st.success("Your research report, including its tag, notes, and any generated AI assessment, has been saved to your account.")
                st.rerun()
            except Exception:
                st.error("Could not save the report. Check that the Supabase schema is applied and your account has insert permission.")

# ---------- Product watchlist ----------
elif page == "Product watchlist":
    st.markdown(
        '<div class="pp-hero"><div class="pp-eyebrow">PREMIUM PRODUCT WATCHLIST</div><h1>Keep promising ideas on your radar.</h1><p>Track products you may want to research, with target prices and notes to guide your next review.</p></div>',
        unsafe_allow_html=True,
    )
    watchlist_access = premium_features_available(get_subscription())
    if not watchlist_access:
        st.info("Product watchlists are a Premium feature.")
        st.button("Explore Premium", type="primary", on_click=navigate_to, args=("Plans & billing",), key="watchlist_upgrade")
    else:
        st.subheader("Add a product to your watchlist")
        with st.form("watchlist_add_form", clear_on_submit=True):
            watch_product = st.text_input("Product or product idea", placeholder="Example: compact walking pad", max_chars=120)
            watch_target = st.number_input("Target price to watch (optional, USD)", min_value=0.0, value=0.0, step=1.0)
            watch_notes = st.text_area("Notes (optional)", placeholder="Why it interests you, supplier to check, next research step…", max_chars=1000)
            watch_submit = st.form_submit_button("Add to watchlist", type="primary", use_container_width=True)
        if watch_submit:
            if not watch_product.strip():
                st.warning("Enter a product name.")
            else:
                try:
                    existing_watchlist = load_watchlist()
                    if existing_watchlist is None:
                        st.warning("Your watchlist is temporarily unavailable, so we couldn't check for duplicates. Please try again later.")
                    elif any(str(item.get("product", "")).strip().lower() == watch_product.strip().lower() for item in existing_watchlist):
                        st.warning("That product is already on your watchlist.")
                    else:
                        add_watchlist_item(watch_product, watch_target, watch_notes)
                        st.success("Product added to your watchlist.")
                        st.rerun()
                except Exception:
                    st.error("Could not add this product. Confirm the watchlist database migration has been applied.")
        st.divider()
        st.subheader("Your watchlist")
        watch_items = load_watchlist()
        if watch_items is None:
            st.warning("Your watchlist is temporarily unavailable. A loading problem does not mean your items were deleted.")
        elif not watch_items:
            st.caption("Your watchlist is empty. Add a product above to keep it on your radar.")
        else:
            st.caption(f"{len(watch_items)} product(s) you're tracking.")
            for watch_item in watch_items:
                left, right = st.columns([5, 1])
                left.markdown(f"**{watch_item.get('product', 'Untitled product')}**")
                target = watch_item.get("target_price")
                if target is not None:
                    left.caption(f"Target price: ${float(target):,.2f}")
                if watch_item.get("notes"):
                    left.write(watch_item["notes"])
                right.caption(str(watch_item.get("created_at", ""))[:10])
                if right.button("Remove", key=f"remove_watch_{watch_item['id']}"):
                    try:
                        delete_watchlist_item(watch_item["id"])
                        st.rerun()
                    except Exception:
                        st.error("Could not remove this watchlist item.")
                st.divider()

# ---------- Saved reports ----------
elif page == "Saved reports":
    st.markdown(
        '<div class="pp-hero"><div class="pp-eyebrow">YOUR PRODUCT RESEARCH LIBRARY</div><h1>Keep every decision organized.</h1><p>Revisit your assumptions, review estimated unit economics, and export reports when you need them.</p></div>',
        unsafe_allow_html=True,
    )
    st.markdown('<div class="pp-section-label">SAVED RESEARCH</div>', unsafe_allow_html=True)
    st.title("Your research library")
    st.write("Find, review, and export the product research you've saved.")
    reports = load_reports()
    if reports is None:
        st.warning("Saved research is temporarily unavailable. Your library may not be empty; try again later.")
    elif not reports:
        st.info("Your library is empty. Start a research session and save your first product report here.")
        st.button("Start researching", type="primary", on_click=navigate_to, args=("Research",))
    else:
        report_products = sorted({
            str(item.get("product", "")).strip()
            for item in reports if item.get("product")
        })
        total_reports = len(reports)
        total_products = len(report_products)
        newest_date = str(reports[0].get("created_at", ""))[:10] if reports else "—"
        m1, m2, m3 = st.columns(3)
        m1.metric("Reports in library", total_reports)
        m2.metric("Products researched", total_products)
        m3.metric("Most recent report", newest_date or "—")

        st.divider()
        st.markdown('<div class="pp-section-label">FIND A REPORT</div>', unsafe_allow_html=True)
        search_col, sort_col = st.columns([2, 1])
        with search_col:
            report_search = st.text_input(
                "Search your reports",
                placeholder="Search by product name…",
                label_visibility="collapsed",
                key="saved_report_search",
            )
        with sort_col:
            report_sort = st.selectbox(
                "Sort reports",
                ["Newest first", "Oldest first", "Product A–Z"],
                label_visibility="collapsed",
                key="saved_report_sort",
            )

        filtered_reports = [
            item for item in reports
            if report_search.strip().lower() in str(item.get("product", "")).lower()
        ]
        if report_sort == "Oldest first":
            filtered_reports = list(reversed(filtered_reports))
        elif report_sort == "Product A–Z":
            filtered_reports = sorted(filtered_reports, key=lambda item: str(item.get("product", "")).lower())

        available_groups = sorted({str((item.get("report") or {}).get("research_group", "")).strip() for item in reports if str((item.get("report") or {}).get("research_group", "")).strip()})
        selected_group = st.selectbox("Filter by research group", ["All groups"] + available_groups, key="saved_report_group_filter")
        if selected_group != "All groups":
            filtered_reports = [item for item in filtered_reports if str((item.get("report") or {}).get("research_group", "")).strip() == selected_group]
        st.caption(f"Showing {len(filtered_reports)} of {total_reports} saved reports.")
        if not filtered_reports:
            st.info("No saved reports match that search. Try a shorter product name.")
        for index, item in enumerate(filtered_reports):
            report = item.get("report", {}) or {}
            product_label = str(item.get("product") or report.get("product") or "Untitled product")
            created = str(item.get("created_at", ""))[:10] or str(report.get("research_date", "Date unavailable"))
            profit_value = report.get("estimated_profit")
            margin_value = report.get("estimated_margin_percent")
            with st.expander(f"{product_label}  ·  {created}", expanded=False):
                metric_cols = st.columns(3)
                metric_cols[0].metric(
                    "Estimated profit / sale",
                    f"${float(profit_value):,.2f}" if isinstance(profit_value, (int, float)) else "—",
                )
                metric_cols[1].metric(
                    "Estimated margin",
                    f"{float(margin_value):.1f}%" if isinstance(margin_value, (int, float)) else "—",
                )
                metric_cols[2].metric(
                    "Competitors entered",
                    str(report.get("competitors_entered", "—")),
                )
                if report.get("research_group"):
                    st.caption("Group: " + str(report.get("research_group")))
                if report.get("research_notes"):
                    st.write("**Your notes:** " + str(report.get("research_notes")))
                if report.get("ai_product_assessment"):
                    with st.expander("Saved AI product assessment"):
                        st.markdown(str(report.get("ai_product_assessment")))
                st.caption("These are saved estimates based on the information entered at the time of research.")
                st.json(report, expanded=False)
                st.download_button(
                    "Download report (JSON)",
                    json.dumps(report, indent=2),
                    file_name=f"ProductPulse_{quote_plus(product_label).replace('+', '_')[:50] or 'report'}.json",
                    mime="application/json",
                    key=f"saved_report_download_{index}_{item.get('id', index)}",
                    use_container_width=True,
                )
                confirm_delete_report = st.checkbox(
                    "I understand this permanently deletes this saved report",
                    key=f"confirm_delete_report_{item.get('id', index)}",
                )
                if confirm_delete_report and st.button(
                    "Delete saved report",
                    type="secondary",
                    key=f"delete_saved_report_{item.get('id', index)}",
                ):
                    try:
                        delete_report(item["id"])
                        st.success("Saved report deleted.")
                        st.rerun()
                    except Exception:
                        st.error("Could not delete this report. Check your account permissions and try again.")


# ---------- Product comparison ----------
elif page == "Product comparison":
    st.title("Compare product ideas")
    comparison_subscription = get_subscription()
    comparison_premium = premium_features_available(comparison_subscription)
    comparison_limit = 8 if comparison_premium else 2
    st.write("Compare product candidates using supplier costs, competitor observations, demand signals, and estimated unit economics.")
    st.caption("Free: compare up to 2 candidates. Premium: compare up to 8 candidates and compare saved research reports side by side.")
    candidates = load_comparison_candidates()

    with st.form("comparison_candidate_form", clear_on_submit=True):
        st.subheader("Add a product candidate")
        candidate_name = st.text_input("Product name", placeholder="Example: compact walking pad", max_chars=120)
        a1, a2, a3 = st.columns(3)
        with a1:
            candidate_price = st.number_input("Expected selling price (USD)", min_value=0.0, value=0.0, step=1.0)
            candidate_supplier = st.number_input("Supplier / product cost (USD)", min_value=0.0, value=0.0, step=1.0)
        with a2:
            candidate_shipping = st.number_input("Shipping / fulfillment (USD)", min_value=0.0, value=0.0, step=1.0)
            candidate_fees = st.number_input("Marketplace / payment fees (USD)", min_value=0.0, value=0.0, step=1.0)
        with a3:
            candidate_ads = st.number_input("Advertising per sale (USD)", min_value=0.0, value=0.0, step=1.0)
            candidate_comp_price = st.number_input("Average competitor price (optional, USD)", min_value=0.0, value=0.0, step=1.0)
        cost4, cost5 = st.columns(2)
        with cost4:
            candidate_returns = st.number_input("Returns / damage allowance per sale (USD)", min_value=0.0, value=0.0, step=1.0)
        with cost5:
            candidate_other_costs = st.number_input("Other variable costs per sale (USD)", min_value=0.0, value=0.0, step=1.0)
        b1, b2 = st.columns(2)
        with b1:
            candidate_demand = st.slider(
                "Demand research rating (0–100; 50 = neutral)",
                0, 100, 50, 5,
                help="Your assessment of available keyword, trend, review, and customer evidence. This is not measured sales.",
            )
            demand_reviewed = st.checkbox(
                "I reviewed the available demand signals and intentionally selected this rating.",
                value=False,
            )
        with b2:
            candidate_competition = st.slider(
                "Competition favorability rating (0–100; 50 = neutral)",
                0, 100, 50, 5,
                help="Your judgment after reviewing competing listings. Higher means more favorable.",
            )
            competition_reviewed = st.checkbox(
                "I reviewed competing listings and intentionally selected this rating.",
                value=False,
            )
        add_candidate = st.form_submit_button("Add to comparison", type="primary", use_container_width=True)

    if add_candidate:
        if candidates is None:
            st.warning("Saved product comparisons are temporarily unavailable, so we couldn't verify your current comparison or plan limit. Please try again later.")
        else:
            missing_assessments = missing_comparison_assessments(
                demand_reviewed, competition_reviewed
            )
            if not candidate_name.strip():
                st.warning("Enter a product name.")
            elif candidate_price <= 0 or candidate_supplier <= 0:
                st.warning("Enter a selling price and supplier cost greater than zero.")
            elif missing_assessments:
                st.warning(
                    "Before saving, review the available "
                    + " and ".join(missing_assessments)
                    + " information and intentionally select each rating."
                )
            elif len(candidates) >= comparison_limit:
                st.warning(f"Your current plan allows {comparison_limit} comparison candidates. Premium unlocks up to 8 products at once.")
                st.button("Explore Premium comparisons", type="primary", on_click=navigate_to, args=("Plans & billing",), key="comparison_upgrade_limit")
            elif any(x["name"].strip().lower() == candidate_name.strip().lower() for x in candidates):
                st.warning("That product is already in this comparison. Remove it first if you want to replace its figures.")
            else:
                try:
                    save_comparison_candidate({
                        "name": candidate_name.strip(),
                        "selling_price": float(candidate_price),
                        "supplier_cost": float(candidate_supplier),
                        "shipping": float(candidate_shipping),
                        "fees": float(candidate_fees),
                        "ads": float(candidate_ads),
                        "returns_cost": float(candidate_returns),
                        "other_costs": float(candidate_other_costs),
                        "competitor_price": float(candidate_comp_price) if candidate_comp_price > 0 else None,
                        "demand_rating": int(candidate_demand),
                        "competition_rating": int(candidate_competition),
                    })
                    st.success(f"Saved {candidate_name.strip()} to your account comparison.")
                    st.rerun()
                except Exception:
                    st.error("Could not save this product. Check that the comparison table is available and your account has permission.")

    candidates = load_comparison_candidates()
    if candidates is None:
        st.warning("Saved product comparisons are temporarily unavailable. A loading problem does not mean your candidates were deleted.")
    elif not candidates:
        st.caption("Your comparison is empty. Add at least two products to see which has the strongest estimated profile.")
    else:
        comparison_rows = []
        for item in candidates:
            total_cost = (item["supplier_cost"] + item["shipping"] + item["fees"] + item["ads"]
                          + item["returns_cost"] + item["other_costs"])
            profit_each = item["selling_price"] - total_cost
            margin_each = profit_each / item["selling_price"] * 100 if item["selling_price"] else 0
            if item["competitor_price"] is None:
                price_position = None
            else:
                price_position = max(0, min(100, 50 + ((item["competitor_price"] - item["selling_price"]) / item["competitor_price"]) * 100))
            signals = [(max(0, min(100, margin_each * 2)), 0.40),
                       (item["demand_rating"], 0.30),
                       (item["competition_rating"], 0.20)]
            if price_position is not None:
                signals.append((price_position, 0.10))
            score = round(sum(v * w for v, w in signals) / sum(w for _, w in signals))
            comparison_rows.append({
                "Product": item["name"],
                "Selling price (USD)": item["selling_price"],
                "Total variable cost (USD)": round(total_cost, 2),
                "Profit / sale (USD)": round(profit_each, 2),
                "Margin (%)": round(margin_each, 1),
                "Competitor avg. (USD)": item["competitor_price"],
                "Demand rating": item["demand_rating"],
                "Competition rating": item["competition_rating"],
                "Planning score (/100)": score,
            })

        comparison_df = pd.DataFrame(comparison_rows).sort_values(
            ["Planning score (/100)", "Profit / sale (USD)"], ascending=False
        ).reset_index(drop=True)
        st.divider()
        st.subheader("Side-by-side results")
        st.dataframe(comparison_df, use_container_width=True, hide_index=True)
        st.caption("Planning score weights: estimated margin 40%, your demand rating 30%, your competition rating 20%, and competitor price positioning 10% when entered. Missing competitor pricing is excluded and remaining weights are rescaled. This is a prioritization aid, not a forecast.")
        best = comparison_df.iloc[0]
        st.metric(
            comparison_score_label(len(comparison_df)),
            str(best["Product"]),
            f'{int(best["Planning score (/100)"])}/100',
        )
        if len(comparison_df) < 2:
            st.info("Add another product to make a meaningful side-by-side comparison. This single-product score is not a ranking.")
        else:
            st.bar_chart(comparison_df.set_index("Product")[["Planning score (/100)"]])
        st.download_button(
            "Download comparison (CSV)",
            safe_csv_export(comparison_df),
            file_name="ProductPulse_Product_Comparison.csv",
            mime="text/csv",
            use_container_width=True,
        )
        st.subheader("Manage comparison")
        for candidate_index, item in enumerate(list(candidates)):
            left, right = st.columns([4, 1])
            left.write(f'**{item["name"]}**')
            left.caption(f'Selling price: {item["selling_price"]:,.2f} USD · Supplier: {item["supplier_cost"]:,.2f} USD')
            if right.button("Remove", key=f"remove_comparison_{item['id']}"):
                try:
                    delete_comparison_candidate(item["id"])
                    st.rerun()
                except Exception:
                    st.error("Could not remove that product from your saved comparison.")
        if st.button("Clear all comparison products", type="secondary"):
            try:
                clear_comparison_candidates()
                st.rerun()
            except Exception:
                st.error("Could not clear your saved comparison.")


    st.divider()
    st.subheader("Compare saved research reports")
    saved_for_comparison = load_reports()
    if saved_for_comparison is None:
        st.warning("Saved reports are temporarily unavailable, so saved-report comparisons cannot be loaded right now.")
    else:
        latest_by_product = {}
        for saved_item in saved_for_comparison:
            saved_name = str(saved_item.get("product", "")).strip()
            if saved_name and saved_name not in latest_by_product:
                latest_by_product[saved_name] = saved_item.get("report", {}) or {}
        saved_product_names = sorted(latest_by_product)
        if not saved_product_names:
            st.caption("Save research reports first; they will appear here for side-by-side comparison.")
        else:
            selected_count = min(comparison_limit, len(saved_product_names))
            selected_saved_products = st.multiselect(
                "Choose saved products to compare",
                options=saved_product_names,
                default=saved_product_names[:selected_count],
                max_selections=comparison_limit,
                key="saved_report_product_compare",
            )
            if len(selected_saved_products) >= 2:
                saved_compare_rows = []
                for saved_name in selected_saved_products:
                    saved_data = latest_by_product[saved_name]
                    saved_compare_rows.append({
                        "Product": saved_name,
                        "Trends interest (relative /100)": saved_data.get("google_trends_interest"),
                        "Competitor listings entered": saved_data.get("competitors_entered", 0),
                        "Average entered competitor price ($)": saved_data.get("average_entered_competitor_price"),
                        "Estimated profit / sale ($)": saved_data.get("estimated_profit"),
                        "Estimated margin (%)": saved_data.get("estimated_margin_percent"),
                        "Opportunity heuristic (/100)": saved_data.get("experimental_opportunity_estimate"),
                        "Research group": saved_data.get("research_group", ""),
                    })
                saved_compare_df = pd.DataFrame(saved_compare_rows)
                st.dataframe(saved_compare_df, use_container_width=True, hide_index=True)
                st.download_button("Download saved-report comparison (CSV)", safe_csv_export(saved_compare_df), file_name="ProductPulse_Saved_Research_Comparison.csv", mime="text/csv", use_container_width=True)
                st.caption("Each row uses the latest saved report for that product. Google Trends is relative interest; competitor prices are manually entered; profitability and opportunity values are estimates. Missing values are not zero.")
            elif len(saved_product_names) == 1:
                st.info("Save at least one more distinct product report to compare saved research.")
            if not comparison_premium:
                st.caption("Premium unlocks saved-report comparisons for up to 8 products at once.")
                st.button("Unlock Premium comparison", type="primary", on_click=navigate_to, args=("Plans & billing",), key="saved_compare_upgrade")


# ---------- Plans and billing ----------
elif page == "Plans & billing":
    st.markdown("<div class=\"pp-hero\"><div class=\"pp-eyebrow\">PRODUCTPULSE PREMIUM</div><h1>Turn product research into a clearer decision.</h1><p>Premium brings your demand, competition, and unit economics together—with AI analysis and a research library built for repeat decisions.</p></div>", unsafe_allow_html=True)
    st.write("Free early access is open while we validate the product. Paid subscriptions are not currently available until billing, legal, and customer-support checks are complete.")
    subscription = get_subscription()
    paid = premium_active(subscription)
    monthly_price_id = st.secrets.get("STRIPE_PRICE_ID_MONTHLY", "")
    annual_price_id = st.secrets.get("STRIPE_PRICE_ID_YEARLY", "")
    monthly_display = st.secrets.get("PREMIUM_MONTHLY_DISPLAY", "$14.99/month")
    annual_display = st.secrets.get("PREMIUM_YEARLY_DISPLAY", "$149.99/year")
    stripe_ready = bool(
        stripe_secret()
        and (monthly_price_id or annual_price_id)
        and str(st.secrets.get("STRIPE_BILLING_READY", "false")).lower() == "true"
        and str(st.secrets.get("LEGAL_PAGES_APPROVED", "false")).lower() == "true"
        and st.secrets.get("SUPPORT_EMAIL", "").strip()
        and str(st.secrets.get("PUBLIC_BETA_MODE", "true")).lower() != "true"
    )

    if paid:
        st.success("Premium subscription active")
        st.caption("Your subscription status is synchronized from Stripe. Changes may take a short time to appear after checkout or cancellation.")
        if subscription.get("current_period_end"):
            st.write("Current period ends:", str(subscription["current_period_end"])[:10])
        if subscription.get("cancel_at_period_end"):
            st.info("Your subscription is set to cancel at the end of the current billing period.")
        if subscription.get("stripe_customer_id") and stripe_secret():
            if st.button("Manage subscription", type="primary", use_container_width=True):
                try:
                    st.session_state.checkout_url = create_billing_portal(subscription["stripe_customer_id"])
                except Exception:
                    st.error("The billing portal could not be opened. Check your Stripe configuration.")
            if st.session_state.checkout_url:
                st.link_button("Continue to secure Stripe billing portal", st.session_state.checkout_url, use_container_width=True)
    else:
        st.info("You are currently on the Free plan.")
        st.markdown("### Choose your research workspace")
        plan_free, plan_premium = st.columns(2)
        with plan_free:
            st.markdown('<div class="pp-card"><div class="pp-step">FREE · $0</div><h3>Start researching</h3><p>Core product research, cost calculator, manually entered competitor tracker, Google Trends signal when available, downloads, 2 saved reports/month, and comparisons for up to 2 products.</p></div>', unsafe_allow_html=True)
        with plan_premium:
            st.markdown(f'<div class="pp-card"><div class="pp-step">PREMIUM · PLANNED</div><h3>{monthly_display} or {annual_display}</h3><p>Everything in Free, plus unlimited saved reports, saved product comparisons, a personal product watchlist, full searchable research history, and deeper AI product assessments. Compare up to 8 product ideas at once.</p></div>', unsafe_allow_html=True)
        st.caption("No card required. We're validating the workflow with early users before opening paid subscriptions.")
        beta_mode = str(st.secrets.get("PUBLIC_BETA_MODE", "true")).lower() == "true"
        if beta_mode:
            st.info("Premium subscriptions are not open during the beta. Premium features are temporarily previewable to beta users; planned pricing is not a live offer and may change.")
        if not beta_mode and not stripe_ready:
            st.warning("Premium checkout remains locked until the Stripe webhook has been deployed and tested, the customer-facing legal pages are finalized, and a support email is configured.")
            st.caption("Only after those launch checks pass should the owner set STRIPE_BILLING_READY=true and LEGAL_PAGES_APPROVED=true in Streamlit secrets.")
        if not beta_mode and stripe_ready:
            if monthly_price_id and st.button("Choose monthly Premium", type="primary", use_container_width=True):
                try:
                    st.session_state.checkout_url = create_checkout(monthly_price_id)
                except Exception as exc:
                    st.error("Checkout could not be created. Please try again later or contact ProductPulse support.")
            if annual_price_id and st.button("Choose annual Premium", use_container_width=True):
                try:
                    st.session_state.checkout_url = create_checkout(annual_price_id)
                except Exception as exc:
                    st.error("Checkout could not be created. Please try again later or contact ProductPulse support.")
            if st.session_state.checkout_url:
                st.link_button("Continue to secure Stripe checkout", st.session_state.checkout_url, use_container_width=True)
        if st.query_params.get("checkout") == "success":
            st.info("Stripe sent you back to ProductPulse. Your Premium status will appear after the signed webhook confirms your subscription. Refresh this page in a moment.")
        if st.query_params.get("checkout") == "cancelled":
            st.caption("Checkout was cancelled. You have not been charged.")

    st.divider()
    with st.expander("What is included in early access?"):
        st.write("Free includes the research workspace, manual competitor tracking, estimated unit economics, relative Google Trends signals when available, downloads, 2 saved reports per month, and comparisons for up to 2 candidates.")
        st.write("Premium is planned to include unlimited saved reports, persistent product comparisons, a personal product watchlist with target prices and notes, full searchable research history, comparisons of saved reports, and deeper AI analysis of strengths, weaknesses, risks, and validation steps. Compare up to 8 product ideas at once.")
        st.write("ProductPulse does not verify marketplace sales or supplier claims. Paid plans will be considered after the core workflow, customer support, legal documents, and payment processing have been tested.")
    st.subheader("Billing security")
    st.caption("Payments are processed by Stripe Checkout. ProductPulse does not store card numbers. Subscription access is based on webhook-synchronized subscription status.")
    st.caption("Premium access must not be enabled until the Stripe webhook has been deployed and test events have successfully updated the correct Supabase account.")

# ---------- Legal and support ----------
elif page == "Legal & support":
    st.title("Legal & support")
    st.write("Review the service information and contact the operator for help.")
    legal_dir = Path(__file__).resolve().parent / "legal"
    privacy_path = legal_dir / "PRIVACY_POLICY_DRAFT.md"
    terms_path = legal_dir / "TERMS_OF_SERVICE_DRAFT.md"
    st.warning("These are pre-launch legal drafts, not final legal policies. Business name and support email are filled in; other required details and legal review remain outstanding. Live payments must remain disabled until the documents are completed and reviewed.")
    privacy_text = privacy_path.read_text(encoding="utf-8") if privacy_path.exists() else "Privacy policy draft is not available."
    terms_text = terms_path.read_text(encoding="utf-8") if terms_path.exists() else "Terms of service draft is not available."
    privacy_tab, terms_tab, support_tab = st.tabs(["Privacy policy", "Terms of service", "Support"])
    with privacy_tab:
        st.markdown(privacy_text)
    with terms_tab:
        st.markdown(terms_text)
    with support_tab:
        st.subheader("Need help?")
        st.write("For account access, billing, data export, or deletion requests, contact the ProductPulse operator.")
        support_email = st.secrets.get("SUPPORT_EMAIL", "productpulse27483@gmail.com")
        if support_email:
            st.link_button("Email ProductPulse support", "mailto:" + support_email, use_container_width=True)
        else:
            st.info("Support email is not configured. Contact productpulse27483@gmail.com.")
        st.caption("Do not send passwords, card details, or other sensitive information in a support request.")

# ---------- Account ----------
elif page == "Account":
    st.title("Account")
    st.write("Manage your ProductPulse session.")
    st.text_input("Signed-in email", value=user_email or "", disabled=True)
    st.info("Your account uses Supabase authentication. To keep customer data private, row-level security must be enabled on both database tables.")
    st.button("Log out", type="primary", on_click=logout_user)

# ---------- Footer ----------
st.divider()
st.caption("ProductPulse AI · Early access. Research signals and calculations are estimates, not guarantees. Independently verify demand, suppliers, fees, marketplace policies, and all business costs before making a purchase decision.")
