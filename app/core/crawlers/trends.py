"""Google Trends crawler for trending AI/coding terms using pytrends."""

from datetime import datetime
from typing import Optional

from app.core.crawlers.base import BaseCrawler, RawTopic


class TrendsCrawler(BaseCrawler):
    """Google Trends crawler using pytrends library."""

    # AI/Tech related seed keywords for trend exploration
    SEED_KEYWORDS = [
        "AI coding",
        "ChatGPT",
        "Claude AI",
        "Cursor AI",
        "coding agent",
    ]

    @property
    def source_name(self) -> str:
        return "trends"

    async def collect(self, limit: int = 20) -> list[RawTopic]:
        """Collect trending topics from Google Trends."""
        topics = []

        try:
            from pytrends.request import TrendReq

            # Initialize pytrends with proxy if available
            import os
            proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY")
            proxies = [proxy] if proxy else []

            pytrends = TrendReq(
                hl="en-US",
                tz=480,
                timeout=(10, 25),
                proxies=proxies if proxies else None,
                retries=2,
                backoff_factor=0.1,
            )

            # Get trending searches for US
            try:
                trending = pytrends.trending_searches(pn="united_states")
                for idx, row in trending.head(limit).iterrows():
                    term = row[0]
                    if self._is_tech_related(term):
                        topics.append(RawTopic(
                            source_id=f"trends_daily_{hash(term)}",
                            topic_text=term,
                            source="trends",
                            source_url=f"https://trends.google.com/trends/explore?q={term}",
                            engagement=100 - idx,  # Higher rank = higher engagement
                            comments=0,
                            published_at=datetime.now()
                        ))
            except Exception as e:
                print(f"Trending searches error: {e}")

            # Get related queries for AI keywords
            for seed in self.SEED_KEYWORDS[:3]:  # Limit to avoid rate limits
                try:
                    pytrends.build_payload([seed], timeframe="now 7-d", geo="US")
                    related = pytrends.related_queries()

                    if seed in related and related[seed]["rising"] is not None:
                        rising = related[seed]["rising"]
                        for _, row in rising.head(5).iterrows():
                            query = row["query"]
                            value = row.get("value", 0)

                            topics.append(RawTopic(
                                source_id=f"trends_rising_{hash(query)}",
                                topic_text=query,
                                source="trends",
                                source_url=f"https://trends.google.com/trends/explore?q={query}",
                                engagement=min(100, value) if value else 50,
                                comments=0,
                                published_at=datetime.now()
                            ))
                except Exception as e:
                    print(f"Related queries error for {seed}: {e}")
                    continue

        except ImportError:
            print("pytrends not installed, skipping Google Trends crawler")
        except Exception as e:
            print(f"Google Trends crawler error: {e}")

        # Deduplicate
        seen = set()
        unique_topics = []
        for t in topics:
            key = t.topic_text.lower()
            if key not in seen:
                seen.add(key)
                unique_topics.append(t)

        return unique_topics[:limit]

    def _is_tech_related(self, term: str) -> bool:
        """Check if trending term is tech/AI related."""
        term_lower = term.lower()

        tech_keywords = [
            "ai", "gpt", "chatgpt", "claude", "gemini", "llm",
            "coding", "code", "programming", "developer",
            "software", "app", "tech", "google", "microsoft",
            "openai", "anthropic", "meta", "nvidia", "apple",
            "robot", "automation", "machine learning",
            "startup", "crypto", "bitcoin", "blockchain",
            "iphone", "android", "computer", "laptop",
        ]

        for kw in tech_keywords:
            if kw in term_lower:
                return True

        return False
