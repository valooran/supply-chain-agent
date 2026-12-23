import json
import logging
from datetime import date

from supply_agent.llm import call_claude
from supply_agent.registry import TOOL_FUNCTIONS, get_tool_schemas, mcp_tool_names
from supply_agent.prompts import load_prompt
from supply_agent.mcp_client import call_inventory_tool
from supply_agent.security import allowed_tools, redact_injections

from langfuse import observe

MAX_STEPS = 8

log = logging.getLogger("agent")

def build_system_prompt(version: str = "v4", summary: str = "", today: str | None = None) -> str:
    prompt = load_prompt(f"system_{version}", today=today or date.today().isoformat())
    if summary:
        prompt += f"\n\n<conversation_summary>\n{summary}\n</conversation_summary>"
    return prompt


@observe()
def run_tool(name: str, tool_input: dict, role: str = "viewer"):
    if name not in allowed_tools(role):
        return {"error": f"Tool '{name}' is not allowed for role '{role}'."}
    try:
        if name in TOOL_FUNCTIONS:
            return TOOL_FUNCTIONS[name](**tool_input)
        if name in mcp_tool_names():
            return call_inventory_tool(name, tool_input)
        return {"error": f"Unknown tool: {name}"}
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}

@observe(name="agent-run")
def run_agent(question, history=None, summary="", verbose=True,
              prompt_version="v4", role="viewer", today=None):
    system = build_system_prompt(prompt_version, summary, today)
    tools = [t for t in get_tool_schemas() if t["name"] in allowed_tools(role)]
    messages = list(history or []) + [{"role": "user", "content": question}]

    for step in range(1, MAX_STEPS + 1):
        response = call_claude(system, messages, tools=tools)
        if verbose:
            print(f"[step {step}] input tokens: {response.usage.input_tokens}")
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason != "tool_use":
            answer = "".join(b.text for b in response.content if b.type == "text")
            return answer, messages

        tool_results = []
        for block in response.content:
            if block.type == "tool_use":
                if verbose:
                    print(f"[step {step}] {block.name}({block.input})")
                result = run_tool(block.name, block.input, role)
                clean = redact_injections(result)
                if clean != result:
                    log.warning("Redacted possible prompt injection in %s output", block.name)
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": f"<tool_output>\n{json.dumps(clean)}\n</tool_output>",
                    "is_error": isinstance(result, dict) and "error" in result,
                })
        messages.append({"role": "user", "content": tool_results})

    return f"Stopped after {MAX_STEPS} steps without a final answer.", messages