import sqlite3

import pytest

from mcp_server.inventory_server import connect, query


def test_low_stock_query_finds_three_items():
    rows = query("SELECT item FROM inventory WHERE on_hand < reorder_point")
    assert {r["item"] for r in rows} == {"M12 bolts", "Steel beam 3m", "Upright frame"}


def test_database_rejects_writes():
    conn = connect()
    try:
        with pytest.raises(sqlite3.OperationalError):
            conn.execute("DELETE FROM inventory")
    finally:
        conn.close()