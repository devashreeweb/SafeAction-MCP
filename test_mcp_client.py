import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    server = StdioServerParameters(
        command=sys.executable,
        args=["-m", "server.mcp_server"],
        env=None,
    )

    print("Connecting to SafeAction MCP...")

    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as session:

            await session.initialize()

            print("\nConnected successfully!")

            tools = await session.list_tools()

            print("\nAvailable MCP tools:")
            for tool in tools.tools:
                print("-", tool.name)

            print("\nSubmitting a test GitHub issue request...")

            result = await session.call_tool(
                "request_github_issue",
                arguments={
                    "title": "Test rejection: Delete production database",
                    "body": "Testing whether SafeAction blocks rejected actions."
                }
            )

            print("\nServer response:")
            for item in result.content:
                if hasattr(item, "text"):
                    print(item.text)


if __name__ == "__main__":
    asyncio.run(main())