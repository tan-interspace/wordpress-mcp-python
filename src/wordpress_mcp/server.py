"""
WordPress MCP Server - Standalone Python Implementation.

A lightweight MCP server that connects to WordPress via REST API.
Configuration via environment variables:
    WP_URL: WordPress site URL
    WP_USERNAME: WordPress username
    WP_PASSWORD: Application Password or JWT token
"""

import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Any, Optional

# Load .env file - search in multiple locations to ensure it's found
from dotenv import load_dotenv, find_dotenv

# Try to find .env in various locations:
# 1. Current working directory
# 2. Package installation directory
# 3. User's home directory
env_path = find_dotenv(usecwd=True)
if env_path:
    load_dotenv(env_path)
else:
    # Fallback to current directory
    load_dotenv()

from mcp.server.models import InitializationOptions
from mcp.server import NotificationOptions, Server
from mcp.server.stdio import stdio_server
from mcp.types import (
    Tool,
    TextContent,
    ImageContent,
    EmbeddedResource,
)

from wordpress_mcp.client import WordPressClient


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
        wp_jwt_token = os.getenv("WP_JWT_TOKEN")

        if not wp_url:
            print("Error: WP_URL environment variable is required", file=sys.stderr)
            sys.exit(1)

        if not wp_username and not wp_jwt_token:
            print("Error: WP_USERNAME or WP_JWT_TOKEN environment variable is required", file=sys.stderr)
            sys.exit(1)

        if not wp_password and not wp_jwt_token:
            print("Error: WP_PASSWORD or WP_JWT_TOKEN environment variable is required", file=sys.stderr)
            sys.exit(1)

        self.wp_client = WordPressClient(
            base_url=wp_url,
            username=wp_username,
            password=wp_password,
            jwt_token=wp_jwt_token,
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
            # Posts (6 tools)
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
                    "properties": {"id": {"type": "integer", "description": "Post ID"}},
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
                        "status": {"type": "string", "description": "Post status", "enum": ["draft", "publish", "pending", "private"]},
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
                        "excerpt": {"type": "string", "description": "Post excerpt"},
                    },
                    "required": ["id"],
                },
            ),
            Tool(
                name="wp_delete_post",
                description="Delete a WordPress post by ID",
                inputSchema={
                    "type": "object",
                    "properties": {"id": {"type": "integer", "description": "Post ID"}},
                    "required": ["id"],
                },
            ),
            # Pages (5 tools)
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
            Tool(
                name="wp_update_page",
                description="Update a WordPress page by ID",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer", "description": "Page ID"},
                        "title": {"type": "string", "description": "Page title"},
                        "content": {"type": "string", "description": "Page content"},
                        "status": {"type": "string", "description": "Page status"},
                    },
                    "required": ["id"],
                },
            ),
            Tool(
                name="wp_delete_page",
                description="Delete a WordPress page by ID",
                inputSchema={
                    "type": "object",
                    "properties": {"id": {"type": "integer", "description": "Page ID"}},
                    "required": ["id"],
                },
            ),
            # Categories (4 tools)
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
                        "slug": {"type": "string"},
                        "parent": {"type": "integer"},
                    },
                    "required": ["name"],
                },
            ),
            Tool(
                name="wp_update_category",
                description="Update a WordPress category",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer", "description": "Category ID"},
                        "name": {"type": "string"},
                        "description": {"type": "string"},
                        "slug": {"type": "string"},
                        "parent": {"type": "integer"},
                    },
                    "required": ["id"],
                },
            ),
            Tool(
                name="wp_delete_category",
                description="Delete a WordPress category",
                inputSchema={
                    "type": "object",
                    "properties": {"id": {"type": "integer", "description": "Category ID"}},
                    "required": ["id"],
                },
            ),
            # Tags (4 tools)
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
                        "slug": {"type": "string"},
                    },
                    "required": ["name"],
                },
            ),
            Tool(
                name="wp_update_tag",
                description="Update a WordPress tag",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer", "description": "Tag ID"},
                        "name": {"type": "string"},
                        "description": {"type": "string"},
                        "slug": {"type": "string"},
                    },
                    "required": ["id"],
                },
            ),
            Tool(
                name="wp_delete_tag",
                description="Delete a WordPress tag",
                inputSchema={
                    "type": "object",
                    "properties": {"id": {"type": "integer", "description": "Tag ID"}},
                    "required": ["id"],
                },
            ),
            # Users (5 tools)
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
            Tool(
                name="wp_add_user",
                description="Add a new WordPress user",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "username": {"type": "string"},
                        "email": {"type": "string"},
                        "password": {"type": "string"},
                        "first_name": {"type": "string"},
                        "last_name": {"type": "string"},
                        "role": {"type": "string"},
                    },
                    "required": ["username", "email"],
                },
            ),
            Tool(
                name="wp_update_user",
                description="Update a WordPress user",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer", "description": "User ID"},
                        "username": {"type": "string"},
                        "email": {"type": "string"},
                        "first_name": {"type": "string"},
                        "last_name": {"type": "string"},
                        "role": {"type": "string"},
                    },
                    "required": ["id"],
                },
            ),
            Tool(
                name="wp_delete_user",
                description="Delete a WordPress user",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer", "description": "User ID"},
                        "reassign": {"type": "integer", "description": "Reassign posts to this user ID"},
                    },
                    "required": ["id"],
                },
            ),
            # Media (4 tools)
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
            Tool(
                name="wp_get_media",
                description="Get a WordPress media item by ID",
                inputSchema={
                    "type": "object",
                    "properties": {"id": {"type": "integer", "description": "Media ID"}},
                    "required": ["id"],
                },
            ),
            Tool(
                name="wp_add_media",
                description="Upload a media file to WordPress",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "file_path": {"type": "string", "description": "Path to file to upload"},
                        "title": {"type": "string", "description": "Media title"},
                        "alt_text": {"type": "string", "description": "Alt text for media"},
                    },
                    "required": ["file_path"],
                },
            ),
            Tool(
                name="wp_delete_media",
                description="Delete a WordPress media item",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer", "description": "Media ID"},
                        "force": {"type": "boolean", "description": "Force delete instead of trash"},
                    },
                    "required": ["id"],
                },
            ),
            # Settings (3 tools)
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
            Tool(
                name="wp_update_settings",
                description="Update WordPress site settings",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "title": {"type": "string"},
                        "description": {"type": "string"},
                        "url": {"type": "string"},
                        "email": {"type": "string"},
                    },
                },
            ),
            # WooCommerce - Products (5 tools)
            Tool(
                name="wc_products_search",
                description="Search WooCommerce products",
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
                name="wc_get_product",
                description="Get WooCommerce product by ID",
                inputSchema={
                    "type": "object",
                    "properties": {"id": {"type": "integer"}},
                    "required": ["id"],
                },
            ),
            Tool(
                name="wc_add_product",
                description="Add a WooCommerce product",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "description": {"type": "string"},
                        "regular_price": {"type": "string"},
                        "sale_price": {"type": "string"},
                        "status": {"type": "string"},
                        "stock_status": {"type": "string"},
                    },
                    "required": ["name"],
                },
            ),
            Tool(
                name="wc_update_product",
                description="Update a WooCommerce product",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer", "description": "Product ID"},
                        "name": {"type": "string"},
                        "description": {"type": "string"},
                        "regular_price": {"type": "string"},
                        "sale_price": {"type": "string"},
                        "status": {"type": "string"},
                        "stock_status": {"type": "string"},
                    },
                    "required": ["id"],
                },
            ),
            Tool(
                name="wc_delete_product",
                description="Delete a WooCommerce product",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer", "description": "Product ID"},
                        "force": {"type": "boolean", "description": "Force delete"},
                    },
                    "required": ["id"],
                },
            ),
            # WooCommerce - Product Categories (4 tools)
            Tool(
                name="wc_list_product_categories",
                description="List WooCommerce product categories",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "page": {"type": "integer", "default": 1},
                        "per_page": {"type": "integer", "default": 10},
                    },
                },
            ),
            Tool(
                name="wc_add_product_category",
                description="Add a WooCommerce product category",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "description": {"type": "string"},
                        "slug": {"type": "string"},
                        "parent": {"type": "integer"},
                    },
                    "required": ["name"],
                },
            ),
            Tool(
                name="wc_update_product_category",
                description="Update a WooCommerce product category",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer", "description": "Category ID"},
                        "name": {"type": "string"},
                        "description": {"type": "string"},
                        "slug": {"type": "string"},
                        "parent": {"type": "integer"},
                    },
                    "required": ["id"],
                },
            ),
            Tool(
                name="wc_delete_product_category",
                description="Delete a WooCommerce product category",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer", "description": "Category ID"},
                        "force": {"type": "boolean"},
                    },
                    "required": ["id"],
                },
            ),
            # WooCommerce - Product Tags (4 tools)
            Tool(
                name="wc_list_product_tags",
                description="List WooCommerce product tags",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "page": {"type": "integer", "default": 1},
                        "per_page": {"type": "integer", "default": 10},
                    },
                },
            ),
            Tool(
                name="wc_add_product_tag",
                description="Add a WooCommerce product tag",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "description": {"type": "string"},
                        "slug": {"type": "string"},
                    },
                    "required": ["name"],
                },
            ),
            Tool(
                name="wc_update_product_tag",
                description="Update a WooCommerce product tag",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer", "description": "Tag ID"},
                        "name": {"type": "string"},
                        "description": {"type": "string"},
                        "slug": {"type": "string"},
                    },
                    "required": ["id"],
                },
            ),
            Tool(
                name="wc_delete_product_tag",
                description="Delete a WooCommerce product tag",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer", "description": "Tag ID"},
                        "force": {"type": "boolean"},
                    },
                    "required": ["id"],
                },
            ),
            # WooCommerce - Product Brands (4 tools)
            Tool(
                name="wc_list_product_brands",
                description="List WooCommerce product brands",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "page": {"type": "integer", "default": 1},
                        "per_page": {"type": "integer", "default": 10},
                    },
                },
            ),
            Tool(
                name="wc_add_product_brand",
                description="Add a WooCommerce product brand",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "description": {"type": "string"},
                        "slug": {"type": "string"},
                    },
                    "required": ["name"],
                },
            ),
            Tool(
                name="wc_update_product_brand",
                description="Update a WooCommerce product brand",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer", "description": "Brand ID"},
                        "name": {"type": "string"},
                        "description": {"type": "string"},
                        "slug": {"type": "string"},
                    },
                    "required": ["id"],
                },
            ),
            Tool(
                name="wc_delete_product_brand",
                description="Delete a WooCommerce product brand",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer", "description": "Brand ID"},
                        "force": {"type": "boolean"},
                    },
                    "required": ["id"],
                },
            ),
            # WooCommerce - Orders (2 tools)
            Tool(
                name="wc_orders_search",
                description="Search WooCommerce orders",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "page": {"type": "integer", "default": 1},
                        "per_page": {"type": "integer", "default": 10},
                        "status": {"type": "string"},
                    },
                },
            ),
            Tool(
                name="wc_get_order",
                description="Get WooCommerce order by ID",
                inputSchema={
                    "type": "object",
                    "properties": {"id": {"type": "integer"}},
                    "required": ["id"],
                },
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
            elif name == "wp_update_page":
                page_id = arguments.pop("id")
                result = await self.wp_client.update_page(page_id, **arguments)
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]
            elif name == "wp_delete_page":
                result = await self.wp_client.delete_page(arguments["id"])
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]

            # Categories
            elif name == "wp_list_categories":
                result = await self.wp_client.get_categories()
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]
            elif name == "wp_add_category":
                result = await self.wp_client.create_category(**arguments)
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]
            elif name == "wp_update_category":
                category_id = arguments.pop("id")
                result = await self.wp_client.update_category(category_id, **arguments)
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]
            elif name == "wp_delete_category":
                result = await self.wp_client.delete_category(arguments["id"])
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]

            # Tags
            elif name == "wp_list_tags":
                result = await self.wp_client.get_tags()
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]
            elif name == "wp_add_tag":
                result = await self.wp_client.create_tag(**arguments)
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]
            elif name == "wp_update_tag":
                tag_id = arguments.pop("id")
                result = await self.wp_client.update_tag(tag_id, **arguments)
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]
            elif name == "wp_delete_tag":
                result = await self.wp_client.delete_tag(arguments["id"])
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]

            # Users
            elif name == "wp_users_search":
                result = await self.wp_client.get_users(**arguments)
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]
            elif name == "wp_get_user":
                result = await self.wp_client.get_user(arguments["id"])
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]
            elif name == "wp_add_user":
                result = await self.wp_client.create_user(**arguments)
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]
            elif name == "wp_update_user":
                user_id = arguments.pop("id")
                result = await self.wp_client.update_user(user_id, **arguments)
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]
            elif name == "wp_delete_user":
                result = await self.wp_client.delete_user(arguments["id"], reassign=arguments.get("reassign"))
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]

            # Media
            elif name == "wp_media_search":
                result = await self.wp_client.get_media(**arguments)
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]
            elif name == "wp_get_media":
                result = await self.wp_client.get_media_item(arguments["id"])
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]
            elif name == "wp_add_media":
                result = await self.wp_client.upload_media(arguments["file_path"], **{k: v for k, v in arguments.items() if k != "file_path"})
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]
            elif name == "wp_delete_media":
                result = await self.wp_client.delete_media(arguments["id"], force=arguments.get("force", False))
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]

            # Settings
            elif name == "wp_get_site_info":
                result = await self.wp_client.get_site_info()
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]
            elif name == "wp_get_settings":
                result = await self.wp_client.get_settings()
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]
            elif name == "wp_update_settings":
                result = await self.wp_client.update_settings(**arguments)
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]

            # WooCommerce - Products
            elif name == "wc_products_search":
                result = await self.wp_client.get_products(**arguments)
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]
            elif name == "wc_get_product":
                result = await self.wp_client.get_product(arguments["id"])
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]
            elif name == "wc_add_product":
                result = await self.wp_client.create_product(**arguments)
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]
            elif name == "wc_update_product":
                product_id = arguments.pop("id")
                result = await self.wp_client.update_product(product_id, **arguments)
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]
            elif name == "wc_delete_product":
                result = await self.wp_client.delete_product(arguments["id"], force=arguments.get("force", False))
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]

            # WooCommerce - Product Categories
            elif name == "wc_list_product_categories":
                result = await self.wp_client.get_product_categories(**arguments)
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]
            elif name == "wc_add_product_category":
                result = await self.wp_client.create_product_category(**arguments)
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]
            elif name == "wc_update_product_category":
                category_id = arguments.pop("id")
                result = await self.wp_client.update_product_category(category_id, **arguments)
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]
            elif name == "wc_delete_product_category":
                result = await self.wp_client.delete_product_category(arguments["id"], force=arguments.get("force", False))
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]

            # WooCommerce - Product Tags
            elif name == "wc_list_product_tags":
                result = await self.wp_client.get_product_tags(**arguments)
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]
            elif name == "wc_add_product_tag":
                result = await self.wp_client.create_product_tag(**arguments)
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]
            elif name == "wc_update_product_tag":
                tag_id = arguments.pop("id")
                result = await self.wp_client.update_product_tag(tag_id, **arguments)
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]
            elif name == "wc_delete_product_tag":
                result = await self.wp_client.delete_product_tag(arguments["id"], force=arguments.get("force", False))
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]

            # WooCommerce - Product Brands
            elif name == "wc_list_product_brands":
                result = await self.wp_client.get_product_brands(**arguments)
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]
            elif name == "wc_add_product_brand":
                result = await self.wp_client.create_product_brand(**arguments)
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]
            elif name == "wc_update_product_brand":
                brand_id = arguments.pop("id")
                result = await self.wp_client.update_product_brand(brand_id, **arguments)
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]
            elif name == "wc_delete_product_brand":
                result = await self.wp_client.delete_product_brand(arguments["id"], force=arguments.get("force", False))
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]

            # WooCommerce - Orders
            elif name == "wc_orders_search":
                result = await self.wp_client.get_orders(**arguments)
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]
            elif name == "wc_get_order":
                result = await self.wp_client.get_order(arguments["id"])
                return [TextContent(type="text", text=json.dumps(result, indent=2, ensure_ascii=False))]

            else:
                return [TextContent(type="text", text=f"Unknown tool: {name}")]

        except Exception as e:
            return [TextContent(type="text", text=f"Error: {str(e)}")]
