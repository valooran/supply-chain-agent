from supply_agent.tools.purchase_orders import read_purchase_orders
from supply_agent.agent import run_tool
from supply_agent.drafting import draft_supplier_email, parse_json


def test_filter_open_pos():
    assert all(po["status"] == "open" for po in read_purchase_orders("open"))

    
def test_unknown_tool_returns_error():
    assert "error" in run_tool("delete_everything", {})


def test_bad_arguments_return_error_not_crash():
        assert "error" in run_tool("read_purchase_orders", {"wrong_arg": "x"})
        
def test_unknown_po_returns_error():
    assert "error" in draft_supplier_email("PO-9999")


def test_parse_json_strips_fences():
    assert parse_json('```json\n{"approved": true}\n```') == {"approved": True}