from supply_agent.tools import read_purchase_orders
from supply_agent.agent import run_tool


def test_filter_open_pos():
    assert all(po["status"] == "open" for po in read_purchase_orders("open"))

    
def test_unknown_tool_returns_error():
    assert "error" in run_tool("delete_everything", {})


def test_bad_arguments_return_error_not_crash():
        assert "error" in run_tool("read_purchase_orders", {"wrong_arg": "x"})