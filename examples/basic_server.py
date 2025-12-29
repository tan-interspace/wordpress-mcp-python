"""
Basic WordPress MCP Server Example

This example shows how to create a simple WordPress MCP server
using the FastMCP-style decorator pattern.
"""

from wordpress_mcp import WordPressMCP

# Create the MCP server
mcp = WordPressMCP(
    name="My WordPress Site",
    # Or use environment variables: WP_URL, WP_USERNAME, WP_PASSWORD
)


# Register tools using decorators
@mcp.tool
async def get_latest_posts(limit: int = 10) -> dict:
    """Get the latest WordPress posts."""
    client = mcp.get_client()
    posts = await client.get_posts(per_page=limit)
    return {
        "count": len(posts),
        "posts": posts
    }


@mcp.tool
async def get_post_by_id(post_id: int) -> dict:
    """Get a single WordPress post by ID."""
    client = mcp.get_client()
    post = await client.get_post(post_id)
    return post


@mcp.tool
async def create_post(title: str, content: str, status: str = "draft") -> dict:
    """Create a new WordPress post.

    Args:
        title: Post title
        content: Post content
        status: Post status (draft, publish, pending)
    """
    client = mcp.get_client()
    post = await client.create_post(
        title=title,
        content=content,
        status=status
    )
    return {"id": post.get("id"), "title": post.get("title", {}).get("raw")}


@mcp.tool
async def search_posts(query: str, limit: int = 10) -> dict:
    """Search WordPress posts by keyword.

    Args:
        query: Search query
        limit: Maximum number of results
    """
    client = mcp.get_client()
    posts = await client.get_posts(search=query, per_page=limit)
    return {
        "query": query,
        "count": len(posts),
        "posts": posts
    }


@mcp.tool
async def get_categories() -> dict:
    """Get all WordPress categories."""
    client = mcp.get_client()
    categories = await client.get_categories()
    return {
        "count": len(categories),
        "categories": categories
    }


# Register a resource
@mcp.resource("wordpress://posts/latest")
async def latest_posts_resource() -> str:
    """Resource for the latest posts."""
    client = mcp.get_client()
    posts = await client.get_posts(per_page=5)
    return f"Latest {len(posts)} posts from WordPress"


# Register a prompt
@mcp.prompt
def summarize_posts(post_count: int = 5) -> str:
    """Generate a prompt for summarizing recent posts."""
    return f"""Please summarize the {post_count} most recent WordPress posts.

For each post, provide:
1. Post title
2. Brief summary of content
3. Main topics covered
"""


if __name__ == "__main__":
    # Run the server (uses STDIO transport by default)
    mcp.run()
