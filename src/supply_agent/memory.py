from supply_agent.agent import run_agent
from supply_agent.llm import ask_claude

MAX_TURNS = 6


def turn_starts(messages: list) -> list[int]:
    """Indexes where a new user question begins (not tool results)."""
    return [
        i for i, m in enumerate(messages)
        if m["role"] == "user" and isinstance(m["content"], str)
    ]


def trim_history(messages: list, max_turns: int = MAX_TURNS):
    """Split into (old, recent) at a question boundary."""
    starts = turn_starts(messages)
    if len(starts) <= max_turns:
        return [], messages
    cut = starts[-max_turns]
    return messages[:cut], messages[cut:]


def _to_text(message: dict) -> str:
    content = message["content"]
    if isinstance(content, str):
        return content
    parts = []
    for block in content:
        if isinstance(block, dict):  # a tool result we built
            parts.append(f"[tool result] {str(block.get('content', ''))[:300]}")
        elif block.type == "text":
            parts.append(block.text)
        elif block.type == "tool_use":
            parts.append(f"[called {block.name} {block.input}]")
    return " ".join(parts)


def summarize(old_messages: list, previous_summary: str = "") -> str:
    transcript = "\n".join(f"{m['role']}: {_to_text(m)}" for m in old_messages)
    system = (
        "You summarize conversations between a buyer and a supply chain assistant. "
        "Keep facts that may matter later: PO numbers, items, suppliers, quantities, "
        "dates and decisions. Under 120 words. Plain text."
    )
    prompt = (
        f"Previous summary:\n{previous_summary or '(none)'}\n\n"
        f"New conversation to add:\n{transcript}\n\n"
        "Write the updated summary."
    )
    return ask_claude(system, [{"role": "user", "content": prompt}], max_tokens=1000)

THINKING_TYPES = {"thinking", "redacted_thinking"}


def _block_type(block):
    return block.get("type") if isinstance(block, dict) else block.type


def strip_thinking(messages: list) -> list:
    """Remove thinking blocks from finished turns. They are only needed mid-turn."""
    cleaned = []
    for m in messages:
        content = m["content"]
        if m["role"] == "assistant" and not isinstance(content, str):
            content = [b for b in content if _block_type(b) not in THINKING_TYPES]
        cleaned.append({"role": m["role"], "content": content})
    return cleaned

class Conversation:
    def __init__(self, max_turns: int = MAX_TURNS, role: str = "viewer"):
        self.messages = []
        self.summary = ""
        self.max_turns = max_turns
        self.role = role

    def ask(self, question: str, verbose: bool = True) -> str:
        answer, self.messages = run_agent(
            question, history=self.messages, summary=self.summary, verbose=verbose, role=self.role
        )
        self.messages = strip_thinking(self.messages)
        old, recent = trim_history(self.messages, self.max_turns)
        if old:
            self.summary = summarize(old, self.summary)
            self.messages = recent
            if verbose:
                print("[memory] older turns summarized")
        return answer