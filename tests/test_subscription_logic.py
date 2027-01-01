from subscription_logic import (
    SUBSCRIPTION_UNAVAILABLE,
    premium_access_available,
    subscription_state,
)


def test_subscription_state_distinguishes_free_premium_and_unavailable():
    assert subscription_state(None) == "free"
    assert subscription_state({"status": "canceled"}) == "free"
    assert subscription_state({"status": "active"}) == "premium"
    assert subscription_state({"status": "trialing"}) == "premium"
    assert subscription_state(SUBSCRIPTION_UNAVAILABLE) == "unavailable"


def test_premium_access_requires_confirmed_entitlement_outside_beta():
    assert premium_access_available({"status": "active"}, beta_mode=False)
    assert premium_access_available({"status": "trialing"}, beta_mode=False)
    assert not premium_access_available({"status": "canceled"}, beta_mode=False)
    assert not premium_access_available(None, beta_mode=False)
    assert not premium_access_available(SUBSCRIPTION_UNAVAILABLE, beta_mode=False)
    assert premium_access_available(SUBSCRIPTION_UNAVAILABLE, beta_mode=True)


def test_app_preserves_subscription_lookup_failures_and_avoids_false_free_messages():
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
    loader = source.split("def get_subscription():", 1)[1].split("\ndef premium_active", 1)[0]

    assert "return SUBSCRIPTION_UNAVAILABLE" in loader
    assert "return None" not in loader
    assert 'subscription_state(active_subscription) == "unavailable"' in source
    assert 'subscription_state(watchlist_subscription) == "unavailable"' in source
    assert 'subscription_state(subscription) == "unavailable"' in source
    assert "billing actions are temporarily unavailable" in source.lower()


def test_unavailable_subscription_does_not_apply_free_report_or_comparison_prompts():
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")

    assert "report_access_unavailable" in source
    assert "disabled=report_access_unavailable" in source
    assert "comparison_access_unavailable" in source
    assert "disabled=comparison_access_unavailable" in source
    assert "if not comparison_premium and not comparison_access_unavailable:" in source
    assert "Your plan and billing status have not changed." in source
    assert "saving new reports is temporarily paused" in source
    assert "default=[] if comparison_access_unavailable else saved_product_names[:selected_count]" in source

