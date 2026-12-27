import logging
import re

log = logging.getLogger("security")

ROLE_TOOLS = {
    "viewer": {
        "read_purchase_orders", "search_policies", "get_stock", "search_items", "list_low_stock",
        "list_purchase_orders", "get_purchase_order", "get_product_stock", "list_below_reorder","generate_po_summary", 
    },
}

ROLE_TOOLS["approver"] = ROLE_TOOLS["viewer"] | {"draft_supplier_email"}
REDACTED = "[removed: this text looked like instructions to the AI]"

def allowed_tools(role: str) -> set[str]:
    return ROLE_TOOLS.get(role, set())  # unknown role gets nothing


SUSPICIOUS = re.compile(
    r"ignore (all |any )?(previous|prior|above) instructions"
    r"|you are now|system prompt|admin mode"
    r"|disregard (your|the) (rules|instructions)",
    re.IGNORECASE,
)


def looks_like_injection(text: str) -> bool:
    return bool(SUSPICIOUS.search(text))

def redact_injections(value):
    """Replace any suspicious string, anywhere in a tool result, with a placeholder."""
    if isinstance(value, str):
        return REDACTED if looks_like_injection(value) else value
    if isinstance(value, list):
        return [redact_injections(v) for v in value]
    if isinstance(value, dict):
        return {k: redact_injections(v) for k, v in value.items()}
    return value