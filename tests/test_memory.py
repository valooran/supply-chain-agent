from types import SimpleNamespace

from supply_agent.memory import strip_thinking, trim_history


def turn(question):
    return [
        {"role": "user", "content": question},
        {"role": "assistant", "content": "answer"},
    ]


def test_no_trim_when_short():
    msgs = turn("q1")
    old, recent = trim_history(msgs, max_turns=2)
    assert old == [] and recent == msgs


def test_keeps_last_turns():
    msgs = turn("q1") + turn("q2") + turn("q3")
    old, recent = trim_history(msgs, max_turns=2)
    assert recent[0]["content"] == "q2"
    assert len(old) == 2


def test_never_cuts_at_tool_result():
    tool_turn = [
        {"role": "user", "content": "q2"},
        {"role": "assistant", "content": "calling tool"},
        {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "x", "content": "{}"}]},
        {"role": "assistant", "content": "answer"},
    ]
    msgs = turn("q1") + tool_turn + turn("q3")
    old, recent = trim_history(msgs, max_turns=2)
    assert recent[0]["content"] == "q2"


def test_strip_thinking_keeps_text_and_tools():
    msgs = [
        {"role": "user", "content": "q1"},
        {"role": "assistant", "content": [
            SimpleNamespace(type="thinking"),
            SimpleNamespace(type="text", text="answer"),
        ]},
    ]
    cleaned = strip_thinking(msgs)
    assert [b.type for b in cleaned[1]["content"]] == ["text"]
    assert cleaned[0]["content"] == "q1"