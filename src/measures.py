
"""Centralized business measures for Tarang Broadband."""

import pandas as pd


def _require_columns(tickets, columns):
    """Check that required columns are available."""
    missing = [column for column in columns if column not in tickets.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")


def total_ticket_count(tickets):
    """Return the total number of tickets."""
    _require_columns(tickets, ["ticket_id"])
    return int(tickets["ticket_id"].nunique())


def median_time_to_close(tickets):
    """Return median resolution time in hours."""
    _require_columns(tickets, ["resolution_hours", "state"])

    resolved = tickets.loc[
        tickets["state"].isin(["RESOLVED", "CLOSED"]),
        "resolution_hours"
    ].dropna()

    if resolved.empty:
        return None

    return float(resolved.median())


def percentile_90_time_to_close(tickets):
    """Return the 90th percentile resolution time in hours."""
    _require_columns(tickets, ["resolution_hours", "state"])

    resolved = tickets.loc[
        tickets["state"].isin(["RESOLVED", "CLOSED"]),
        "resolution_hours"
    ].dropna()

    if resolved.empty:
        return None

    return float(resolved.quantile(0.90))


def open_backlog(tickets):
    """Count tickets that are still awaiting resolution."""
    _require_columns(tickets, ["state"])

    open_states = ["OPEN", "AWAITING CUSTOMER"]

    return int(tickets["state"].isin(open_states).sum())


def share_closed_within_sla(tickets):
    """Return percentage of resolved tickets within their SLA."""
    _require_columns(tickets, ["within_sla", "state"])

    resolved = tickets.loc[
        tickets["state"].isin(["RESOLVED", "CLOSED"]),
        "within_sla"
    ].dropna()

    if resolved.empty:
        return None

    return float(resolved.astype(bool).mean() * 100)
