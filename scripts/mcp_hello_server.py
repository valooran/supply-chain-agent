from mcp.server.mcpserver import MCPServer

mcp = MCPServer("hello")


@mcp.tool()
def add(a: int, b: int) -> int:
    """Add two numbers."""
    return a + b


@mcp.resource("greeting://{name}")
def greeting(name: str) -> str:
    """A personalized greeting."""
    return f"Hello, {name}!"


@mcp.prompt()
def review_po(po_number: str) -> str:
    """Ask for a review of one purchase order."""
    return f"Review purchase order {po_number}: is it late, and what should the buyer do?"


if __name__ == "__main__":
    mcp.run()