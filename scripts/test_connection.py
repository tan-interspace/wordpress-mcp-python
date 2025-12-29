#!/usr/bin/env python3
"""
Connection test script for WordPress MCP Python.

Run this to verify your WordPress REST API connection works:
    python scripts/test_connection.py
"""

import asyncio
import sys
import os

# Add src to path for imports when running as script
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from wordpress_mcp import WordPressClient


async def test_connection():
    """Test WordPress REST API connection."""
    wp_url = os.getenv("WP_URL")
    wp_username = os.getenv("WP_USERNAME")
    wp_password = os.getenv("WP_PASSWORD")
    wp_jwt_token = os.getenv("WP_JWT_TOKEN")

    print("=" * 60)
    print("WordPress MCP Python - Connection Test")
    print("=" * 60)

    # Check required environment variables
    if not wp_url:
        print("\nError: WP_URL environment variable is required")
        print("\nSet it with:")
        print("  export WP_URL='https://yoursite.com'")
        return False

    if not wp_username and not wp_jwt_token:
        print("\nError: WP_USERNAME or WP_JWT_TOKEN is required")
        print("\nSet it with:")
        print("  export WP_USERNAME='your_username'")
        print("  # or")
        print("  export WP_JWT_TOKEN='your_jwt_token'")
        return False

    if not wp_password and not wp_jwt_token:
        print("\nError: WP_PASSWORD or WP_JWT_TOKEN is required")
        print("\nSet it with:")
        print("  export WP_PASSWORD='your_application_password'")
        return False

    print(f"\nTesting connection to: {wp_url}")
    print(f"Auth method: {'JWT' if wp_jwt_token else 'Basic Auth (Application Password)'}")
    print()

    # Initialize client
    client = WordPressClient(
        base_url=wp_url,
        username=wp_username,
        password=wp_password,
        jwt_token=wp_jwt_token,
    )

    # Test 1: Get site info
    print("Test 1: Getting site info...")
    try:
        info = await client.get_site_info()
        print(f"  Connected to: {info.get('title', 'Unknown')}")
        print(f"  Site URL: {info.get('url', 'Unknown')}")
    except Exception as e:
        print(f"  Failed: {e}")
        return False

    # Test 2: Get posts
    print("\nTest 2: Getting posts...")
    try:
        posts = await client.get_posts(per_page=5)
        print(f"  Found {len(posts)} posts")
        if posts:
            print(f"  Latest post: {posts[0].get('title', {}).get('rendered', 'N/A')}")
    except Exception as e:
        print(f"  Failed: {e}")
        return False

    # Test 3: Get categories
    print("\nTest 3: Getting categories...")
    try:
        categories = await client.get_categories()
        print(f"  Found {len(categories)} categories")
        if categories:
            print(f"  First category: {categories[0].get('name', 'N/A')}")
    except Exception as e:
        print(f"  Failed: {e}")
        return False

    print("\n" + "=" * 60)
    print("All tests passed! Connection is working.")
    print("=" * 60)
    return True


if __name__ == "__main__":
    success = asyncio.run(test_connection())
    sys.exit(0 if success else 1)
