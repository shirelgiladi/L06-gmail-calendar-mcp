import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import TextContent


async def main() -> int:
    server = StdioServerParameters(
        command=sys.executable,
        args=["-B", "server.py"],
        cwd=Path(__file__).resolve().parent,
        env={"GOOGLE_PRIVATE_DIR": r"C:\biu01\rmi-private-google-client"},
    )
    async with stdio_client(server) as (reader, writer):
        async with ClientSession(reader, writer) as session:
            await session.initialize()
            tools = await session.list_tools()
            print("Tools:", flush=True)
            for tool in tools.tools:
                print(f"  {tool.name}", flush=True)

            result = await session.call_tool("list_events", {"days_ahead": 1})
            status = "error" if result.isError else "success"
            print(f"list_events(days_ahead=1) [{status}]", flush=True)
            if result.structuredContent is not None:
                print(result.structuredContent, flush=True)
            else:
                for item in result.content:
                    if isinstance(item, TextContent):
                        print(item.text, flush=True)
            return int(result.isError)


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
