"""Read-only MCP server for Odoo Purchase and Inventory."""
import logging
import os
import xmlrpc.client
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from mcp.server.mcpserver import MCPServer

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("odoo-mcp")

URL = os.getenv("ODOO_URL", "http://localhost:8069")
DB = os.getenv("ODOO_DB", "")
USER = os.getenv("ODOO_USERNAME", "")
KEY = os.getenv("ODOO_API_KEY", "")

# Read-only layer 2: only these models and fields can ever be read, and only with search_read.
ALLOWED_FIELDS = {
    "purchase.order": {"name", "partner_id", "date_planned", "state", "receipt_status",
                       "amount_total", "currency_id"},
    "purchase.order.line": {"product_id", "product_qty", "qty_received", "price_unit",
                            "price_subtotal"},
    "product.product": {"display_name", "default_code", "qty_available", "virtual_available", "uom_id"},
    "stock.warehouse.orderpoint": {"product_id", "product_min_qty", "product_max_qty", "qty_on_hand"},
}
PO_FIELDS = ["name", "partner_id", "date_planned", "state", "receipt_status", "amount_total", "currency_id"]

mcp = MCPServer("odoo")
_uid = None


def _connect() -> int:
    global _uid
    if _uid is None:
        common = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/common")
        _uid = common.authenticate(DB, USER, KEY, {})
        if not _uid:
            raise RuntimeError("Odoo login failed. Check ODOO_DB, ODOO_USERNAME and ODOO_API_KEY.")
    return _uid


def read(model: str, domain: list, fields: list[str], limit: int = 50, order: str | None = None) -> list[dict]:
    allowed = ALLOWED_FIELDS.get(model)
    if allowed is None:
        raise PermissionError(f"Model '{model}' is not allowed")
    blocked = set(fields) - allowed
    if blocked:
        raise PermissionError(f"Fields not allowed on {model}: {sorted(blocked)}")
    uid = _connect()
    models = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/object")
    options = {"fields": fields, "limit": min(limit, 100)}
    if order:
        options["order"] = order
    log.info("search_read %s %s", model, domain)
    return models.execute_kw(DB, uid, KEY, model, "search_read", [domain], options)


def _name(many2one) -> str | None:
    return many2one[1] if many2one else None


def _utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)  # Odoo stores times in UTC


def _is_late(po: dict) -> bool:
    if not po.get("date_planned"):
        return False
    planned = datetime.strptime(po["date_planned"], "%Y-%m-%d %H:%M:%S")
    return po["state"] == "purchase" and po.get("receipt_status") != "full" and planned < _utc_now()


def _po_summary(po: dict) -> dict:
    return {
        "po_number": po["name"],
        "vendor": _name(po["partner_id"]),
        "expected_arrival": po["date_planned"][:10] if po["date_planned"] else None,
        "state": po["state"],
        "receipt_status": po.get("receipt_status") or "none",
        "total": po["amount_total"],
        "currency": _name(po["currency_id"]),
        "is_late": _is_late(po),
    }


@mcp.tool()
def list_purchase_orders(status: str = "open", limit: int = 20) -> list[dict]:
    """List purchase orders from Odoo. status: 'open' (confirmed, not fully received),
    'late' (open and past expected arrival), 'draft' (RFQs not confirmed) or 'all'.
    Odoo PO numbers look like P00012. Each result has is_late; trust it."""
    now = _utc_now().strftime("%Y-%m-%d %H:%M:%S")
    open_domain = [["state", "=", "purchase"], ["receipt_status", "!=", "full"]]
    domains = {
        "open": open_domain,
        "late": open_domain + [["date_planned", "<", now]],
        "draft": [["state", "in", ["draft", "sent"]]],
        "all": [],
    }
    if status not in domains:
        return [{"error": f"Unknown status '{status}'. Use open, late, draft or all."}]
    rows = read("purchase.order", domains[status], PO_FIELDS, limit=limit, order="date_planned asc")
    return [_po_summary(r) for r in rows]


@mcp.tool()
def get_purchase_order(po_number: str) -> dict:
    """Get one Odoo purchase order with its lines: product, quantity ordered,
    quantity received, unit price. PO numbers look like P00012."""
    rows = read("purchase.order", [["name", "=", po_number]], PO_FIELDS, limit=1)
    if not rows:
        return {"error": f"No purchase order named {po_number}. Odoo PO numbers look like P00012."}
    po = rows[0]
    lines = read("purchase.order.line", [["order_id", "=", po["id"]]],
                 ["product_id", "product_qty", "qty_received", "price_unit", "price_subtotal"])
    summary = _po_summary(po)
    summary["lines"] = [
        {"product": _name(l["product_id"]), "quantity": l["product_qty"], "received": l["qty_received"],
         "unit_price": l["price_unit"], "subtotal": l["price_subtotal"]}
        for l in lines
    ]
    return summary


@mcp.tool()
def get_product_stock(product: str) -> list[dict]:
    """Find products whose name contains the text, with on-hand stock, forecast stock,
    and reorder rule minimum and maximum if one exists."""
    products = read("product.product", [["name", "ilike", product], ["is_storable", "=", True]],
                    ["display_name", "default_code", "qty_available", "virtual_available", "uom_id"], limit=10)
    if not products:
        return [{"error": f"No stocked product matching '{product}'."}]
    rules = read("stock.warehouse.orderpoint", [["product_id", "in", [p["id"] for p in products]]],
                 ["product_id", "product_min_qty", "product_max_qty", "qty_on_hand"])
    rule_by_product = {r["product_id"][0]: r for r in rules}
    results = []
    for p in products:
        rule = rule_by_product.get(p["id"])
        results.append({
            "product": p["display_name"],
            "on_hand": p["qty_available"],
            "forecast": p["virtual_available"],
            "unit": _name(p["uom_id"]),
            "reorder_min": rule["product_min_qty"] if rule else None,
            "reorder_max": rule["product_max_qty"] if rule else None,
            "below_reorder_min": bool(rule and p["qty_available"] < rule["product_min_qty"]),
        })
    return results


@mcp.tool()
def list_below_reorder() -> list[dict]:
    """List products whose on-hand stock is below their reorder rule minimum."""
    rules = read("stock.warehouse.orderpoint", [],
                 ["product_id", "product_min_qty", "product_max_qty", "qty_on_hand"], limit=100)
    # qty_on_hand is calculated by Odoo, not stored, so it can't be filtered in the query
    return [
        {"product": _name(r["product_id"]), "on_hand": r["qty_on_hand"],
         "reorder_min": r["product_min_qty"], "reorder_max": r["product_max_qty"]}
        for r in rules if r["qty_on_hand"] < r["product_min_qty"]
    ]


if __name__ == "__main__":
    mcp.run()