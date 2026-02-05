"""Base class for HTML blog crawlers without RSS feeds."""

import os
import re
from dataclasses import dataclass
from typing import Optional

import httpx

from app.core.crawlers.base import BaseCrawler, RawTopic


@dataclass
class HtmlBlogConfig:
    """Configuration for an HTML blog crawler."""

    blog_url: str
    source_name: str
    link_pattern: str
    title_prefix: str = ""


class HtmlBlogCrawler(BaseCrawler):
    """Base crawler for blogs that require HTML scraping.

    Subclasses should define CONFIG with HtmlBlogConfig.
    Override slug_to_title() for custom title extraction.
    """

    CONFIG: HtmlBlogConfig  # Must be defined by subclasses

    @property
    def source_name(self) -> str:
        return self.CONFIG.source_name

    def slug_to_title(self, slug: str) -> str:
        """Convert URL slug to title. Override for custom logic."""
        # Default: strip /blog/ prefix and convert dashes to spaces
        title_part = re.sub(r"^/blog/", "", slug)
        return title_part.replace("-", " ").title()

    async def collect(self, limit: int = 20) -> list[RawTopic]:
        """Collect articles from blog page via HTML scraping."""
        topics = []

        try:
            proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY")
            async with httpx.AsyncClient(
                timeout=30.0,
                follow_redirects=True,
                proxy=proxy
            ) as client:
                response = await client.get(self.CONFIG.blog_url)
                response.raise_for_status()
                html = response.text

                links = list(set(re.findall(self.CONFIG.link_pattern, html)))

                for slug in links[:limit]:
                    if slug == "/blog":
                        continue

                    title = self.slug_to_title(slug)
                    if self.CONFIG.title_prefix:
                        title = f"{self.CONFIG.title_prefix}: {title}"

                    # Build full URL
                    base_url = self.CONFIG.blog_url.rsplit("/blog", 1)[0]
                    url = f"{base_url}{slug}"

                    topics.append(RawTopic(
                        source_id=f"{self.CONFIG.source_name.replace('blog:', '')}_{slug}",
                        topic_text=title,
                        source=self.CONFIG.source_name,
                        source_url=url,
                        engagement=0,
                        comments=0,
                        published_at=None
                    ))

        except Exception as e:
            print(f"{self.CONFIG.source_name} crawler error: {e}")

        return topics[:limit]


# Concrete implementations

class ManusCrawler(HtmlBlogCrawler):
    """Manus blog crawler."""

    CONFIG = HtmlBlogConfig(
        blog_url="https://manus.im/blog",
        source_name="blog:manus",
        link_pattern=r'href="(/blog/[a-z0-9-]+)"',
        title_prefix="Manus",
    )


class CursorCrawler(HtmlBlogCrawler):
    """Cursor blog crawler."""

    CONFIG = HtmlBlogConfig(
        blog_url="https://www.cursor.com/blog",
        source_name="blog:cursor",
        link_pattern=r'href="(/blog/[a-z0-9-]+)"',
    )


class LovableCrawler(HtmlBlogCrawler):
    """Lovable blog crawler."""

    CONFIG = HtmlBlogConfig(
        blog_url="https://lovable.dev/blog",
        source_name="blog:lovable",
        link_pattern=r'href="(/blog/\d{4}-\d{2}-\d{2}-[a-z0-9-]+)"',
    )

    def slug_to_title(self, slug: str) -> str:
        """Strip date prefix from Lovable slugs."""
        title_part = re.sub(r"^/blog/\d{4}-\d{2}-\d{2}-", "", slug)
        return title_part.replace("-", " ").title()
