from pathlib import Path
import sys
import csv
from io import StringIO


import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from productpulse_logic import calculate_opportunity_estimate, calculate_unit_economics, calendar_month_bounds, comparison_score_label, research_widget_key, safe_csv_export


def test_streamlit_app_compiles():
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    compile(source, "app.py", "exec")


def test_customer_tables_have_row_level_security():
    sql = (ROOT / "supabase" / "schema.sql").read_text(encoding="utf-8")
    assert "alter table public.competitors enable row level security" in sql.lower()
    assert "alter table public.research_reports enable row level security" in sql.lower()
    assert "auth.uid()" in sql
    assert "alter column user_id set not null" in sql.lower()
    assert "Users can read their own reports" in sql
    assert "revoke all on table public.subscriptions from authenticated" in sql.lower()
    assert "grant select on public.subscriptions to authenticated" in sql.lower()
    assert "revoke all on table public.competitors, public.research_reports, public.subscriptions from anon" in sql.lower()



def test_every_customer_data_table_has_account_scoped_rls():
    sql = (ROOT / "supabase" / "schema.sql").read_text(encoding="utf-8").lower()
    ownership_policies = {
        "competitors": [
            "users can read their own competitors",
            "users can add their own competitors",
            "users can update their own competitors",
            "users can delete their own competitors",
        ],
        "research_reports": [
            "users can read their own reports",
            "users can add their own reports",
            "users can delete their own reports",
        ],
        "product_comparison_candidates": [
            "users can read their own comparison candidates",
            "users can add their own comparison candidates",
            "users can delete their own comparison candidates",
        ],
        "product_watchlist": [
            "users can read their own watchlist",
            "users can add their own watchlist items",
            "users can delete their own watchlist items",
        ],
        "subscriptions": ["users can read their own subscription"],
    }
    for table, policies in ownership_policies.items():
        assert f"alter table public.{table} enable row level security" in sql
        for policy in policies:
            assert policy in sql
    assert "using ((select auth.uid()) = user_id)" in sql
    assert "with check ((select auth.uid()) = user_id)" in sql


def test_subscription_webhook_verifies_stripe_signature():
    source = (ROOT / "supabase" / "functions" / "stripe-webhook" / "index.ts").read_text(encoding="utf-8")
    assert "constructEventAsync" in source
    assert "STRIPE_WEBHOOK_SECRET" in source
    assert "supabase_user_id" in source
    assert "customer.subscription.deleted" in source
    assert "checkout.session.async_payment_succeeded" in source
    assert "stripe.subscriptions.retrieve(eventSubscription.id)" in source
    assert 'apiVersion: "2026-11-18.endive"' in source


def test_free_and_paid_billing_paths_exist():
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    assert 'elif page == "Plans & billing"' in source
    assert "client.v1.checkout.sessions.create({" in source
    assert "client.v1.billing_portal.sessions.create({" in source
    assert "from stripe import StripeClient" in source
    assert "premium_active" in source
    assert "reports_this_month >= 2" in source
    assert 'st.secrets.get("STRIPE_BILLING_READY", "false")' in source
    assert 'st.secrets.get("LEGAL_PAGES_APPROVED", "false")' in source
    assert 'st.secrets.get("SUPPORT_EMAIL", "").strip()' in source


def test_customer_legal_drafts_are_present_and_marked_as_drafts():
    privacy = (ROOT / "legal" / "PRIVACY_POLICY_DRAFT.md").read_text(encoding="utf-8")
    terms = (ROOT / "legal" / "TERMS_OF_SERVICE_DRAFT.md").read_text(encoding="utf-8")
    assert "PRE-LAUNCH DRAFT" in privacy
    assert "PRE-LAUNCH DRAFT" in terms
    assert "ProductPulse AI" in privacy
    assert "productpulse27483@gmail.com" in privacy
    assert "productpulse27483@gmail.com" in terms
    assert "[BUSINESS ADDRESS — REQUIRED BEFORE PUBLIC LAUNCH]" in privacy
    assert "[MINIMUM USER AGE" in privacy
    assert "[STATE OR COUNTRY" in terms


def test_pdf_report_export_is_available():
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    assert "def build_pdf_report(report_data):" in source
    assert "Download PDF report" in source


def test_password_recovery_supports_token_hash_links_without_pkce_session():
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    assert 'auth_token_hash = st.query_params.get("token_hash")' in source
    assert 'supabase.auth.verify_otp({' in source
    assert '"token_hash": str(auth_token_hash)' in source
    assert '"type": auth_type' in source
    assert 'st.session_state.recovery_mode = recovery_type' in source
    assert 'auth_error_code = st.query_params.get("error_code")' in source


