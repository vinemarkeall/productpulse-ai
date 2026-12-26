"""Pure calculation helpers for ProductPulse AI.

Keep these functions independent of Streamlit so the business logic can be
tested without loading application secrets or connecting to external services.
"""

import csv
import hashlib
from io import StringIO
from datetime import date
from math import isfinite


def research_widget_key(product, field):
    """Return a stable Streamlit widget key scoped to one product.

    Product-specific assumptions and consent choices must not carry over to a
    different product when a user switches research workspaces.
    """
    normalized_product = " ".join(str(product or "").strip().casefold().split())
    field_name = str(field or "").strip()
    if not normalized_product:
        raise ValueError("product must not be empty")
    if (
        not field_name
        or not field_name.isascii()
        or not all(character.isalnum() or character == "_" for character in field_name)
    ):
        raise ValueError("field must contain only ASCII letters, numbers, or underscores")
    digest = hashlib.sha256(normalized_product.encode("utf-8")).hexdigest()[:12]
    return f"{field_name}_{digest}"


def calculate_unit_economics(
    selling_price,
    product_cost,
    shipping=0,
    fees=0,
    ad_cost=0,
    returns_cost=0,
    other_costs=0,
    target_margin=30,
):
    """Calculate per-sale economics only when price and supplier cost exist.

    A zero supplier cost is treated as missing input, matching the UI's
    readiness rule. Incomplete inputs return None for every derived metric so
    reports cannot accidentally present partial costs as profit.
    """
    raw_values = {
        "selling_price": selling_price,
        "product_cost": product_cost,
        "shipping": shipping,
        "fees": fees,
        "ad_cost": ad_cost,
        "returns_cost": returns_cost,
        "other_costs": other_costs,
    }
    values = {}
    for name, raw_value in raw_values.items():
        try:
            value = float(raw_value)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{name} must be a number") from exc
        if not isfinite(value) or value < 0:
            raise ValueError(f"{name} must be a finite, non-negative number")
        values[name] = value

    try:
        margin_target = float(target_margin)
    except (TypeError, ValueError) as exc:
        raise ValueError("target_margin must be a number") from exc
    if not isfinite(margin_target) or not 0 <= margin_target < 100:
        raise ValueError("target_margin must be between 0 and 100")

    ready = values["selling_price"] > 0 and values["product_cost"] > 0
    if not ready:
        return {
            "ready": False,
            "total_variable_cost_per_sale": None,
            "estimated_profit": None,
            "estimated_margin_percent": None,
            "break_even_selling_price": None,
            "target_selling_price": None,
        }

    total_cost = sum(
        values[name]
        for name in (
            "product_cost",
            "shipping",
            "fees",
            "ad_cost",
            "returns_cost",
            "other_costs",
        )
    )
    profit = values["selling_price"] - total_cost
    margin = profit / values["selling_price"] * 100
    target_price = total_cost / (1 - margin_target / 100)

    return {
        "ready": True,
        "total_variable_cost_per_sale": total_cost,
        "estimated_profit": profit,
        "estimated_margin_percent": margin,
        "break_even_selling_price": total_cost,
        "target_selling_price": target_price,
    }

def _spreadsheet_safe_text(value):
    """Prevent untrusted text from being interpreted as a spreadsheet formula."""
    if not isinstance(value, str):
        return value
    trimmed = value.lstrip()
    if trimmed and trimmed[0] in "=+-@":
        return "'" + value
    return value


def safe_csv_export(dataframe):
    """Serialize a DataFrame safely without changing numeric cells.

    Formula-like text is prefixed so spreadsheet software treats it as text.
    The standard-library CSV writer keeps this helper testable without loading
    the full Streamlit/pandas application.
    """
    columns = list(dataframe.columns)
    rows = dataframe.to_dict(orient="records")
    output = StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=columns)
    writer.writeheader()
    for row in rows:
        safe_row = {}
        for column in columns:
            value = row.get(column)
            if value is None:
                value = ""
            else:
                try:
                    if value != value:
                        value = ""
                except (TypeError, ValueError):
                    pass
            safe_row[column] = _spreadsheet_safe_text(value)
        writer.writerow(safe_row)
    return output.getvalue()


def missing_comparison_assessments(demand_reviewed, competition_reviewed):
    """Return the research ratings that have not been explicitly reviewed."""
    missing = []
    if not demand_reviewed:
        missing.append("demand")
    if not competition_reviewed:
        missing.append("competition")
    return missing


def calculate_opportunity_estimate(
    trends_interest=None,
    estimated_margin_percent=None,
    competition_assessment=None,
    average_competitor_price=None,
    selling_price=None,
):
    """Calculate a transparent weighted planning score from available signals.

    A competition rating is included only when the caller has confirmed that
    the underlying listings were reviewed. Missing signals are excluded and
    the remaining weights are rescaled. Fewer than two signals produce no score.
    """
    signals = []

    if trends_interest is not None:
        value = float(trends_interest)
        if not isfinite(value) or not 0 <= value <= 100:
            raise ValueError("trends_interest must be between 0 and 100")
        signals.append((value, 0.30, "demand"))

    if estimated_margin_percent is not None:
        value = float(estimated_margin_percent)
        if not isfinite(value):
            raise ValueError("estimated_margin_percent must be finite")
        signals.append((max(0.0, min(100.0, value * 2)), 0.35, "unit_economics"))

    if competition_assessment is not None:
        value = float(competition_assessment)
        if not isfinite(value) or not 0 <= value <= 100:
            raise ValueError("competition_assessment must be between 0 and 100")
        signals.append((value, 0.20, "competition"))

    if average_competitor_price is not None and selling_price is not None:
        average_price = float(average_competitor_price)
        own_price = float(selling_price)
        if not isfinite(average_price) or average_price < 0:
            raise ValueError("average_competitor_price must be finite and non-negative")
        if not isfinite(own_price) or own_price < 0:
            raise ValueError("selling_price must be finite and non-negative")
        if average_price > 0 and own_price > 0:
            price_score = max(
                0.0,
                min(100.0, 50.0 + ((average_price - own_price) / own_price) * 100.0),
            )
            signals.append((price_score, 0.15, "price_position"))

    if len(signals) < 2:
        return {
            "score": None,
            "signal_count": len(signals),
            "signals": [name for _, _, name in signals],
        }

    weighted_total = sum(value * weight for value, weight, _ in signals)
    total_weight = sum(weight for _, weight, _ in signals)
    return {
        "score": int(round(weighted_total / total_weight)),
        "signal_count": len(signals),
        "signals": [name for _, _, name in signals],
    }



def calendar_month_bounds(today):
    """Return ISO date bounds for the calendar month containing today.

    The upper bound is exclusive, so timestamp queries include the full final
    day without relying on string-prefix matching.
    """
    if not isinstance(today, date):
        raise TypeError("today must be a date")
    month_start = date(today.year, today.month, 1)
    if today.month == 12:
        next_month_start = date(today.year + 1, 1, 1)
    else:
        next_month_start = date(today.year, today.month + 1, 1)
    return month_start.isoformat(), next_month_start.isoformat()


def comparison_score_label(candidate_count):
    """Avoid presenting a single candidate's score as a comparative winner."""
    return (
        "Highest current planning score"
        if candidate_count >= 2
        else "Current planning score (not ranked)"
    )
