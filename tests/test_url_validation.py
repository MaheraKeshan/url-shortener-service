
import pytest
from pydantic import ValidationError

from app.schemas import LinkCreate


def test_accepts_valid_https_url():
    payload = LinkCreate(url="https://example.com/products")

    assert str(payload.url).startswith("https://example.com")


def test_accepts_valid_http_url():
    payload = LinkCreate(url="http://example.com")

    assert str(payload.url).startswith("http://example.com")


def test_rejects_url_with_username():
    with pytest.raises(ValidationError):
        LinkCreate(url="https://user@example.com")


def test_rejects_url_with_username_and_password():
    with pytest.raises(ValidationError):
        LinkCreate(url="https://user:password@example.com")

@pytest.mark.parametrize(
    "url",
    [
        "http://localhost",
        "http://localhost:8000",
        "http://sub.localhost",
        "http://127.0.0.1",
        "http://10.0.0.1",
        "http://192.168.1.1",
        "http://169.254.1.1",
        "http://[::1]",
        "http://[fc00::1]",
        "http://[fe80::1]",
    ],
)
def test_rejects_non_public_destinations(url):
    with pytest.raises(ValidationError):
        LinkCreate(url=url)


@pytest.mark.parametrize(
    "url",
    [
        "https://example.com",
        "https://8.8.8.8",
        "https://1.1.1.1",
    ],
)
def test_accepts_public_destinations(url):
    LinkCreate(url=url)