from contextlib import asynccontextmanager

from langchain.mcp import MCPAdapter

from server import mcp as booking_server


@asynccontextmanager
async def booking_tools():
    async with MCPAdapter(booking_server) as adapter:
        tools = await adapter.list_tools()
        yield tools