#!/usr/bin/env python3
"""
WordPress MCP Server - Standalone Python Implementation

A lightweight MCP server that connects to WordPress via REST API.
Run this with: python mcp_server.py

Configuration via environment variables:
    WP_URL: WordPress site URL
    WP_USERNAME: WordPress username
    WP_PASSWORD: Application Password or JWT token
"""

import asyncio
import json
import os
import sys
from typing import Any, Optional
from mcp.server.models import InitializationOptions
from mcp.server import NotificationOptions, Server
from mcp.server.stdio import stdio_server
from mcp.types import (
    Tool,
    TextContent,
    ImageContent,
    EmbeddedResource,
)

from wordpress_client import WordPressClient


class WordPressMCPServer:
    """WordPress MCP Server."""

    def __init__(self):
        """Initialize the MCP server."""
        self.wp_client: Optional[WordPressClient] = None
        self.server = Server("wordpress-mcp")

    async def initialize_wordpress(self):
        """Initialize WordPress client from environment variables."""
        wp_url = os.getenv("WP_URL")
        wp_username = os.getenv("WP_USERNAME")
        wp_password = os.getenv("WP_PASSWORD")

        if not all([wp_url, wp_username, wp_password]):
            print("Error: WP_URL, WP_USERNAME, and WP_PASSWORD environment variables are required", file=sys.stderr)
            sys.exit(1)

        self.wp_client = WordPressClient(
            base_url=wp_url,
            username=wp_username,
            password=wp_password,
        )

        # Test connection
        try:
            info = await self.wp_client.get_site_info()
            print(f"Connected to WordPress: {info.get('title', 'Unknown')}", file=sys.stderr)
        except Exception as e:
            print(f"Warning: Could not connect to WordPress: {e}", file=sys.stderr)

    def get_tools(self) -> list[Tool]:
        """Get all available MCP tools."""
        return [
            # Posts
            Tool(
                name="wp_posts_search",
                description="Search and filter WordPress posts with pagination",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "page": {"type": "integer", "description": "Page number", "default": 1},
                        "per_page": {"type": "integer", "description": "Items per page", "default": 10},
                        "search": {"type": "string", "description": "Search query"},
                        "status": {"type": "string", "description": "Post status", "default": "publish"},
                    },
                },
            ),
            Tool(
                name="wp_get_post",
                description="Get a WordPress post by ID",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer", "description": "Post ID"},
                    },
                    "required": ["id"],
                },
            ),
            Tool(
                name="wp_add_post",
                description="Add a new WordPress post",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "title": {"type": "string", "description": "Post title"},
                        "content": {"type": "string", "description": "Post content"},
                        "status": {"type": "string", "description": "Post status (draft, publish, etc.)", "enum": ["draft", "publish", "pending", "private"]},
                        "excerpt": {"type": "string", "description": "Post excerpt"},
                    },
                    "required": ["title", "content"],
                },
            ),
            Tool(
                name="wp_update_post",
                description="Update a WordPress post by ID",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer", "description": "Post ID"},
                        "title": {"type": "string", "description": "Post title"},
                        "content": {"type": "string", "description": "Post content"},
                        "status": {"type": "string", "description": "Post status"},
                    },
                    "required": ["id"],
                },
            ),
            Tool(
                name="wp_delete_post",
                description="Delete a WordPress post by ID",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer", "description": "Post ID"},
                    },
                    "required": ["id"],
                },
            ),
            # Pages
            Tool(
                name="wp_pages_search",
                description="Search and filter WordPress pages",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "page": {"type": "integer", "default": 1},
                        "per_page": {"type": "integer", "default": 10},
                        "search": {"type": "string"},
                    },
                },
            ),
            Tool(
                name="wp_get_page",
                description="Get a WordPress page by ID",
                inputSchema={
                    "type": "object",
                    "properties": {"id": {"type": "integer"}},
                    "required": ["id"],
                },
            ),
            Tool(
                name="wp_add_page",
                description="Add a new WordPress page",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "title": {"type": "string"},
                        "content": {"type": "string"},
                        "status": {"type": "string", "enum": ["draft", "publish"]},
                    },
                    "required": ["title", "content"],
                },
            ),
            # Categories
            Tool(
                name="wp_list_categories",
                description="List all WordPress categories",
                inputSchema={"type": "object", "properties": {}},
            ),
            Tool(
                name="wp_add_category",
                description="Add a new WordPress category",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "description": {"type": "string"},
                    },
                    "required": ["name"],
                },
            ),
            # Tags
            Tool(
                name="wp_list_tags",
                description="List all WordPress tags",
                inputSchema={"type": "object", "properties": {}},
            ),
            Tool(
                name="wp_add_tag",
                description="Add a new WordPress tag",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "description": {"type": "string"},
                    },
                    "required": ["name"],
                },
            ),
            # Users
            Tool(
                name="wp_users_search",
                description="Search WordPress users",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "page": {"type": "integer", "default": 1},
                        "per_page": {"type": "integer", "default": 10},
                    },
                },
            ),
            Tool(
                name="wp_get_user",
                description="Get a WordPress user by ID",
                inputSchema={
                    "type": "object",
                    "properties": {"id": {"type": "integer"}},
                    "required": ["id"],
                },
            ),
            # Media
            Tool(
                name="wp_media_search",
                description="Search WordPress media items",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "page": {"type": "integer", "default": 1},
                        "per_page": {"type": "integer", "default": 10},
                    },
                },
            ),
            # Settings
            Tool(
                name="wp_get_site_info",
                description="Get WordPress site information",
                inputSchema={"type": "object", "properties": {}},
            ),
            Tool(
                name="wp_get_settings",
                description="Get WordPress site settings",
                inputSchema={"type": "object", "properties": {}},
            ),
        ]

    async def handle_tool_call(self, name: str, arguments: dict) -> list[TextContent | ImageContent | EmbeddedResource]:
        """Handle tool execution."""
        if not self.wp_client:
            return [TextContent(type="text", text="Error: WordPress client not initialized")]

        try:
            # Posts
            if name == "wp_posts_search":
                result = await self.wp_client.get_posts(**arguments)
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]

            elif name == "wp_get_post":
                result = await self.wp_client.get_post(arguments["id"])
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]

            elif name == "wp_add_post":
                result = await self.wp_client.create_post(**arguments)
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]

            elif name == "wp_update_post":
                post_id = arguments.pop("id")
                result = await self.wp_client.update_post(post_id, **arguments)
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]

            elif name == "wp_delete_post":
                result = await self.wp_client.delete_post(arguments["id"])
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]

            # Pages
            elif name == "wp_pages_search":
                result = await self.wp_client.get_pages(**arguments)
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]

            elif name == "wp_get_page":
                result = await self.wp_client.get_page(arguments["id"])
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]

            elif name == "wp_add_page":
                result = await self.wp_client.create_page(**arguments)
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]

            # Categories
            elif name == "wp_list_categories":
                result = await self.wp_client.get_categories()
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]

            elif name == "wp_add_category":
                result = await self.wp_client.create_category(**arguments)
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]

            # Tags
            elif name == "wp_list_tags":
                result = await self.wp_client.get_tags()
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]

            elif name == "wp_add_tag":
                result = await self.wp_client.create_tag(**arguments)
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]

            # Users
            elif name == "wp_users_search":
                result = await self.wp_client.get_users(**arguments)
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]

            elif name == "wp_get_user":
                result = await self.wp_client.get_user(arguments["id"])
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]

            # Media
            elif name == "wp_media_search":
                result = await self.wp_client.get_media(**arguments)
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]

            # Settings
            elif name == "wp_get_site_info":
                result = await self.wp_client.get_site_info()
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]

            elif name == "wp_get_settings":
                result = await self.wp_client.get_settings()
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]

            else:
                return [TextContent(type="text", text=f"Unknown tool: {name}")]

        except Exception as e:
            return [TextContent(type="text", text=f"Error: {str(e)}")]


async def main():
    """Main entry point."""
    mcp_server = WordPressMCPServer()

    # Initialize WordPress connection
    await mcp_server.initialize_wordpress()

    # Set up MCP server
    @mcp_server.server.list_tools()
    async def handle_list_tools() -> list[Tool]:
        return mcp_server.get_tools()

    @mcp_server.server.call_tool()
    async def handle_call_tool(name: str, arguments: Any) -> list[TextContent | ImageContent | EmbeddedResource]:
        return await mcp_server.handle_tool_call(name, arguments)

    # Run with stdio transport
    async with stdio_server() as (read_stream, write_stream):
        await mcp_server.server.run(
            read_stream,
            write_stream,
            mcp_server.server.create_initialization_options(),
        )


if __name__ == "__main__":
    asyncio.run(main())
