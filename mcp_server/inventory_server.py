"""Read-only MCP server for the inventory database."""
import logging
import os
import sqlite3
from pathlib import Path

from mcp.server.mcpserver import MCPServer

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("inventory-mcp")

DEFAULT_DB = Path(__file__).resolve().parents[1] / "data" / "sample" / "inventory.db"
DB_PATH = Path(os.getenv("INVENTORY_DB_PATH", DEFAULT_DB))

mcp = MCPServer("inventory")


def connect() -> sqlite3.Connection:
    """Open the database read-only. Fails if the file doesn't exist."""
    conn = sqlite3.connect(f"{DB_PATH.resolve().as_uri()}?mode=ro", uri=True)
    conn.execute("PRAGMA query_only = ON")
    conn.row_factory = sqlite3.Row
    return conn


def query(sql: str, params: tuple = ()) -> list[sqlite3.Row]:
    conn = connect()
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


def with_status(row: sqlite3.Row) -> dict:
    item = dict(row)
    item["below_reorder_point"] = row["on_hand"] < row["reorder_point"]
    return item


@mcp.tool()
def get_stock(item: str) -> dict:
    """Get current stock for one item: on_hand, reorder_point and whether it is
    below the reorder point. The name must match exactly; use search_items if unsure."""
    log.info("get_stock item=%r", item)
    rows = query("SELECT item, on_hand, reorder_point FROM inventory WHERE item = ?", (item,))
    if not rows:
        return {"error": f"No inventory record for '{item}'. Try search_items."}
    return with_status(rows[0])


@mcp.tool()
def search_items(text: str) -> list[dict]:
    """Find items whose name contains the text (not case-sensitive), with stock levels."""
    log.info("search_items text=%r", text)
    rows = query(
        "SELECT item, on_hand, reorder_point FROM inventory "
        "WHERE item LIKE ? ORDER BY item LIMIT 20",
        (f"%{text}%",),
    )
    return [with_status(r) for r in rows]


@mcp.tool()
def list_low_stock() -> list[dict]:
    """List every item currently below its reorder point."""
    log.info("list_low_stock")
    rows = query(
        "SELECT item, on_hand, reorder_point FROM inventory "
        "WHERE on_hand < reorder_point ORDER BY item LIMIT 50"
    )
    return [with_status(r) for r in rows]


@mcp.resource("inventory://items")
def all_items() -> str:
    """Every item with its stock level, one per line."""
    rows = query("SELECT item, on_hand, reorder_point FROM inventory ORDER BY item")
    return "\n".join(
        f"{r['item']}: {r['on_hand']} on hand (reorder at {r['reorder_point']})" for r in rows
    )


@mcp.prompt()
def reorder_review(item: str) -> str:
    """Review whether one item needs reordering."""
    return (
        f"Check stock for {item}. If it is below its reorder point, say how many units "
        "would bring it back above it, and whether an open PO already covers that."
    )


if __name__ == "__main__":
    mcp.run()