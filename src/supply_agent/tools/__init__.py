from supply_agent.tools.inventory import query_inventory
from supply_agent.tools.policies import search_policies
from supply_agent.tools.purchase_orders import read_purchase_orders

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
        "name": "query_inventory",
        "description": (
            "Look up current stock for one item. Returns on_hand, reorder_point and "
            "whether stock is below the reorder point. The item name must match "
            "exactly, e.g. 'M12 bolts'."
        ),
        "input_schema": {
            "type": "object",
            "properties": {"item": {"type": "string", "description": "Exact item name."}},
            "required": ["item"],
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
    "query_inventory": query_inventory,
    "search_policies": search_policies,
}