def test_auth_email_links_use_token_hash_and_signup_redirect():
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    assert 'supabase.auth.verify_otp({' in source
    assert '"token_hash": str(auth_token_hash)' in source
    assert '"email_redirect_to": APP_URL' in source
    confirmation = (ROOT / "supabase" / "templates" / "confirmation.html").read_text(encoding="utf-8")
    assert "{{ .RedirectTo }}/?token_hash={{ .TokenHash }}&type=email" in confirmation
    assert "{{ .SiteURL }}/?token_hash={{ .TokenHash }}&type=email" not in confirmation
    assert 'exchange_code_for_session' not in source


def test_research_calculator_includes_realistic_variable_costs_and_target_margin():
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    for field in ("ad_cost", "returns_cost", "other_costs", "total_unit_cost", "target_price"):
        assert field in source
    assert '"target_selling_price": round(target_price, 2)' in source


def test_auth_email_templates_use_one_time_token_hash_links():
    confirmation = (ROOT / "supabase" / "templates" / "confirmation.html").read_text(encoding="utf-8")
    recovery = (ROOT / "supabase" / "templates" / "recovery.html").read_text(encoding="utf-8")
    assert "token_hash={{ .TokenHash }}&type=email" in confirmation
    assert "token_hash={{ .TokenHash }}&type=recovery" in recovery
    assert "{{ .RedirectTo }}/?token_hash={{ .TokenHash }}&type=recovery" in recovery


def test_password_reset_returns_to_streamlit_app():
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    assert 'options={"redirect_to": APP_URL}' in source
    assert "Too many password-reset requests were made recently." in source
    assert 'st.error(f"We couldn\'t request a reset email: {exc}")' not in source


def test_product_comparison_is_persisted_with_account_scoped_rls():
    sql = (ROOT / "supabase" / "schema.sql").read_text(encoding="utf-8").lower()
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    assert "create table if not exists public.product_comparison_candidates" in sql
    assert "alter table public.product_comparison_candidates enable row level security" in sql
    assert "users can read their own comparison candidates" in sql
    assert "users can add their own comparison candidates" in sql
    assert "users can delete their own comparison candidates" in sql
    assert 'supabase.table("product_comparison_candidates")' in source
    assert 'elif page == "Product comparison"' in source
    assert "load_comparison_candidates()" in source


def test_paid_checkout_stays_disabled_during_free_beta():
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    assert 'st.secrets.get("PUBLIC_BETA_MODE", "true")' in source
    assert 'if beta_mode:' in source
    assert "Premium subscriptions are not open during the beta." in source



def test_incomplete_unit_economics_never_reports_partial_profit():
    result = calculate_unit_economics(
        selling_price=50,
        product_cost=0,
        shipping=5,
        fees=4,
        ad_cost=3,
        returns_cost=1,
        other_costs=2,
    )

    assert result["ready"] is False
    assert result["total_variable_cost_per_sale"] is None
    assert result["estimated_profit"] is None
    assert result["estimated_margin_percent"] is None
    assert result["break_even_selling_price"] is None
    assert result["target_selling_price"] is None


def test_complete_unit_economics_includes_all_entered_variable_costs():
    result = calculate_unit_economics(
        selling_price=50,
        product_cost=20,
        shipping=5,
        fees=4,
        ad_cost=3,
        returns_cost=1,
        other_costs=2,
        target_margin=30,
    )

    assert result["ready"] is True
    assert result["total_variable_cost_per_sale"] == 35
    assert result["estimated_profit"] == 15
    assert result["estimated_margin_percent"] == 30
    assert result["break_even_selling_price"] == 35
    assert result["target_selling_price"] == 50


def test_unit_economics_rejects_invalid_target_margin():
    with pytest.raises(ValueError):
        calculate_unit_economics(
            selling_price=50,
            product_cost=20,
            target_margin=100,
        )


def test_reports_mark_unavailable_signals_as_unavailable_not_zero():
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    assert '"google_trends_interest": trends_score if not trend_series.empty else None' in source
    assert 'opportunity_score = opportunity["score"]' in source
    assert '"total_variable_cost_per_sale": round(total_unit_cost, 2) if calculator_ready else None' in source
    assert '"estimated_profit": round(profit, 2) if calculator_ready else None' in source


