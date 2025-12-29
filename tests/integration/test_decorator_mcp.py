"""
Integration tests for WordPressMCP decorator-based server.

These tests require WordPress credentials to run.
Run with: pytest -m integration
"""

import pytest
import asyncio
from wordpress_mcp import WordPressMCP, WordPressClient


@pytest.mark.integration
class TestWordPressMCPIntegration:
    """Integration tests for WordPressMCP."""

    @pytest.fixture
    async def mcp_server(self, wp_url, wp_credentials):
        """Create a test MCP server."""
        mcp = WordPressMCP(
            name="Test WordPress MCP",
            base_url=wp_url,
            username=wp_credentials.get("username"),
            password=wp_credentials.get("password"),
            jwt_token=wp_credentials.get("jwt_token"),
        )

        # Register test tools
        @mcp.tool
        async def test_get_posts(limit: int = 5) -> dict:
            """Get test posts."""
            client = mcp.get_client()
            return await client.get_posts(per_page=limit)

        @mcp.tool
        async def test_get_post(post_id: int) -> dict:
            """Get test post by ID."""
            client = mcp.get_client()
            return await client.get_post(post_id)

        @mcp.tool
        async def test_create_post(title: str, content: str) -> dict:
            """Create test post."""
            client = mcp.get_client()
            post = await client.create_post(
                title=title,
                content=content,
                status="draft"
            )
            return {"id": post.get("id"), "title": title}

        @mcp.resource("test://posts")
        async def test_posts_resource() -> str:
            """Test resource."""
            return "Test posts resource"

        @mcp.prompt
        def test_prompt(topic: str) -> str:
            """Test prompt."""
            return f"Write about {topic}"

        return mcp

    @pytest.mark.asyncio
    async def test_mcp_tool_registration(self, mcp_server):
        """Test that tools are registered correctly."""
        tools = mcp_server.get_mcp_tools()

        assert len(tools) >= 3
        tool_names = {tool.name for tool in tools}
        assert "test_get_posts" in tool_names
        assert "test_get_post" in tool_names
        assert "test_create_post" in tool_names

    @pytest.mark.asyncio
    async def test_mcp_tool_execution(self, mcp_server):
        """Test that tools can be executed."""
        # Test get_posts
        result = await mcp_server._handle_tool_call(
            "test_get_posts",
            {"limit": 2}
        )

        assert len(result) > 0
        assert result[0].type == "text"

    @pytest.mark.asyncio
    async def test_mcp_client_connection(self, mcp_server):
        """Test WordPress client connection."""
        client = mcp_server.get_client()

        # Test connection
        info = await client.get_site_info()
        assert isinstance(info, dict)

    @pytest.mark.asyncio
    async def test_mcp_resource_registration(self, mcp_server):
        """Test that resources are registered correctly."""
        assert "test://posts" in mcp_server.resources
        resource = mcp_server.resources["test://posts"]
        assert resource["name"] == "test_posts_resource"

    @pytest.mark.asyncio
    async def test_mcp_prompt_registration(self, mcp_server):
        """Test that prompts are registered correctly."""
        assert "test_prompt" in mcp_server.prompts
        prompt = mcp_server.prompts["test_prompt"]
        assert prompt["name"] == "test_prompt"


@pytest.mark.integration
class TestWordPressMCPClient:
    """Integration tests for WordPressClient."""

    @pytest.mark.asyncio
    async def test_client_get_posts(self, wp_url, wp_credentials, skip_if_no_credentials):
        """Test getting posts from real WordPress API."""
        client = WordPressClient(
            base_url=wp_url,
            username=wp_credentials.get("username"),
            password=wp_credentials.get("password"),
            jwt_token=wp_credentials.get("jwt_token"),
        )

        posts = await client.get_posts(per_page=5)
        assert isinstance(posts, list)

    @pytest.mark.asyncio
    async def test_client_get_categories(self, wp_url, wp_credentials, skip_if_no_credentials):
        """Test getting categories."""
        client = WordPressClient(
            base_url=wp_url,
            username=wp_credentials.get("username"),
            password=wp_credentials.get("password"),
            jwt_token=wp_credentials.get("jwt_token"),
        )

        categories = await client.get_categories()
        assert isinstance(categories, list)
