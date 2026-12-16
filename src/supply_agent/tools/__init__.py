from supply_agent.tools.policies import search_policies
from supply_agent.tools.purchase_orders import read_purchase_orders
from supply_agent.mcp_client import list_inventory_tools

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
]

TOOL_FUNCTIONS = {
    "read_purchase_orders": read_purchase_orders,
    "search_policies": search_policies,
}

def get_tool_schemas() -> list[dict]:
    return TOOL_SCHEMAS + list_inventory_tools()

def mcp_tool_names() -> set[str]:
    return {t["name"] for t in list_inventory_tools()}