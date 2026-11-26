from supply_agent.prompts import load_prompt


def test_prompt_fills_in_date():
    text = load_prompt("system_v2", today="2026-01-01")
    assert "2026-01-01" in text
    assert "$today" not in text