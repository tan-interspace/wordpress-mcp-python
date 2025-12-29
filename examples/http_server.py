"""
WordPress MCP Server with HTTP Transport

This example shows how to run a WordPress MCP server with HTTP transport
for web deployment.
"""

from wordpress_mcp import WordPressMCP

# Create the MCP server
mcp = WordPressMCP(
    name="WordPress MCP HTTP Server",
)


# Register tools
@mcp.tool
async def get_posts(limit: int = 10) -> dict:
    """Get the latest WordPress posts."""
    client = mcp.get_client()
    posts = await client.get_posts(per_page=limit)
    return {
        "count": len(posts),
        "posts": posts
    }


@mcp.tool
async def get_post(post_id: int) -> dict:
    """Get a WordPress post by ID."""
    client = mcp.get_client()
    return await client.get_post(post_id)


@mcp.tool
async def create_post(title: str, content: str) -> dict:
    """Create a new WordPress post."""
    client = mcp.get_client()
    post = await client.create_post(title=title, content=content)
    return {"id": post.get("id")}


@mcp.tool
async def get_pages() -> dict:
    """Get all WordPress pages."""
    client = mcp.get_client()
    pages = await client.get_pages()
    return {
        "count": len(pages),
        "pages": pages
    }


if __name__ == "__main__":
    # Run with HTTP transport
    mcp.run(
        transport="http",
        host="0.0.0.0",
        port=8000,
        path="/mcp"
    )