def test_premium_pricing_and_watchlist_are_configured():
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    sql = (ROOT / "supabase" / "schema.sql").read_text(encoding="utf-8").lower()
    assert "$14.99/month" in source
    assert "$149.99/year" in source
    assert "product watchlist" in source.lower()
    assert 'supabase.table("product_watchlist")' in source
    assert "create table if not exists public.product_watchlist" in sql
    assert "alter table public.product_watchlist enable row level security" in sql
    assert "users can read their own watchlist" in sql
    assert "users can add their own watchlist items" in sql
    assert "users can delete their own watchlist items" in sql


def test_saved_research_history_is_not_limited_to_first_50_reports():
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    assert ".range(offset, offset + page_size - 1).execute()" in source
    assert ".limit(50).execute()" not in source
    assert "paid_member = premium_features_available(active_subscription)" in source


def test_privacy_and_terms_disclose_optional_openai_ai_processing():
    privacy = (ROOT / "legal" / "PRIVACY_POLICY_DRAFT.md").read_text(encoding="utf-8").lower()
    terms = (ROOT / "legal" / "TERMS_OF_SERVICE_DRAFT.md").read_text(encoding="utf-8").lower()
    assert "openai" in privacy
    assert "research notes" in privacy
    assert "competitor observations" in privacy
    assert "openai" in terms
    assert "ai-generated assessments" in terms


def test_product_comparisons_include_returns_and_other_variable_costs():
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    sql = (ROOT / "supabase" / "schema.sql").read_text(encoding="utf-8").lower()
    assert "returns_cost numeric(12,2)" in sql
    assert "other_costs numeric(12,2)" in sql
    assert '"returns_cost": float(candidate_returns)' in source
    assert '"other_costs": float(candidate_other_costs)' in source
    assert "returns_cost, other_costs, competitor_price" in source
    assert '+ item["returns_cost"] + item["other_costs"]' in source


def test_placeholder_openai_secret_is_not_treated_as_configured():
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    assert '"your_openai_api_key"' in source
    assert "ai_key_is_placeholder" in source
    assert "a placeholder value does not activate AI" in source


def test_ai_errors_give_safe_actionable_guidance_without_echoing_secrets():
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    assert "OpenAI rejected the API key" in source
    assert "no available API credit or billing capacity" in source
    assert "configured OpenAI model is unavailable" in source
    assert "Sensitive error details are not shown here" in source


def test_saved_report_deletion_is_scoped_to_the_signed_in_user():
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    assert "def delete_report(report_id):" in source
    assert '.delete().eq("user_id", user_id).eq("id", report_id).execute()' in source
    assert "I understand this permanently deletes this saved report" in source
    assert '"Delete saved report"' in source



def test_google_trends_unavailability_is_not_reported_as_zero():
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    assert "trends_score = None" in source
    assert "return None, pd.DataFrame()" in source
    assert "Demand remains unverified." in source


def test_ai_review_requires_explicit_per_request_openai_data_consent():
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    assert 'with st.form("ai_review_consent_form", clear_on_submit=True):' in source
    assert "if generate_ai_review and not ai_data_consent:" in source
    assert "Confirm the data-sharing notice before generating an AI assessment." in source
    assert "disabled=not ai_data_consent" not in source
    assert "current product research (including notes, price/cost assumptions, and available Google Trends data)" in source
    assert "Do not put personal or confidential information in research notes." in source


def test_ai_review_is_not_reused_after_research_inputs_change():
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    assert "ai_payload_fingerprint" in source
    assert 'saved_ai_review.get("fingerprint") == ai_payload_fingerprint' in source
    assert "Generate a new assessment before saving an AI review with the current report." in source



def test_competitor_bootstrap_schema_matches_live_primary_key_type():
    sql = (ROOT / "supabase" / "schema.sql").read_text(encoding="utf-8").lower()
    competitors_table = sql.split("create table if not exists public.competitors", 1)[1].split(");", 1)[0]
    assert "id bigint generated by default as identity primary key" in competitors_table



def test_supabase_secret_api_key_is_rejected_for_the_app_client():
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    assert 'if supabase_key.startswith("sb_secret_"):' in source
    assert "Use the Supabase publishable/anon key in Streamlit, never the secret/service-role key." in source

