from supply_agent.tools import query_inventory, read_purchase_orders
from supply_agent.agent import run_tool


def test_filter_open_pos():
    assert all(po["status"] == "open" for po in read_purchase_orders("open"))


def test_unknown_item_returns_error():
    assert "error" in query_inventory("Unicorn bolts")
    
def test_unknown_tool_returns_error():
    assert "error" in run_tool("delete_everything", {})


def test_bad_arguments_return_error_not_crash():
    assert "error" in run_tool("query_inventory", {"wrong_arg": "x"})