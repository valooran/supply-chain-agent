from supply_agent.drafting import draft_supplier_email
from supply_agent.mcp_client import list_mcp_tools
from supply_agent.reports import generate_po_summary
from supply_agent.tools.policies import search_policies
from supply_agent.tools.purchase_orders import read_purchase_orders
from supply_agent.config import data_source

SAMPLE_ONLY_TOOLS = {"read_purchase_orders"}

TOOL_SCHEMAS = [
    {
        "name": "read_purchase_orders",
        "description": (
            "Read purchase orders from the PO spreadsheet. Each PO has po_number, "
            "supplier, item, quantity, due_date (YYYY-MM-DD) and status. "
            "Optionally filter by status."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "status": {
                    "type": "string",
                    "enum": ["open", "delivered"],
                    "description": "Only return POs with this status.",
                }
            },
            "required": [],
        },
    },
    {
        "name": "search_policies",
        "description": (
            "Search the company's purchasing policies (late deliveries, expediting, "
            "supplier communication). Use for questions about rules, approvals, "
            "escalation or what the buyer should do. Returns the top matching policy "
            "sections with their source file."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "What to look up, in plain words."}
            },
            "required": ["query"],
        },
    },
    {
        "name": "draft_supplier_email",
        "description": (
            "Draft a follow-up email to the supplier of one late PO. A separate reviewer "
            "checks it against the PO data and the communication policy. Drafts are never "
            "sent: show the draft to the user and say it needs their approval."
        ),
        "input_schema": {
            "type": "object",
            "properties": {"po_number": {"type": "string", "description": "e.g. PO-1003"}},
            "required": ["po_number"],
        },
    },
    {
        "name": "generate_po_summary",
        "description": (
            "Create a PDF summary report for one purchase order: details, lines, stock impact, "
            "lateness, relevant policy and a short assessment. Returns a download link to give the user."
        ),
        "input_schema": {
            "type": "object",
            "properties": {"po_number": {"type": "string", "description": "e.g. P00007 or PO-1003"}},
            "required": ["po_number"],
        },
    },
]

TOOL_FUNCTIONS = {
    "read_purchase_orders": read_purchase_orders,
    "search_policies": search_policies,
    "draft_supplier_email": draft_supplier_email,
    "generate_po_summary": generate_po_summary,
}

def get_tool_schemas() -> list[dict]:
    local = [t for t in TOOL_SCHEMAS
             if not (data_source() == "odoo" and t["name"] in SAMPLE_ONLY_TOOLS)]
    return local + list_mcp_tools()


def mcp_tool_names() -> set[str]:
    return {t["name"] for t in list_mcp_tools()}