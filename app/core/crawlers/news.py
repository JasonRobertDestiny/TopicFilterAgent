"""NewsAPI crawler for AI/tech news."""

import os
from datetime import datetime, timedelta

from app.core.crawlers.base import BaseCrawler, RawTopic


class NewsAPICrawler(BaseCrawler):
    """NewsAPI crawler - Requires NEWS_API_KEY environment variable."""

    API_URL = "https://newsapi.org/v2/everything"

    # Search queries for AI/coding topics
    QUERIES = [
        "artificial intelligence coding",
        "AI agent development",
        "GPT AI tools",
        "coding assistant AI",
        "multi-agent AI system",
        "LLM fine-tuning",
    ]

    # Trusted tech news domains
    DOMAINS = [
        "techcrunch.com",
        "theverge.com",
        "wired.com",
        "arstechnica.com",
        "venturebeat.com",
        "thenextweb.com",
    ]

    @property
    def source_name(self) -> str:
        return "news"

    async def collect(self, limit: int = 30) -> list[RawTopic]:
        """Collect news articles from NewsAPI."""
        api_key = os.environ.get("NEWS_API_KEY")
        if not api_key:
            print("NewsAPI crawler: NEWS_API_KEY not set, skipping")
            return []

        topics = []
        seen_urls = set()
        per_query_limit = max(10, limit // len(self.QUERIES))

        # Date range: last 7 days
        from_date = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")

        for query in self.QUERIES:
            try:
                data = await self.fetch_json(
                    self.API_URL,
                    headers={"X-Api-Key": api_key},
                    params={
                        "q": query,
                        "from": from_date,
                        "sortBy": "relevancy",
                        "language": "en",
                        "pageSize": per_query_limit,
                        "domains": ",".join(self.DOMAINS),
                    }
                )

                for article in data.get("articles", []):
                    url = article.get("url", "")
                    if not url or url in seen_urls:
                        continue

                    seen_urls.add(url)
                    title = article.get("title", "")
                    if not title or title == "[Removed]":
                        continue

                    published = article.get("publishedAt", "")

                    topics.append(RawTopic(
                        source_id=f"news_{hash(url)}",
                        topic_text=title,
                        source="news",
                        source_url=url,
                        engagement=0,  # NewsAPI doesn't provide engagement
                        comments=0,
                        published_at=datetime.fromisoformat(
                            published.replace("Z", "+00:00")
                        ) if published else None
                    ))

            except Exception as e:
                print(f"NewsAPI crawler error for query '{query}': {e}")
                continue

        return topics[:limit]
