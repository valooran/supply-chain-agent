import os
import xmlrpc.client
from datetime import datetime

from dotenv import load_dotenv

load_dotenv()
URL, DB, USER, KEY = (os.environ[k] for k in ("ODOO_URL", "ODOO_DB", "ODOO_USERNAME", "ODOO_API_KEY"))

common = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/common")
print("Odoo version:", common.version()["server_version"])

uid = common.authenticate(DB, USER, KEY, {})
if not uid:
    raise SystemExit("Login failed: check ODOO_DB, ODOO_USERNAME and ODOO_API_KEY in .env")
print("Logged in as user id", uid)

models = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/object")


def search_read(model, domain, fields, **options):
    return models.execute_kw(DB, uid, KEY, model, "search_read", [domain], {"fields": fields, **options})


print("\n--- Confirmed purchase orders ---")
pos = search_read(
    "purchase.order",
    [["state", "in", ["purchase", "done"]]],
    ["name", "partner_id", "date_planned", "receipt_status", "amount_total"],
    order="date_planned asc", limit=10,
)
now = datetime.now()
for po in pos:
    planned = datetime.strptime(po["date_planned"], "%Y-%m-%d %H:%M:%S")
    late = planned < now and po["receipt_status"] != "full"
    print(f"{po['name']:<8} {po['partner_id'][1]:<25} due {planned:%Y-%m-%d}  "
          f"received: {po['receipt_status']:<8} {'LATE' if late else ''}")

print("\n--- Stock on hand ---")
for p in search_read("product.product", [["is_storable", "=", True]],
                     ["display_name", "qty_available", "virtual_available"], limit=10):
    print(f"{p['display_name']:<40} on hand {p['qty_available']:>6}  forecast {p['virtual_available']:>6}")

print("\n--- Reorder rules ---")
for r in search_read("stock.warehouse.orderpoint", [],
                     ["product_id", "product_min_qty", "product_max_qty"], limit=10):
    print(f"{r['product_id'][1]:<40} min {r['product_min_qty']:>6}  max {r['product_max_qty']:>6}")