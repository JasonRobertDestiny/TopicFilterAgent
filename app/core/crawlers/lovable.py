"""Lovable blog crawler - HTML scraping (RSS unreliable)."""

import os
import re

import httpx

from app.core.crawlers.base import BaseCrawler, RawTopic


class LovableCrawler(BaseCrawler):
    """Crawl Lovable blog via HTML scraping."""

    BLOG_URL = "https://lovable.dev/blog"

    @property
    def source_name(self) -> str:
        return "blog:lovable"

    async def collect(self, limit: int = 20) -> list[RawTopic]:
        """Collect articles from Lovable blog page."""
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

                # Extract blog post links - Lovable uses /blog/YYYY-MM-DD-slug format
                link_pattern = r'href="(/blog/\d{4}-\d{2}-\d{2}-[a-z0-9-]+)"'
                links = list(set(re.findall(link_pattern, html)))

                for slug in links[:limit]:
                    # Extract title from slug (remove date prefix)
                    title_part = re.sub(r'^/blog/\d{4}-\d{2}-\d{2}-', '', slug)
                    title = title_part.replace("-", " ").title()
                    url = f"https://lovable.dev{slug}"

                    topics.append(RawTopic(
                        source_id=f"lovable_{slug}",
                        topic_text=title,
                        source="blog:lovable",
                        source_url=url,
                        engagement=0,
                        comments=0,
                        published_at=None
                    ))

        except Exception as e:
            print(f"Lovable crawler error: {e}")

        return topics[:limit]
