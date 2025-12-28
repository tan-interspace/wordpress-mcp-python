"""
WordPress REST API Client
Communicates with WordPress site using Application Passwords or JWT.
"""

import httpx
from typing import Any, Optional, Dict, List
from urllib.parse import urljoin


class WordPressClient:
    """WordPress REST API client."""

    def __init__(
        self,
        base_url: str,
        username: Optional[str] = None,
        password: Optional[str] = None,
        jwt_token: Optional[str] = None,
    ):
        """
        Initialize WordPress client.

        Args:
            base_url: WordPress site URL (e.g., https://example.com)
            username: WordPress username (for Application Password)
            password: Application Password or user password
            jwt_token: JWT token (alternative to username/password)
        """
        self.base_url = base_url.rstrip("/")
        self.username = username
        self.password = password
        self.jwt_token = jwt_token

        # Prepare headers
        self.headers = {"Content-Type": "application/json"}

        if jwt_token:
            self.headers["Authorization"] = f"Bearer {jwt_token}"
        elif username and password:
            # Basic auth for Application Passwords
            import base64

            credentials = base64.b64encode(
                f"{username}:{password}".encode()
            ).decode()
            self.headers["Authorization"] = f"Basic {credentials}"

    def _get_url(self, path: str) -> str:
        """Get full URL for API endpoint."""
        return urljoin(self.base_url, path)

    async def _request(
        self, method: str, path: str, **kwargs
    ) -> Dict[str, Any]:
        """Make HTTP request to WordPress API."""
        async with httpx.AsyncClient() as client:
            response = await client.request(
                method,
                self._get_url(path),
                headers=self.headers,
                timeout=30.0,
                **kwargs,
            )

            if response.status_code >= 400:
                error_msg = response.text
                try:
                    error_data = response.json()
                    if "message" in error_data:
                        error_msg = error_data["message"]
                except:
                    pass
                raise Exception(f"WordPress API error ({response.status_code}): {error_msg}")

            return response.json()

    # Posts
    async def get_posts(
        self,
        page: int = 1,
        per_page: int = 10,
        search: Optional[str] = None,
        status: str = "publish",
        **kwargs
    ) -> List[Dict[str, Any]]:
        """Get posts."""
        params = {"page": page, "per_page": per_page, "status": status, **kwargs}
        if search:
            params["search"] = search
        return await self._request("GET", "/wp/v2/posts", params=params)

    async def get_post(self, post_id: int) -> Dict[str, Any]:
        """Get single post by ID."""
        return await self._request("GET", f"/wp/v2/posts/{post_id}")

    async def create_post(
        self,
        title: str,
        content: str,
        status: str = "draft",
        excerpt: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Create a new post."""
        data = {
            "title": title,
            "content": content,
            "status": status,
            **kwargs
        }
        if excerpt:
            data["excerpt"] = excerpt
        return await self._request("POST", "/wp/v2/posts", json=data)

    async def update_post(
        self, post_id: int, **kwargs
    ) -> Dict[str, Any]:
        """Update a post."""
        return await self._request("POST", f"/wp/v2/posts/{post_id}", json=kwargs)

    async def delete_post(self, post_id: int, force: bool = False) -> Dict[str, Any]:
        """Delete a post."""
        params = {"force": "true" if force else "false"}
        return await self._request("DELETE", f"/wp/v2/posts/{post_id}", params=params)

    # Pages
    async def get_pages(
        self, page: int = 1, per_page: int = 10, **kwargs
    ) -> List[Dict[str, Any]]:
        """Get pages."""
        params = {"page": page, "per_page": per_page, **kwargs}
        return await self._request("GET", "/wp/v2/pages", params=params)

    async def get_page(self, page_id: int) -> Dict[str, Any]:
        """Get single page by ID."""
        return await self._request("GET", f"/wp/v2/pages/{page_id}")

    async def create_page(
        self, title: str, content: str, status: str = "draft", **kwargs
    ) -> Dict[str, Any]:
        """Create a new page."""
        data = {"title": title, "content": content, "status": status, **kwargs}
        return await self._request("POST", "/wp/v2/pages", json=data)

    async def update_page(self, page_id: int, **kwargs) -> Dict[str, Any]:
        """Update a page."""
        return await self._request("POST", f"/wp/v2/pages/{page_id}", json=kwargs)

    async def delete_page(self, page_id: int) -> Dict[str, Any]:
        """Delete a page."""
        return await self._request("DELETE", f"/wp/v2/pages/{page_id}")

    # Categories
    async def get_categories(self, **kwargs) -> List[Dict[str, Any]]:
        """Get categories."""
        return await self._request("GET", "/wp/v2/categories", params=kwargs)

    async def create_category(
        self, name: str, description: Optional[str] = None, **kwargs
    ) -> Dict[str, Any]:
        """Create a category."""
        data = {"name": name, **kwargs}
        if description:
            data["description"] = description
        return await self._request("POST", "/wp/v2/categories", json=data)

    # Tags
    async def get_tags(self, **kwargs) -> List[Dict[str, Any]]:
        """Get tags."""
        return await self._request("GET", "/wp/v2/tags", params=kwargs)

    async def create_tag(
        self, name: str, description: Optional[str] = None, **kwargs
    ) -> Dict[str, Any]:
        """Create a tag."""
        data = {"name": name, **kwargs}
        if description:
            data["description"] = description
        return await self._request("POST", "/wp/v2/tags", json=data)

    # Users
    async def get_users(
        self, page: int = 1, per_page: int = 10, **kwargs
    ) -> List[Dict[str, Any]]:
        """Get users."""
        params = {"page": page, "per_page": per_page, **kwargs}
        return await self._request("GET", "/wp/v2/users", params=params)

    async def get_user(self, user_id: int) -> Dict[str, Any]:
        """Get user by ID."""
        return await self._request("GET", f"/wp/v2/users/{user_id}")

    # Media
    async def get_media(
        self, page: int = 1, per_page: int = 10, **kwargs
    ) -> List[Dict[str, Any]]:
        """Get media items."""
        params = {"page": page, "per_page": per_page, **kwargs}
        return await self._request("GET", "/wp/v2/media", params=params)

    async def upload_media(self, file_path: str, **kwargs) -> Dict[str, Any]:
        """Upload media file."""
        with open(file_path, "rb") as f:
            files = {"file": f}
            return await self._request("POST", "/wp/v2/media", files=files, data=kwargs)

    # Settings
    async def get_settings(self) -> Dict[str, Any]:
        """Get site settings."""
        return await self._request("GET", "/wp/v2/settings")

    async def get_site_info(self) -> Dict[str, Any]:
        """Get site information."""
        return await self._request("GET", "/wp/v2/settings")

    # WooCommerce (if available)
    async def get_products(
        self, page: int = 1, per_page: int = 10, **kwargs
    ) -> List[Dict[str, Any]]:
        """Get WooCommerce products."""
        params = {"page": page, "per_page": per_page, **kwargs}
        return await self._request("GET", "/wc/v3/products", params=params)

    async def get_product(self, product_id: int) -> Dict[str, Any]:
        """Get product by ID."""
        return await self._request("GET", f"/wc/v3/products/{product_id}")

    async def create_product(self, **kwargs) -> Dict[str, Any]:
        """Create a product."""
        return await self._request("POST", "/wc/v3/products", json=kwargs)
