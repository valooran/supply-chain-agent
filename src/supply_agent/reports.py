import json
import re
import uuid
from datetime import date, datetime
from pathlib import Path
from xml.sax.saxutils import escape

from langfuse import observe
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from supply_agent.config import data_source
from supply_agent.llm import ask_claude
from supply_agent.mcp_client import call_mcp_tool
from supply_agent.paths import PROJECT_ROOT
from supply_agent.prompts import load_prompt
from supply_agent.rag import search
from supply_agent.security import redact_injections
from supply_agent.tools.purchase_orders import read_purchase_orders

GENERATED_DIR = PROJECT_ROOT / "generated"
DOC_ID = re.compile(r"[0-9a-f]{32}")


# ---------- Gather the facts (from either data source) ----------

def get_po_details(po_number: str) -> dict | None:
    if data_source() == "odoo":
        po = call_mcp_tool("get_purchase_order", {"po_number": po_number})
        if not isinstance(po, dict) or "error" in po:
            return None
        return {
            "po_number": po["po_number"], "vendor": po["vendor"],
            "expected_arrival": po["expected_arrival"], "is_late": po["is_late"],
            "status": f"{po['state']}, received: {po['receipt_status']}",
            "total": f"{po['total']:,.2f} {po['currency'] or ''}".strip(),
            "lines": po["lines"],
        }
    row = next((p for p in read_purchase_orders() if p["po_number"] == po_number), None)
    if row is None:
        return None
    is_late = row["status"] == "open" and row["due_date"] < date.today().isoformat()
    return {
        "po_number": row["po_number"], "vendor": row["supplier"],
        "expected_arrival": row["due_date"], "is_late": is_late, "status": row["status"],
        "total": "-",
        "lines": [{"product": row["item"], "quantity": row["quantity"], "received": "-",
                   "unit_price": "-", "subtotal": "-"}],
    }


def get_stock_for(product: str) -> dict:
    if data_source() == "odoo":
        found = call_mcp_tool("get_product_stock", {"product": product})
        if isinstance(found, list) and found and "error" not in found[0]:
            s = found[0]
            return {"on_hand": s["on_hand"], "reorder_min": s["reorder_min"], "low": s["below_reorder_min"]}
        return {"on_hand": "unknown", "reorder_min": "-", "low": False}
    s = call_mcp_tool("get_stock", {"item": product})
    if isinstance(s, dict) and "error" not in s:
        return {"on_hand": s["on_hand"], "reorder_min": s["reorder_point"], "low": s["below_reorder_point"]}
    return {"on_hand": "unknown", "reorder_min": "-", "low": False}


def days_late(details: dict) -> int:
    if not details["is_late"] or not details["expected_arrival"]:
        return 0
    return (date.today() - datetime.strptime(details["expected_arrival"], "%Y-%m-%d").date()).days


# ---------- Build the PDF (fixed template) ----------

def _table(rows: list[list], header: bool = True) -> Table:
    t = Table(rows, hAlign="LEFT")
    style = [("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
             ("FONTSIZE", (0, 0), (-1, -1), 9),
             ("VALIGN", (0, 0), (-1, -1), "TOP")]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3a5f")),
                  ("TEXTCOLOR", (0, 0), (-1, 0), colors.white)]
    else:
        style += [("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#eef2f7"))]
    t.setStyle(TableStyle(style))
    return t


def build_pdf(path: Path, details: dict, stock: dict, policy: list[dict], assessment: str) -> None:
    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(str(path), pagesize=letter, title=f"PO summary {details['po_number']}")
    lateness = f"LATE by {days_late(details)} days" if details["is_late"] else "On schedule"

    story = [
        Paragraph(escape(f"Purchase Order Summary: {details['po_number']}"), styles["Title"]),
        Paragraph(escape(f"Generated {date.today():%B %d, %Y} by the Supply Chain Agent. Draft for internal review."),
                  styles["Italic"]),
        Spacer(1, 0.2 * inch),
        _table([["Vendor", details["vendor"] or "-"],
                ["Expected arrival", details["expected_arrival"] or "-"],
                ["Status", details["status"]],
                ["Delivery", lateness],
                ["Total", details["total"]]], header=False),
        Spacer(1, 0.2 * inch),
        Paragraph("Order lines and stock", styles["Heading2"]),
        _table([["Product", "Ordered", "Received", "Unit price", "On hand", "Reorder min", "Stock"]] + [
            [l["product"], l["quantity"], l["received"], l["unit_price"],
             stock[l["product"]]["on_hand"], stock[l["product"]]["reorder_min"],
             "LOW" if stock[l["product"]]["low"] else "OK"]
            for l in details["lines"]
        ]),
        Spacer(1, 0.2 * inch),
        Paragraph("Assessment", styles["Heading2"]),
        Paragraph(escape(assessment), styles["BodyText"]),
    ]
    if policy:
        story += [Spacer(1, 0.2 * inch), Paragraph("Relevant policy", styles["Heading2"])]
        for p in policy:
            story.append(Paragraph(escape(f"{p['source']}: {p['text']}").replace("\n", "<br/>"),
                                   styles["BodyText"]))
    doc.build(story)


# ---------- The tool ----------

@observe()
def generate_po_summary(po_number: str) -> dict:
    details = get_po_details(po_number)
    if details is None:
        return {"error": f"No PO found with number {po_number}"}
    stock = {l["product"]: get_stock_for(l["product"]) for l in details["lines"]}
    policy = search("late delivery escalation", k=2) if details["is_late"] else []

    facts = redact_injections({"po": details, "days_late": days_late(details), "stock": stock,
                               "policy": [p["text"] for p in policy]})
    assessment = ask_claude(load_prompt("report_summary_v1"),
                            [{"role": "user", "content": json.dumps(facts)}], max_tokens=1000)

    doc_id = uuid.uuid4().hex
    folder = GENERATED_DIR / doc_id
    folder.mkdir(parents=True)
    safe_name = re.sub(r"[^A-Za-z0-9_-]", "", po_number)
    build_pdf(folder / f"PO-summary-{safe_name}.pdf", details, stock, policy, assessment)
    return {"document_id": doc_id, "download_url": f"/documents/{doc_id}",
            "note": "Tell the user the report is ready and give them the download link."}


def document_path(doc_id: str) -> Path | None:
    """Only accept IDs we generated, so a request can never reach other files."""
    if not DOC_ID.fullmatch(doc_id):
        return None
    pdfs = list((GENERATED_DIR / doc_id).glob("*.pdf"))
    return pdfs[0] if pdfs else None