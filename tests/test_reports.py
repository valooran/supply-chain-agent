from supply_agent.reports import build_pdf, document_path


def test_rejects_path_traversal():
    assert document_path("../../.env") is None
    assert document_path("not-a-real-id") is None


def test_builds_pdf(tmp_path):
    details = {"po_number": "PO-TEST", "vendor": "Acme & Sons <test>", "expected_arrival": "2026-01-01",
               "is_late": True, "status": "open", "total": "-",
               "lines": [{"product": "Bolt", "quantity": 10, "received": 0, "unit_price": "-", "subtotal": "-"}]}
    stock = {"Bolt": {"on_hand": 5, "reorder_min": 20, "low": True}}
    out = tmp_path / "report.pdf"
    build_pdf(out, details, stock, [], "Assessment with an & and a < character.")
    assert out.read_bytes().startswith(b"%PDF")