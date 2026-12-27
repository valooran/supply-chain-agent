import pytest

from mcp_server.odoo_server import _is_late, read


def test_rejects_unlisted_model():
    with pytest.raises(PermissionError):
        read("res.users", [], ["login"])


def test_rejects_unlisted_field():
    with pytest.raises(PermissionError):
        read("purchase.order", [], ["name", "notes"])


def test_late_only_when_confirmed_past_due_and_not_received():
    past = "2020-01-01 00:00:00"
    assert _is_late({"date_planned": past, "state": "purchase", "receipt_status": "pending"})
    assert not _is_late({"date_planned": past, "state": "purchase", "receipt_status": "full"})
    assert not _is_late({"date_planned": past, "state": "draft", "receipt_status": "pending"})