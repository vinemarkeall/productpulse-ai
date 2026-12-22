"""Pure calculation helpers for ProductPulse AI.

Keep these functions independent of Streamlit so the business logic can be
tested without loading application secrets or connecting to external services.
"""

import csv
from io import StringIO
from math import isfinite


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
