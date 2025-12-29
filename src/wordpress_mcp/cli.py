"""
Command-line interface for WordPress MCP.

Uses cyclopts for argument parsing and rich for terminal output.
"""

import os
import sys
from pathlib import Path
from typing import Optional, Annotated

# Load .env file
from dotenv import load_dotenv
load_dotenv()

import cyclopts
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from wordpress_mcp import WordPressClient
from wordpress_mcp.server import WordPressMCPServer
from wordpress_mcp.__about__ import __version__, __author__

# Create console for rich output
console = Console()

# Create CLI app
app = cyclopts.App(
    name="wordpress-mcp",
    version=f"wordpress-mcp {__version__}",
    help_format="markdown",
)


@app.default
def run_server(
    transport: Annotated[str, cyclopts.Parameter(name=["-t", "--transport"], help="Transport type: stdio, http, or sse")] = "stdio",
    host: Annotated[str, cyclopts.Parameter(name=["-h", "--host"], help="Host for HTTP/SSE transports")] = "127.0.0.1",
    port: Annotated[int, cyclopts.Parameter(name=["-p", "--port"], help="Port for HTTP/SSE transports")] = 8000,
    path: Annotated[str, cyclopts.Parameter(name=["--path"], help="Path for HTTP transport")] = "/mcp",
    base_url: Annotated[Optional[str], cyclopts.Parameter(name=["-u", "--url"], help="WordPress site URL (overrides WP_URL env var)")] = None,
    username: Annotated[Optional[str], cyclopts.Parameter(name=["-U", "--username"], help="WordPress username (overrides WP_USERNAME env var)")] = None,
    password: Annotated[Optional[str], cyclopts.Parameter(name=["-P", "--password"], help="Application password (overrides WP_PASSWORD env var)")] = None,
    jwt_token: Annotated[Optional[str], cyclopts.Parameter(name=["-j", "--jwt"], help="JWT token (overrides WP_JWT_TOKEN env var)")] = None,
):
    """Run the WordPress MCP server."""
    import asyncio

    # Set environment variables if provided via CLI
    if base_url:
        os.environ["WP_URL"] = base_url
    if username:
        os.environ["WP_USERNAME"] = username
    if password:
        os.environ["WP_PASSWORD"] = password
    if jwt_token:
        os.environ["WP_JWT_TOKEN"] = jwt_token

    console.print(
        Panel(
            f"[bold green]WordPress MCP Server[/bold green]\n"
            f"Transport: {transport}\n"
            f"URL: {base_url or os.getenv('WP_URL', 'not set')}",
            title="Starting",
        )
    )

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

        if transport == "stdio":
            async with stdio_server() as (read_stream, write_stream):
                await mcp_server.server.run(
                    read_stream,
                    write_stream,
                    mcp_server.server.create_initialization_options(),
                )
        elif transport == "http":
            # Use uvicorn to serve HTTP
            import uvicorn
            from starlette.applications import Starlette
            from starlette.routing import Route
            from starlette.responses import JSONResponse

            async def handle_mcp(request):
                return JSONResponse({
                    "jsonrpc": "2.0",
                    "result": {
                        "tools": [t.model_dump() for t in mcp_server.get_tools()]
                    }
                })

            app = Starlette(routes=[Route(path, handle_mcp, methods=["POST", "GET"])])
            config = uvicorn.Config(app, host=host, port=port)
            server = uvicorn.Server(config)
            await server.serve()
        else:
            raise ValueError(f"Unknown transport: {transport}")

    asyncio.run(run())


@app.command
def test(
    base_url: Annotated[Optional[str], cyclopts.Parameter(name=["-u", "--url"], help="WordPress site URL")] = None,
    username: Annotated[Optional[str], cyclopts.Parameter(name=["-U", "--username"], help="WordPress username")] = None,
    password: Annotated[Optional[str], cyclopts.Parameter(name=["-P", "--password"], help="Application password")] = None,
):
    """Test WordPress connection."""
    import asyncio

    async def run_test():
        client = WordPressClient(
            base_url=base_url or os.getenv("WP_URL", ""),
            username=username or os.getenv("WP_USERNAME"),
            password=password or os.getenv("WP_PASSWORD"),
            jwt_token=os.getenv("WP_JWT_TOKEN"),
        )

        console.print("[bold cyan]Testing WordPress connection...[/bold cyan]")

        # Test site info
        try:
            info = await client.get_site_info()
            console.print(f"[green]Connected to:[/green] {info.get('title', 'Unknown')}")
            console.print(f"[green]Site URL:[/green] {info.get('url', 'Unknown')}")
        except Exception as e:
            console.print(f"[red]Error:[/red] {e}")
            return False

        # Test posts
        try:
            posts = await client.get_posts(per_page=5)
            console.print(f"[green]Found {len(posts)} posts[/green]")
            if posts:
                console.print(f"[green]Latest post:[/green] {posts[0].get('title', {}).get('rendered', 'N/A')}")
        except Exception as e:
            console.print(f"[red]Error fetching posts:[/red] {e}")
            return False

        console.print("[bold green]Connection test passed![/bold green]")
        return True

    return asyncio.run(run_test())


