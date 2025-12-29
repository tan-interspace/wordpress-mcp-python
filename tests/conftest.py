"""Pytest configuration for wordpress_mcp tests."""

import pytest
import os


# Pytest configuration
def pytest_configure(config):
    """Configure pytest markers."""
    config.addinivalue_line(
        "markers", "integration: marks tests as integration tests (may require credentials)"
    )
    config.addinivalue_line(
        "markers", "client_progress: marks tests that spawn client progress"
    )


@pytest.fixture
def wp_url():
    """Get WordPress URL from environment or default to test value."""
    return os.getenv("WP_URL", "https://example.com")


@pytest.fixture
def wp_credentials():
    """Get WordPress credentials from environment."""
    return {
        "username": os.getenv("WP_USERNAME"),
        "password": os.getenv("WP_PASSWORD"),
        "jwt_token": os.getenv("WP_JWT_TOKEN"),
    }


@pytest.fixture
def skip_if_no_credentials(wp_credentials):
    """Skip test if no credentials are provided."""
    if not any(wp_credentials.values()):
        pytest.skip("No WordPress credentials provided")


@pytest.fixture
def mock_server():
    """Mock WordPress API responses for unit tests."""
    import respx

    with respx.mock:
        yield respx
