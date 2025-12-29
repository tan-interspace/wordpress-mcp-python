"""
FastMCP-style WordPress MCP server with decorator-based tool registration.

This module provides a high-level interface for building WordPress MCP servers
using decorators, similar to FastMCP.
"""

import asyncio
import json
import os
import sys
from functools import wraps
from pathlib import Path
from typing import Any, Callable, Optional, Union, List, Dict

# Load .env file if it exists
from dotenv import load_dotenv
load_dotenv()

from mcp.server.models import InitializationOptions
from mcp.server import NotificationOptions, Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from wordpress_mcp.client import WordPressClient


class WordPressMCP:
    """
    FastMCP-style WordPress MCP server with decorator-based tool registration.

    Example:
        >>> from wordpress_mcp import WordPressMCP
        >>>
        >>> mcp = WordPressMCP("My WordPress Site")
        >>>
        >>> @mcp.tool
        >>> async def get_latest_posts(limit: int = 10) -> dict:
        >>>     '''Get the latest WordPress posts'''
        >>>     client = mcp.get_client()
        >>>     return await client.get_posts(per_page=limit)
        >>>
        >>> mcp.run()
    """

    def __init__(
        self,
        name: str,
        base_url: Optional[str] = None,
        username: Optional[str] = None,
        password: Optional[str] = None,
        jwt_token: Optional[str] = None,
    ):
        """Initialize WordPress MCP server.

        Args:
            name: Server name
            base_url: WordPress site URL (or use WP_URL env var)
            username: WordPress username (or use WP_USERNAME env var)
            password: Application Password (or use WP_PASSWORD env var)
            jwt_token: JWT token (or use WP_JWT_TOKEN env var)
        """
        self.name = name
        self.base_url = base_url or os.getenv("WP_URL")
        self.username = username or os.getenv("WP_USERNAME")
        self.password = password or os.getenv("WP_PASSWORD")
        self.jwt_token = jwt_token or os.getenv("WP_JWT_TOKEN")

        self.tools: Dict[str, Callable] = {}
        self.resources: Dict[str, Callable] = {}
        self.prompts: Dict[str, Callable] = {}

        self._client: Optional[WordPressClient] = None
        self._server: Optional[Server] = None

    def get_client(self) -> WordPressClient:
        """Get or create WordPress client."""
        if self._client is None:
            self._client = WordPressClient(
                base_url=self.base_url,
                username=self.username,
                password=self.password,
                jwt_token=self.jwt_token,
            )
        return self._client

    def tool(
        self,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> Callable:
        """Decorator to register a tool.

        Args:
            name: Tool name (defaults to function name)
            description: Tool description (defaults to docstring)

        Example:
            >>> @mcp.tool
            >>> def my_tool(arg: str) -> str:
            >>>     '''Tool description'''
            >>>     return arg
        """

        def decorator(func: Callable) -> Callable:
            tool_name = name or func.__name__
            tool_description = description or func.__doc__ or f"Tool: {tool_name}"

            @wraps(func)
            async def wrapper(*args, **kwargs):
                if asyncio.iscoroutinefunction(func):
                    return await func(*args, **kwargs)
                else:
                    return func(*args, **kwargs)

            # Store tool with metadata
            wrapper._mcp_tool_name = tool_name
            wrapper._mcp_tool_description = tool_description
            wrapper._mcp_tool_func = wrapper

            self.tools[tool_name] = wrapper
            return wrapper

        return decorator

    def resource(
        self,
        uri: str,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> Callable:
        """Decorator to register a resource.

        Args:
            uri: Resource URI (can include {placeholders})
            name: Resource name
            description: Resource description
        """

        def decorator(func: Callable) -> Callable:
            resource_name = name or func.__name__
            resource_metadata = {
                "uri": uri,
                "name": resource_name,
                "description": description or func.__doc__,
                "func": func,
            }
            self.resources[uri] = resource_metadata
            return func

        return decorator

    def prompt(
        self,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> Callable:
        """Decorator to register a prompt.

        Args:
            name: Prompt name
            description: Prompt description
        """

        def decorator(func: Callable) -> Callable:
            prompt_name = name or func.__name__
            prompt_metadata = {
                "name": prompt_name,
                "description": description or func.__doc__,
                "func": func,
            }
            self.prompts[prompt_name] = prompt_metadata
            return func

        return decorator

    def _get_tool_schema(self, tool_name: str, tool_func: Callable) -> dict:
        """Generate JSON schema for a tool."""
        import inspect

        # Parse signature
        sig = inspect.signature(tool_func)
        parameters = {}

        for param_name, param in sig.parameters.items():
            param_type = param.annotation
            if param_type == inspect.Parameter.empty:
                param_type = "string"

            # Convert Python type to JSON schema type
            type_map = {
                str: "string",
                int: "integer",
                float: "number",
                bool: "boolean",
                list: "array",
                dict: "object",
            }

            json_type = type_map.get(param_type, "string")

            param_schema = {"type": json_type}

            # Handle default values
            if param.default != inspect.Parameter.empty:
                param_schema["default"] = param.default
            else:
                # Mark as required
                parameters["required"] = parameters.get("required", [])
                parameters["required"].append(param_name)

            if "properties" not in parameters:
                parameters["properties"] = {}
            parameters["properties"][param_name] = param_schema

        return {
            "type": "object",
            "properties": parameters.get("properties", {}),
            "required": parameters.get("required", []),
        }

    def get_mcp_tools(self) -> List[Tool]:
        """Get all tools as MCP Tool objects."""
        mcp_tools = []

        for tool_name, tool_wrapper in self.tools.items():
            description = getattr(tool_wrapper, "_mcp_tool_description", "")
            input_schema = self._get_tool_schema(tool_name, tool_wrapper)

            mcp_tools.append(
                Tool(
                    name=tool_name,
                    description=description,
                    inputSchema=input_schema,
                )
            )

        return mcp_tools

    async def _handle_tool_call(self, name: str, arguments: dict) -> List[TextContent]:
        """Handle a tool call."""
        if name not in self.tools:
            return [TextContent(type="text", text=f"Unknown tool: {name}")]

        tool_func = self.tools[name]

        try:
            result = await tool_func(**arguments)
            if isinstance(result, (dict, list)):
                result_str = json.dumps(result, indent=2, ensure_ascii=False)
            else:
                result_str = str(result)
            return [TextContent(type="text", text=result_str)]
        except Exception as e:
            return [TextContent(type="text", text=f"Error: {str(e)}")]

    def run(
        self,
        transport: str = "stdio",
        host: str = "127.0.0.1",
        port: int = 8000,
        path: str = "/mcp",
    ):
        """Run the MCP server.

        Args:
            transport: Transport type (stdio, http, sse)
            host: Host for HTTP/SSE transports
            port: Port for HTTP/SSE transports
            path: Path for HTTP transport
        """
        async def run_server():
            self._server = Server(self.name)

            @self._server.list_tools()
            async def list_tools() -> List[Tool]:
                return self.get_mcp_tools()

            @self._server.call_tool()
            async def call_tool(name: str, arguments: Any) -> List[TextContent]:
                return await self._handle_tool_call(name, arguments)

            # Test connection
            try:
                client = self.get_client()
                info = await client.get_site_info()
                print(f"Connected to WordPress: {info.get('title', 'Unknown')}", file=sys.stderr)
            except Exception as e:
                print(f"Warning: Could not connect to WordPress: {e}", file=sys.stderr)

            # Run with appropriate transport
            if transport == "stdio":
                async with stdio_server() as (read_stream, write_stream):
                    await self._server.run(
                        read_stream,
                        write_stream,
                        self._server.create_initialization_options(),
                    )
            elif transport == "http":
                # Use uvicorn to serve the streamable HTTP transport
                import uvicorn
                from starlette.applications import Starlette
                from starlette.routing import Route
                from mcp.server.streamable_http import StreamableHTTPServerTransport

                # Create the transport
                streamable_transport = StreamableHTTPServerTransport(
                    mcp_session_id=None,
                    is_json_response_enabled=False,
                )

                # Create a simple Starlette app that handles MCP requests
                async def handle_mcp(request):
                    # For a simple implementation, we'll return a basic response
                    # A full implementation would need to handle the MCP protocol properly
                    from starlette.responses import JSONResponse
                    return JSONResponse({
                        "jsonrpc": "2.0",
                        "id": 1,
                        "result": {
                            "tools": [t.model_dump() for t in self.get_mcp_tools()]
                        }
                    })

                app = Starlette(routes=[
                    Route(path, handle_mcp, methods=["POST", "GET"])
                ])

                config = uvicorn.Config(app, host=host, port=port)
                server = uvicorn.Server(config)
                await server.serve()
            elif transport == "sse":
                # SSE transport with uvicorn
                import uvicorn
                from starlette.applications import Starlette
                from starlette.routing import Route
                from starlette.responses import Response
                from starlette.sse import EventSourceResponse

                async def handle_sse(request):
                    async def event_generator():
                        yield {"event": "message", "data": "Connected to WordPress MCP"}
                    return EventSourceResponse(event_generator())

                app = Starlette(routes=[
                    Route("/", handle_sse, methods=["GET"])
                ])

                config = uvicorn.Config(app, host=host, port=port)
                server = uvicorn.Server(config)
                await server.serve()
            else:
                raise ValueError(f"Unknown transport: {transport}")

        asyncio.run(run_server())
