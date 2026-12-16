import asyncio

from mcp import ClientSession
from mcp.client.stdio import stdio_client

from supply_agent.mcp_client import SERVER


async def main():
    async with stdio_client(SERVER) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool("get_stock", {})
            print(type(result))
            print(result.model_dump())


asyncio.run(main())