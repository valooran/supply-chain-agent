import asyncio
import json
import sys
from functools import lru_cache

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from supply_agent.config import data_source
from supply_agent.paths import PROJECT_ROOT

SERVERS = {
    "inventory": StdioServerParameters(
        command=sys.executable, args=[str(PROJECT_ROOT / "mcp_server" / "inventory_server.py")]),
    "odoo": StdioServerParameters(
        command=sys.executable, args=[str(PROJECT_ROOT / "mcp_server" / "odoo_server.py")]),
}


def active_servers() -> list[str]:
    return ["odoo"] if data_source() == "odoo" else ["inventory"]


async def _list_tools(params: StdioServerParameters) -> list[dict]:
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.list_tools()
            return [{"name": t.name, "description": t.description or "", "input_schema": t.input_schema}
                    for t in result.tools]


def _parse(result):
    texts = [c.text for c in result.content if getattr(c, "type", None) == "text"]
    if result.is_error:
        return {"error": "\n".join(texts)}
    structured = result.structured_content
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


async def _call_tool(params: StdioServerParameters, name: str, arguments: dict):
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            return _parse(await session.call_tool(name, arguments))


@lru_cache(maxsize=1)
def tool_index() -> dict[str, tuple[str, dict]]:
    """Tool name -> (server name, schema), for the active servers."""
    index = {}
    for server in active_servers():
        for schema in asyncio.run(_list_tools(SERVERS[server])):
            index[schema["name"]] = (server, schema)
    return index


def list_mcp_tools() -> list[dict]:
    return [schema for _, schema in tool_index().values()]


def call_mcp_tool(name: str, arguments: dict):
    if name not in tool_index():
        return {"error": f"Unknown MCP tool: {name}"}
    server, _ = tool_index()[name]
    return asyncio.run(_call_tool(SERVERS[server], name, arguments))


# Old names, kept so existing tests still work
list_inventory_tools = list_mcp_tools
call_inventory_tool = call_mcp_tool