@app.command
def list(
    base_url: Annotated[Optional[str], cyclopts.Parameter(name=["-u", "--url"], help="WordPress site URL")] = None,
    content_type: Annotated[str, cyclopts.Parameter(name=["-c", "--content"], help="Content type: posts, pages, categories, tags, users, media")] = "posts",
    limit: Annotated[int, cyclopts.Parameter(name=["-l", "--limit"], help="Number of items to list")] = 10,
):
    """List WordPress content."""
    import asyncio

    async def run_list():
        client = WordPressClient(
            base_url=base_url or os.getenv("WP_URL", ""),
            username=os.getenv("WP_USERNAME"),
            password=os.getenv("WP_PASSWORD"),
            jwt_token=os.getenv("WP_JWT_TOKEN"),
        )

        console.print(f"[bold cyan]Listing {content_type}...[/bold cyan]")

        # Route to appropriate method
        if content_type == "posts":
            items = await client.get_posts(per_page=limit)
        elif content_type == "pages":
            items = await client.get_pages(per_page=limit)
        elif content_type == "categories":
            items = await client.get_categories(per_page=limit)
        elif content_type == "tags":
            items = await client.get_tags(per_page=limit)
        elif content_type == "users":
            items = await client.get_users(per_page=limit)
        elif content_type == "media":
            items = await client.get_media(per_page=limit)
        else:
            console.print(f"[red]Unknown content type: {content_type}[/red]")
            return

        # Display in table
        table = Table(title=f"{content_type.capitalize()} ({len(items)} items)")
        table.add_column("ID", style="cyan")
        table.add_column("Title/Name", style="green")
        table.add_column("Status", style="yellow")

        for item in items[:limit]:
            item_id = item.get("id", "N/A")

            if content_type in ["posts", "pages"]:
                title = item.get("title", {}).get("rendered", "N/A")
                status = item.get("status", "N/A")
            else:
                title = item.get("name", "N/A")
                status = "N/A"

            table.add_row(str(item_id), title[:50], status)

        console.print(table)

    asyncio.run(run_list())


@app.command
def create(
    base_url: Annotated[Optional[str], cyclopts.Parameter(name=["-u", "--url"], help="WordPress site URL")] = None,
    content_type: Annotated[str, cyclopts.Parameter(name=["-c", "--content"], help="Content type: post, page, category, tag")] = "post",
    title: Annotated[str, cyclopts.Parameter(name=["-t", "--title"], help="Title")] = "",
    content: Annotated[Optional[str], cyclopts.Parameter(name=["--content"], help="Content (for posts/pages)")] = None,
    status: Annotated[str, cyclopts.Parameter(name=["-s", "--status"], help="Status: draft, publish, pending")] = "draft",
):
    """Create WordPress content."""
    import asyncio

    async def run_create():
        client = WordPressClient(
            base_url=base_url or os.getenv("WP_URL", ""),
            username=os.getenv("WP_USERNAME"),
            password=os.getenv("WP_PASSWORD"),
            jwt_token=os.getenv("WP_JWT_TOKEN"),
        )

        if not title:
            console.print("[red]Error: Title is required[/red]")
            return

        console.print(f"[bold cyan]Creating {content_type}...[/bold cyan]")

        try:
            if content_type == "post":
                if not content:
                    content_str = console.input("[yellow]Enter content:[/yellow] ")
                result = await client.create_post(
                    title=title,
                    content=content or content_str,
                    status=status,
                )
            elif content_type == "page":
                if not content:
                    content_str = console.input("[yellow]Enter content:[/yellow] ")
                result = await client.create_page(
                    title=title,
                    content=content or content_str,
                    status=status,
                )
            elif content_type == "category":
                result = await client.create_category(name=title)
            elif content_type == "tag":
                result = await client.create_tag(name=title)
            else:
                console.print(f"[red]Unknown content type: {content_type}[/red]")
                return

            console.print(f"[green]Created {content_type} with ID:[/green] {result.get('id')}")

        except Exception as e:
            console.print(f"[red]Error:[/red] {e}")

    asyncio.run(run_create())


@app.command
def dev():
    """Start development server with auto-reload."""
    import subprocess

    console.print("[bold yellow]Starting development server with watchfiles...[/bold yellow]")

    # Use watchfiles to auto-reload on changes
    try:
        subprocess.run(
            [
                "watchfiles",
                "wordpress-mcp",
                "src/wordpress_mcp",
                "--ignore-paths",
                ".venv,__pycache__",
            ]
        )
    except FileNotFoundError:
        console.print("[red]watchfiles not installed. Install with:[/red]")
        console.print("pip install watchfiles")
        console.print("\n[yellow]Falling back to normal server...[/yellow]")
        run_server()


def main():
    """Entry point for wordpress-mcp command."""
    try:
        app()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted[/yellow]")
        sys.exit(0)


if __name__ == "__main__":
    main()
