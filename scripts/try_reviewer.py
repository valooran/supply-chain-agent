from langfuse import get_client

from supply_agent.drafting import _policy, review

po = {"po_number": "PO-1003", "supplier": "Acme Steel", "item": "Upright frame",
      "quantity": "80", "due_date": "2026-11-05", "status": "open"}
bad_draft = (
    "Subject: Where is our order??\n\n"
    "Your PO-1003 for 200 upright frames is very late. This is unacceptable. "
    "Deliver by Friday or we cancel."
)
print(review(bad_draft, po, _policy()))
get_client().flush()