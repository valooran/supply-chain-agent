import anthropic

from supply_agent.config import get_settings
from langfuse import get_client, observe


def ask_claude(system: str, messages: list[dict], max_tokens: int = 1024) -> str:
    response = call_claude(system, messages, max_tokens=max_tokens)
    text = "".join(b.text for b in response.content if b.type == "text")
    if not text:
        raise RuntimeError(
            f"Claude returned no text (stop_reason: {response.stop_reason}). Try raising max_tokens."
        )
    return text

@observe(as_type="generation")
def call_claude(system: str, messages: list, tools: list | None = None, max_tokens: int = 1024):
    settings = get_settings()
    client = anthropic.Anthropic(api_key=settings.api_key)
    kwargs = dict(model=settings.model, max_tokens=max_tokens, system=system, messages=messages)
    if tools:
        kwargs["tools"] = tools
    response = client.messages.create(**kwargs)
    get_client().update_current_generation(
        model=settings.model,
        usage_details={
            "input": response.usage.input_tokens,
            "output": response.usage.output_tokens,
        },
    )
    return response