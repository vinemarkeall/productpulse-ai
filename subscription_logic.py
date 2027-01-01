"""Pure subscription-state helpers for ProductPulse AI.

A database lookup failure must remain distinct from a confirmed account with no
subscription. Keep these helpers independent of Streamlit for unit testing.
"""

SUBSCRIPTION_UNAVAILABLE = object()


def subscription_state(subscription):
    """Return 'premium', 'free', or 'unavailable' without conflating errors."""
    if subscription is SUBSCRIPTION_UNAVAILABLE:
        return "unavailable"
    if isinstance(subscription, dict) and subscription.get("status") in ("active", "trialing"):
        return "premium"
    return "free"


def premium_access_available(subscription, beta_mode=False):
    """Allow beta previews or a subscription confirmed as active/trialing."""
    return bool(beta_mode) or subscription_state(subscription) == "premium"
