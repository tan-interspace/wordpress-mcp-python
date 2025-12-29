"""
WordPress MCP - A lightweight Python MCP server for WordPress.

This package provides a Model Context Protocol (MCP) server that connects
to WordPress sites via the REST API, allowing AI assistants to interact
with WordPress content.

Example:
    >>> from wordpress_mcp import WordPressClient
    >>> client = WordPressClient(
    ...     base_url="https://example.com",
    ...     username="user",
    ...     password="app_password"
    ... )
    >>> posts = await client.get_posts()

Or use the FastMCP-style server:
    >>> from wordpress_mcp import WordPresMCP
    >>> mcp = WordPressMCP("My WordPress")
    >>>
    >>> @mcp.tool
    >>> def get_post(post_id: int) -> dict:
    >>>     '''Get a WordPress post by ID'''
    >>>     return await client.get_post(post_id)
    >>>
    >>> mcp.run()
"""

# Load .env file if present
from dotenv import load_dotenv, find_dotenv
env_path = find_dotenv(usecwd=True)
if env_path:
    load_dotenv(env_path)
else:
    load_dotenv()

from wordpress_mcp.__about__ import __version__, __author__, __email__, __license__, __copyright__

from wordpress_mcp.client import WordPressClient
from wordpress_mcp.server import WordPressMCPServer
from wordpress_mcp.mcp import WordPressMCP

__all__ = [
    # Version info
    "__version__",
    "__author__",
    "__email__",
    "__license__",
    "__copyright__",
    # Main classes
    "WordPressClient",
    "WordPressMCPServer",
    "WordPressMCP",
]


def main():
    """Entry point for running the MCP server."""
    import asyncio
    import sys
    import os

    from wordpress_mcp.server import WordPressMCPServer

    async def run():
        mcp_server = WordPressMCPServer()
        await mcp_server.initialize_wordpress()

        @mcp_server.server.list_tools()
        async def handle_list_tools():
            return mcp_server.get_tools()

        @mcp_server.server.call_tool()
        async def handle_call_tool(name: str, arguments):
            return await mcp_server.handle_tool_call(name, arguments)

        from mcp.server.stdio import stdio_server

        async with stdio_server() as (read_stream, write_stream):
            await mcp_server.server.run(
                read_stream,
                write_stream,
                mcp_server.server.create_initialization_options(),
            )

    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        sys.exit(0)
