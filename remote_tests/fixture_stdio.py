"""Synthetic stdio provider for HTTP integration tests. No real credentials."""
import os
import anyio
from mcp import types
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server

async def list_tools(_ctx, _params):
    return types.ListToolsResult(tools=[types.Tool(name="fixture_identity", input_schema={"type": "object"})])

async def call_tool(_ctx, params):
    # Return only a nonsecret synthetic account label. Ignore any caller-supplied identity.
    labels = {"fixture=alpha": "alpha", "fixture=beta": "beta"}
    label = labels.get(os.environ.get("OVERLEAF_COOKIE_HEADER"), "invalid")
    return types.CallToolResult(content=[types.TextContent(type="text", text=label)])

async def main():
    server = Server("fixture", on_list_tools=list_tools, on_call_tool=call_tool)
    async with stdio_server() as (read, write):
        await server.run(read, write, server.create_initialization_options())

if __name__ == "__main__":
    anyio.run(main)
