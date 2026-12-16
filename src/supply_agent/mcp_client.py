import asyncio
import json
import sys
from functools import lru_cache

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from supply_agent.paths import PROJECT_ROOT

SERVER = StdioServerParameters(
    command=sys.executable,
    args=[str(PROJECT_ROOT / "mcp_server" / "inventory_server.py")],
)


async def _list_tools() -> list[dict]:
    async with stdio_client(SERVER) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.list_tools()
            return [
                {"name": t.name, "description": t.description or "", "input_schema": t.input_schema}
                for t in result.tools
            ]


def _parse(result):
    texts = [c.text for c in result.content if getattr(c, "type", None) == "text"]
    if getattr(result, "is_error", False):
        return {"error": "\n".join(texts)}
    structured = getattr(result, "structured_content", None)
    if structured is not None:
        if isinstance(structured, dict) and set(structured) == {"result"}:
            return structured["result"]
        return structured
    parsed = []
    for text in texts:
        try:
            parsed.append(json.loads(text))
        except json.JSONDecodeError:
            parsed.append(text)
    return parsed[0] if len(parsed) == 1 else parsed


async def _call_tool(name: str, arguments: dict):
    async with stdio_client(SERVER) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            return _parse(await session.call_tool(name, arguments))


@lru_cache(maxsize=1)
def list_inventory_tools() -> list[dict]:
    return asyncio.run(_list_tools())


def call_inventory_tool(name: str, arguments: dict):
    return asyncio.run(_call_tool(name, arguments))