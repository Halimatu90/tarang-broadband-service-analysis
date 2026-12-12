
import pandas as pd
import pytest

from src.measures import (
    total_ticket_count,
    median_time_to_close,
    percentile_90_time_to_close,
    open_backlog,
    share_closed_within_sla,
)


@pytest.fixture
def sample_tickets():
    return pd.DataFrame({
        "ticket_id": ["T1", "T2", "T3", "T4", "T5", "T6"],
        "state": [
            "RESOLVED", "CLOSED", "RESOLVED",
            "OPEN", "AWAITING CUSTOMER", "CLOSED"
        ],
        "resolution_hours": [2.0, 4.0, 6.0, None, None, 8.0],
        "within_sla": [True, True, False, None, None, False],
    })


def test_total_ticket_count(sample_tickets):
    assert total_ticket_count(sample_tickets) == 6


def test_median_time_to_close(sample_tickets):
    assert median_time_to_close(sample_tickets) == 5.0


def test_90th_percentile_time_to_close(sample_tickets):
    assert percentile_90_time_to_close(sample_tickets) == pytest.approx(7.4)


def test_open_backlog(sample_tickets):
    assert open_backlog(sample_tickets) == 2


def test_share_closed_within_sla(sample_tickets):
    assert share_closed_within_sla(sample_tickets) == pytest.approx(50.0)


def test_no_resolved_tickets_returns_none():
    tickets = pd.DataFrame({
        "state": ["OPEN"],
        "resolution_hours": [None],
        "within_sla": [None],
    })

    assert median_time_to_close(tickets) is None
    assert percentile_90_time_to_close(tickets) is None
    assert share_closed_within_sla(tickets) is None
