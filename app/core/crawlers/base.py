"""Base crawler class and common utilities."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Optional
import os

import httpx


@dataclass
class RawTopic:
    """Raw topic data from external source."""

    source_id: str
    topic_text: str
    source: str
    source_url: str
    engagement: int = 0
    comments: int = 0
    published_at: Optional[datetime] = None


class BaseCrawler(ABC):
    """Abstract base class for topic crawlers."""

    def __init__(self):
        self.proxy = os.environ.get('HTTPS_PROXY') or os.environ.get('HTTP_PROXY')
        self.timeout = 30

    def get_client(self) -> httpx.AsyncClient:
        """Get configured HTTP client with proxy support."""
        proxy = self.proxy if self.proxy else None
        return httpx.AsyncClient(
            timeout=self.timeout,
            proxy=proxy,
            follow_redirects=True,
        )

    async def fetch_json(self, url: str, headers: Optional[dict] = None, params: Optional[dict] = None) -> dict:
        """Fetch JSON from URL with proxy and error handling."""
        async with self.get_client() as client:
            response = await client.get(url, headers=headers, params=params)
            response.raise_for_status()
            return response.json()

    @abstractmethod
    async def collect(self, limit: int = 50) -> list[RawTopic]:
        """Collect raw topics from source. Must be implemented by subclasses."""
        pass

    @property
    @abstractmethod
    def source_name(self) -> str:
        """Return the source identifier (hn, reddit, github, etc.)."""
        pass