def test_csv_exports_escape_formula_like_text_and_preserve_numeric_values():
    class FakeDataFrame:
        columns = ["Product", "Cost"]

        def to_dict(self, orient):
            assert orient == "records"
            return [
                {"Product": "=1+1", "Cost": -1.5},
                {"Product": "  +SUM(1,2)", "Cost": 0.0},
                {"Product": "\t=1+1", "Cost": 12.0},
                {"Product": "walking pad", "Cost": 4.5},
                {"Product": "-seller", "Cost": 8.0},
                {"Product": "", "Cost": 1.0},
                {"Product": None, "Cost": 2.0},
            ]

    exported = safe_csv_export(FakeDataFrame())
    rows = list(csv.DictReader(StringIO(exported)))

    assert rows[0]["Product"].startswith("'=")
    assert rows[1]["Product"].startswith("'  +")
    assert rows[2]["Product"].startswith("'\t=")
    assert rows[3]["Product"] == "walking pad"
    assert rows[4]["Product"].startswith("'-")
    assert rows[5]["Product"] == ""
    assert rows[6]["Product"] == ""
    assert rows[0]["Cost"] == "-1.5"


def test_every_productpulse_csv_download_uses_safe_export():
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    assert source.count("safe_csv_export(") == 3
    assert ".to_csv(index=False)" not in source



def test_stripe_checkout_errors_do_not_expose_provider_details():
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    assert 'st.error(f"Checkout could not be created: {exc}")' not in source
    safe_message = "Checkout could not be created. Please try again later or contact ProductPulse support."
    assert source.count(safe_message) == 2



def test_logout_clears_account_specific_session_and_widget_state():
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    assert "def logout_user():" in source
    assert "st.session_state.clear()" in source
    assert 'st.button("Log out", use_container_width=True, on_click=logout_user)' in source
    assert 'st.button("Log out", type="primary", on_click=logout_user)' in source
    assert "st.session_state.checkout_url = None" not in source



def test_research_inputs_are_bounded_and_stylesheet_newlines_are_valid():
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    stylesheet = source.split("<style>", 1)[1].split("</style>", 1)[0]

    assert r"\n" not in stylesheet
    assert 'value=st.session_state.active_product[:120]' in source
    assert 'st.session_state.active_product = product_entry.strip()[:120]' in source
    assert 'brand = st.text_input("Competitor brand or seller", max_chars=100, key=research_key("competitor_brand"))' in source
    assert 'max_chars=60, key=research_key("research_group_tag")' in source
    assert 'height=80, max_chars=1500)' in source
    assert 'candidate_name = st.text_input("Product name", placeholder="Example: compact walking pad", max_chars=120)' in source
    assert 'watch_product = st.text_input("Product or product idea", placeholder="Example: compact walking pad", max_chars=120)' in source


def test_github_actions_use_read_only_permissions_and_node24_actions():
    for workflow_name in ("ci.yml", "python-check.yml"):
        workflow = (ROOT / ".github" / "workflows" / workflow_name).read_text(encoding="utf-8")
        assert "permissions:\n  contents: read\n" in workflow
        assert "uses: actions/checkout@v7\n        with:\n          persist-credentials: false" in workflow
        assert "uses: actions/setup-python@v7" in workflow


def test_comparison_candidates_require_explicit_review_of_both_ratings():
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    assert "missing_comparison_assessments(" in source
    assert "demand_reviewed, competition_reviewed" in source
    assert "I reviewed the available demand signals and intentionally selected this rating." in source
    assert "I reviewed competing listings and intentionally selected this rating." in source
    assert "Before saving, review the available " in source


def test_missing_comparison_assessments_reports_only_unconfirmed_inputs():
    from productpulse_logic import missing_comparison_assessments

    assert missing_comparison_assessments(False, False) == ["demand", "competition"]
    assert missing_comparison_assessments(True, False) == ["competition"]
    assert missing_comparison_assessments(False, True) == ["demand"]
    assert missing_comparison_assessments(True, True) == []



def test_unreviewed_competition_rating_is_excluded_from_opportunity_estimate():
    result = calculate_opportunity_estimate(
        trends_interest=80,
        estimated_margin_percent=30,
        competition_assessment=None,
    )

    assert result["score"] == 69
    assert result["signal_count"] == 2
    assert result["signals"] == ["demand", "unit_economics"]


def test_opportunity_estimate_requires_at_least_two_available_signals():
    result = calculate_opportunity_estimate(
        trends_interest=80,
        competition_assessment=None,
    )

    assert result == {
        "score": None,
        "signal_count": 1,
        "signals": ["demand"],
    }


def test_reviewed_competition_rating_can_contribute_to_opportunity_estimate():
    result = calculate_opportunity_estimate(
        trends_interest=80,
        estimated_margin_percent=30,
        competition_assessment=50,
    )

    assert result["score"] == 65
    assert result["signal_count"] == 3
    assert result["signals"] == ["demand", "unit_economics", "competition"]


