# WordPress MCP Server - Python

A lightweight **standalone Python MCP server** that connects to WordPress via REST API.

## Features

- ✅ **Standalone** - Runs independently, no WordPress plugin installation needed
- ✅ **Lightweight** - Only ~50KB Python code vs ~2,000 lines PHP
- ✅ **Easy setup** - Just `pip install` and run
- ✅ **Full WordPress support** - Posts, Pages, Categories, Tags, Users, Media, Settings
- ✅ **WooCommerce support** - Products, Orders (optional)

## Requirements

- Python 3.8+
- WordPress site with REST API enabled
- Application Password or JWT token

## Installation

```bash
# Clone or download
cd wordpress-mcp-python

# Install dependencies
pip install -r requirements.txt
```

## Configuration

Set environment variables:

```bash
export WP_URL="https://yoursite.com"
export WP_USERNAME="your_username"
export WP_PASSWORD="your_application_password"
```

### Get WordPress Application Password

1. Go to WordPress Admin → Users → Profile
2. Scroll down to **Application Passwords**
3. Create a new one (name it "MCP")
4. Copy the generated password

**Format:** `abcd-efgh-ijkl-mnop` (4 groups of 4 chars)

## Usage

### Run as MCP Server (stdio)

```bash
python mcp_server.py
```

### Test Connection

```bash
# Test with curl
curl -X GET "https://yoursite.com/wp-json/wp/v2/posts" \
  -u "username:application_password"
```

## MCP Tools Available

### Posts
- `wp_posts_search` - Search posts with pagination
- `wp_get_post` - Get post by ID
- `wp_add_post` - Create new post
- `wp_update_post` - Update post
- `wp_delete_post` - Delete post

### Pages
- `wp_pages_search` - Search pages
- `wp_get_page` - Get page by ID
- `wp_add_page` - Create new page

### Categories
- `wp_list_categories` - List all categories
- `wp_add_category` - Add new category

### Tags
- `wp_list_tags` - List all tags
- `wp_add_tag` - Add new tag

### Users
- `wp_users_search` - Search users
- `wp_get_user` - Get user by ID

### Media
- `wp_media_search` - Search media items

### Settings
- `wp_get_site_info` - Get site information
- `wp_get_settings` - Get site settings

## Claude Desktop Integration

Add to your Claude Desktop config (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "wordpress": {
      "command": "python",
      "args": ["/path/to/wordpress-mcp-python/mcp_server.py"],
      "env": {
        "WP_URL": "https://yoursite.com",
        "WP_USERNAME": "your_username",
        "WP_PASSWORD": "your_application_password"
      }
    }
  }
}
```

## Example Usage

```python
# Create a post from Python
import asyncio
from wordpress_client import WordPressClient

async def main():
    client = WordPressClient(
        base_url="https://yoursite.com",
        username="your_username",
        password="your_app_password"
    )

    # Create a post
    post = await client.create_post(
        title="Hello from Python!",
        content="This post was created via Python MCP.",
        status="draft"
    )
    print(f"Created post: {post['id']}")

asyncio.run(main())
```

## Troubleshooting

### Connection refused
- Make sure WordPress REST API is enabled
- Check your site URL is correct

### Authentication failed
- Verify Application Password is correct
- Ensure username has proper permissions

### Import errors
- Run `pip install -r requirements.txt`
- Check Python version (3.8+ required)

## Comparison: Python vs PHP

| Feature | Python MCP | PHP Plugin |
|---------|-----------|-----------|
| Installation | pip install | Upload plugin |
| Size | ~50KB | ~160KB |
| Dependencies | mcp, httpx, pyjwt | firebase/php-jwt |
| Location | Runs anywhere | Must be in WordPress |
| Update | git pull | Plugin update |

## License

MIT

## Credits

Based on WordPress MCP by Automattic.
