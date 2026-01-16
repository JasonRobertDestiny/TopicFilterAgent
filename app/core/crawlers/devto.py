"""Dev.to crawler using official API."""

from datetime import datetime

from app.core.crawlers.base import BaseCrawler, RawTopic


class DevToCrawler(BaseCrawler):
    """Dev.to crawler - Official API with public access."""

    API_URL = "https://dev.to/api/articles"

    # High-value tags for AI/coding content
    TAGS = [
        # AI/ML core
        "ai", "machinelearning", "llm", "gpt", "openai", "chatgpt",
        "langchain", "agents", "rag",
        # Development
        "programming", "coding", "webdev", "javascript", "python", "typescript",
        # Tutorials (how-to content gold)
        "tutorial", "beginners", "productivity", "devops",
    ]

    @property
    def source_name(self) -> str:
        return "devto"

    async def collect(self, limit: int = 30) -> list[RawTopic]:
        """Collect articles from Dev.to by tags."""
        topics = []
        seen_ids = set()

        for tag in self.TAGS:
            try:
                data = await self.fetch_json(
                    self.API_URL,
                    params={"tag": tag, "per_page": limit, "top": 7}
                )

                if not isinstance(data, list):
                    continue

                for article in data:
                    article_id = article.get("id")
                    if not article_id or article_id in seen_ids:
                        continue

                    seen_ids.add(article_id)
                    published = article.get("published_at", "")

                    topics.append(RawTopic(
                        source_id=f"devto_{article_id}",
                        topic_text=article.get("title", ""),
                        source="devto",
                        source_url=article.get("url", ""),
                        engagement=article.get("public_reactions_count", 0),
                        comments=article.get("comments_count", 0),
                        published_at=datetime.fromisoformat(published.replace("Z", "+00:00")) if published else None
                    ))

            except Exception as e:
                print(f"Dev.to crawler error for tag {tag}: {e}")
                continue

        return topics[:limit]
