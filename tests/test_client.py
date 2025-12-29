"""Tests for WordPressClient."""

import pytest
from wordpress_mcp import WordPressClient


class TestWordPressClient:
    """Test WordPress REST API client."""

    def test_init_with_basic_auth(self):
        """Test client initialization with Basic Auth credentials."""
        client = WordPressClient(
            base_url="https://example.com",
            username="testuser",
            password="testpass"
        )
        assert client.base_url == "https://example.com"
        assert client.username == "testuser"
        assert client.password == "testpass"
        assert "Authorization" in client.headers
        assert client.headers["Authorization"].startswith("Basic ")

    def test_init_with_jwt(self):
        """Test client initialization with JWT token."""
        client = WordPressClient(
            base_url="https://example.com",
            jwt_token="test.jwt.token"
        )
        assert client.base_url == "https://example.com"
        assert client.jwt_token == "test.jwt.token"
        assert "Authorization" in client.headers
        assert client.headers["Authorization"] == "Bearer test.jwt.token"

    def test_base_url_trailing_slash(self):
        """Test that base_url trailing slash is removed."""
        client = WordPressClient(
            base_url="https://example.com/",
            username="user",
            password="pass"
        )
        assert client.base_url == "https://example.com"

    def test_get_url(self):
        """Test URL construction for API endpoints."""
        client = WordPressClient(
            base_url="https://example.com",
            username="user",
            password="pass"
        )
        assert client._get_url("/wp/v2/posts") == "https://example.com/wp/v2/posts"
        assert client._get_url("wp/v2/pages") == "https://example.com/wp/v2/pages"

    @pytest.mark.asyncio
    async def test_get_posts_request_params(self):
        """Test that get_posts passes correct parameters."""
        from unittest.mock import AsyncMock, patch

        client = WordPressClient(
            base_url="https://example.com",
            username="user",
            password="pass"
        )

        # Mock the _request method
        client._request = AsyncMock(return_value=[])

        await client.get_posts(page=2, per_page=20, search="test")

        # Verify _request was called with correct params
        client._request.assert_called_once_with(
            "GET",
            "/wp/v2/posts",
            params={"page": 2, "per_page": 20, "status": "publish", "search": "test"}
        )

    @pytest.mark.asyncio
    async def test_get_post_by_id(self):
        """Test getting a single post by ID."""
        from unittest.mock import AsyncMock

        client = WordPressClient(
            base_url="https://example.com",
            username="user",
            password="pass"
        )

        expected_post = {"id": 123, "title": "Test Post"}
        client._request = AsyncMock(return_value=expected_post)

        result = await client.get_post(123)

        assert result == expected_post
        client._request.assert_called_once_with("GET", "/wp/v2/posts/123")

    @pytest.mark.asyncio
    async def test_create_post(self):
        """Test creating a new post."""
        from unittest.mock import AsyncMock

        client = WordPressClient(
            base_url="https://example.com",
            username="user",
            password="pass"
        )

        expected_response = {"id": 456, "title": "New Post", "status": "draft"}
        client._request = AsyncMock(return_value=expected_response)

        result = await client.create_post(
            title="New Post",
            content="Post content",
            status="draft"
        )

        assert result == expected_response

    @pytest.mark.asyncio
    async def test_error_handling(self):
        """Test error handling for API errors."""
        from unittest.mock import AsyncMock, patch
        import httpx

        client = WordPressClient(
            base_url="https://example.com",
            username="user",
            password="pass"
        )

        # Mock a 404 response
        mock_response = AsyncMock()
        mock_response.status_code = 404
        mock_response.text = "Not found"
        mock_response.json.side_effect = Exception("Invalid JSON")

        with patch('httpx.AsyncClient') as mock_client:
            mock_client.return_value.__aenter__.return_value.request.return_value = mock_response

            with pytest.raises(Exception) as exc_info:
                await client._request("GET", "/wp/v2/posts/999999")

            assert "404" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_empty_response_handling(self):
        """Test handling of empty responses."""
        from unittest.mock import AsyncMock, patch

        client = WordPressClient(
            base_url="https://example.com",
            username="user",
            password="pass"
        )

        # Mock an empty response with status 200
        mock_response = AsyncMock()
        mock_response.status_code = 200
        mock_response.content = b""

        with patch('httpx.AsyncClient') as mock_client:
            mock_client.return_value.__aenter__.return_value.request.return_value = mock_response

            result = await client._request("GET", "/wp/v2/posts")

            assert result == []


class TestWordPressClientIntegration:
    """Integration tests with real WordPress API (requires credentials)."""

    @pytest.mark.asyncio
    async def test_connection(self, wp_url, wp_credentials, skip_if_no_credentials):
        """Test real connection to WordPress API."""
        client = WordPressClient(
            base_url=wp_url,
            username=wp_credentials["username"],
            password=wp_credentials["password"],
            jwt_token=wp_credentials["jwt_token"],
        )

        # Test getting site info
        info = await client.get_site_info()
        assert isinstance(info, dict)

    @pytest.mark.asyncio
    async def test_get_posts(self, wp_url, wp_credentials, skip_if_no_credentials):
        """Test getting posts from real WordPress API."""
        client = WordPressClient(
            base_url=wp_url,
            username=wp_credentials["username"],
            password=wp_credentials["password"],
            jwt_token=wp_credentials["jwt_token"],
        )

        posts = await client.get_posts(per_page=5)
        assert isinstance(posts, list)
