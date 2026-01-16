"""Cursor blog crawler - HTML scraping (no RSS available)."""

import os
import re

import httpx

from app.core.crawlers.base import BaseCrawler, RawTopic


class CursorCrawler(BaseCrawler):
    """Crawl Cursor blog via HTML scraping."""

    BLOG_URL = "https://www.cursor.com/blog"

    @property
    def source_name(self) -> str:
        return "blog:cursor"

    async def collect(self, limit: int = 20) -> list[RawTopic]:
        """Collect articles from Cursor blog page."""
        topics = []

        try:
            proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY")
            async with httpx.AsyncClient(
                timeout=30.0,
                follow_redirects=True,
                proxy=proxy
            ) as client:
                response = await client.get(self.BLOG_URL)
                response.raise_for_status()
                html = response.text

                # Extract blog post links - Cursor uses /blog/slug format
                link_pattern = r'href="(/blog/[a-z0-9-]+)"'
                links = list(set(re.findall(link_pattern, html)))

                for slug in links[:limit]:
                    if slug == "/blog":
                        continue

                    title = slug.replace("/blog/", "").replace("-", " ").title()
                    url = f"https://www.cursor.com{slug}"

                    topics.append(RawTopic(
                        source_id=f"cursor_{slug}",
                        topic_text=title,
                        source="blog:cursor",
                        source_url=url,
                        engagement=0,
                        comments=0,
                        published_at=None
                    ))

        except Exception as e:
            print(f"Cursor crawler error: {e}")

        return topics[:limit]
