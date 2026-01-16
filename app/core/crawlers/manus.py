"""Manus blog crawler - HTML scraping (no RSS available)."""

import os
import re

import httpx

from app.core.crawlers.base import BaseCrawler, RawTopic


class ManusCrawler(BaseCrawler):
    """Crawl Manus blog via HTML scraping."""

    BLOG_URL = "https://manus.im/blog"

    @property
    def source_name(self) -> str:
        return "blog:manus"

    async def collect(self, limit: int = 20) -> list[RawTopic]:
        """Collect articles from Manus blog page."""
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

                # Extract blog post links from the HTML
                # Manus uses Next.js, articles are in format /blog/slug
                link_pattern = r'href="(/blog/[a-z0-9-]+)"'
                links = list(set(re.findall(link_pattern, html)))

                for slug in links[:limit]:
                    if slug == "/blog":  # Skip the blog index
                        continue

                    # Extract title from slug
                    title = slug.replace("/blog/", "").replace("-", " ").title()
                    url = f"https://manus.im{slug}"

                    topics.append(RawTopic(
                        source_id=f"manus_{slug}",
                        topic_text=f"Manus: {title}",
                        source="blog:manus",
                        source_url=url,
                        engagement=0,
                        comments=0,
                        published_at=None
                    ))

        except Exception as e:
            print(f"Manus crawler error: {e}")

        return topics[:limit]