def test_research_opportunity_score_requires_explicit_competition_review():
    source = (ROOT / "app.py").read_text(encoding="utf-8")

    assert "research_competition_reviewed_" in source
    assert "competition_assessment=competition_score if competition_reviewed else None" in source
    assert '"competitive_assessment": competition_score if competition_reviewed else None' in source
    assert '"competitive_assessment_reviewed": bool(competition_reviewed)' in source



def test_single_product_comparison_is_not_labeled_as_highest_ranked():
    assert comparison_score_label(0) == "Current planning score (not ranked)"
    assert comparison_score_label(1) == "Current planning score (not ranked)"
    assert comparison_score_label(2) == "Highest current planning score"

    source = (ROOT / "app.py").read_text(encoding="utf-8")
    assert "comparison_score_label(len(comparison_df))" in source
    assert "This single-product score is not a ranking." in source



def test_research_widget_keys_are_stable_and_scoped_to_product_and_field():
    walking_pad_key = research_widget_key("Walking Pad", "selling_price")
    assert walking_pad_key == research_widget_key(" walking pad ", "selling_price")
    assert walking_pad_key != research_widget_key("Portable Blender", "selling_price")
    assert walking_pad_key != research_widget_key("Walking Pad", "product_cost")
    assert walking_pad_key.startswith("selling_price_")


def test_research_page_scopes_product_specific_inputs_and_ai_consent():
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    for field in (
        "competitor_brand",
        "competitor_price",
        "competitor_rating",
        "competitor_reviews",
        "competitor_marketplace",
        "selling_price_v2",
        "product_cost_v2",
        "shipping_v2",
        "fees_v2",
        "ad_cost_v2",
        "returns_cost_v2",
        "other_costs_v2",
        "target_margin",
        "competition_score",
        "research_group_tag",
        "research_notes_text",
    ):
        assert f'research_key("{field}")' in source
    assert 'ai_consent_key = research_widget_key(product, f"ai_data_consent_{ai_payload_fingerprint[:12]}")' in source
    assert "key=ai_consent_key" in source


def test_calendar_month_bounds_include_full_month_and_handle_year_rollover():
    from datetime import date

    assert calendar_month_bounds(date(2026, 12, 26)) == ("2026-12-01", "2027-01-01")
    assert calendar_month_bounds(date(2027, 2, 14)) == ("2027-02-01", "2027-03-01")


def test_free_report_quota_uses_exact_count_and_fails_closed():
    source = (ROOT / "app.py").read_text(encoding="utf-8")

    assert 'def count_reports_this_month()' in source
    assert "from postgrest import CountMethod" in source
    assert '.select("id")' in source
    assert '.count(CountMethod.EXACT)' in source
    assert '.head()' in source
    assert '.gte("created_at", month_start)' in source
    assert '.lt("created_at", next_month_start)' in source
    assert 'if report_count is None:' in source
    assert 'reports_this_month is None' in source
    assert "Saving is paused for now" in source
    assert '1 for saved in load_reports()' not in source


def test_free_report_quota_has_database_side_enforcement_migration():
    migration = (
        ROOT / "supabase" / "migrations" / "20261226_enforce_free_report_quota.sql"
    ).read_text(encoding="utf-8").lower()

    assert "create table if not exists public.productpulse_settings" in migration
    assert "public_beta_mode boolean not null default true" in migration
    assert "alter table public.productpulse_settings enable row level security" in migration
    assert "revoke all on table public.productpulse_settings from public, anon, authenticated, service_role" in migration
    assert "revoke all on function public.enforce_free_research_report_limit() from public, anon, authenticated, service_role" in migration
    assert "if beta_mode is null then" in migration
    assert "security definer" in migration
    assert "set search_path = ''" in migration
    assert "auth.uid() is null or auth.uid() <> new.user_id" in migration
    assert "pg_advisory_xact_lock" in migration
    assert "new.created_at := pg_catalog.clock_timestamp()" in migration
    assert "date_trunc('month', new.created_at)" in migration
    assert "subscription_status in ('active', 'trialing')" in migration
    assert "existing_reports >= 2" in migration
    assert "before insert on public.research_reports" in migration


def test_supabase_postgrest_exact_count_dependency_is_available_when_installed():
    try:
        from postgrest import CountMethod
    except ImportError:
        pytest.skip("The lightweight syntax workflow does not install app dependencies.")

    assert CountMethod.exact.value == "exact"
