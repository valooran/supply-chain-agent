import json
from datetime import date

from langfuse import observe

from supply_agent.llm import ask_claude
from supply_agent.paths import POLICIES_DIR
from supply_agent.prompts import load_prompt
from supply_agent.tools.purchase_orders import read_purchase_orders
from supply_agent.config import data_source
from supply_agent.mcp_client import call_mcp_tool

MAX_REVISIONS = 2


def _policy() -> str:
    return (POLICIES_DIR / "supplier_communication.md").read_text(encoding="utf-8")


def parse_json(text: str) -> dict:
    cleaned = text.strip().removeprefix("```json").removesuffix("```").strip()
    return json.loads(cleaned)

def find_po_facts(po_number: str) -> dict | None:
    """Only the fields the writer needs, from whichever data source is active."""
    if data_source() == "odoo":
        po = call_mcp_tool("get_purchase_order", {"po_number": po_number})
        if not isinstance(po, dict) or "error" in po:
            return None
        return {
            "po_number": po["po_number"],
            "supplier": po["vendor"],
            "item": ", ".join(l["product"] for l in po["lines"]),
            "quantity": ", ".join(str(l["quantity"]) for l in po["lines"]),
            "due_date": po["expected_arrival"],
        }
    po = next((p for p in read_purchase_orders() if p["po_number"] == po_number), None)
    if po is None:
        return None
    return {k: po[k] for k in ("po_number", "supplier", "item", "quantity", "due_date")}


@observe()
def review(draft: str, po: dict, policy: str) -> dict:
    system = load_prompt("reviewer_v1", policy=policy)
    content = f"PO facts:\n{json.dumps(po)}\n\nDraft email:\n{draft}"
    reply = ask_claude(system, [{"role": "user", "content": content}], max_tokens=1000)
    try:
        return parse_json(reply)
    except json.JSONDecodeError:
        return {"approved": False, "issues": ["Reviewer reply was not valid JSON."]}


@observe()
def draft_supplier_email(po_number: str) -> dict:
    # po = next((p for p in read_purchase_orders() if p["po_number"] == po_number), None)
    # if po is None:
    #         return {"error": f"No PO found with number {po_number}"}
    # facts = {k: po[k] for k in ("po_number", "supplier", "item", "quantity", "due_date")}
    
    facts = find_po_facts(po_number)
    if facts is None:
        return {"error": f"No PO found with number {po_number}"}

    policy = _policy()
    writer = load_prompt("writer_v1", today=date.today().isoformat(), policy=policy)
    messages = [{"role": "user", "content": f"PO facts:\n{json.dumps(facts)}\n\nWrite the follow-up email."}]

    draft = ask_claude(writer, messages, max_tokens=1500)
    verdict = review(draft, facts, policy)
    rounds = 0
    while not verdict.get("approved") and rounds < MAX_REVISIONS:
        rounds += 1
        issues = "\n- ".join(verdict.get("issues", []))
        messages += [
            {"role": "assistant", "content": draft},
            {"role": "user", "content": f"A reviewer found these issues. Rewrite the email to fix them:\n- {issues}"},
        ]
        draft = ask_claude(writer, messages, max_tokens=1500)
        verdict = review(draft, facts, policy)

    return {
        "po_number": po_number,
        "draft": draft,
        "reviewer_approved": bool(verdict.get("approved")),
        "open_issues": verdict.get("issues", []),
        "revisions": rounds,
        "status": "awaiting human approval: not sent",
    }