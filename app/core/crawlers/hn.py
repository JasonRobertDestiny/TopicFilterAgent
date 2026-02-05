"""Hacker News crawler using Firebase API."""

from datetime import datetime

from app.core.crawlers.base import BaseCrawler, RawTopic


class HNCrawler(BaseCrawler):
    """Hacker News crawler - Official Firebase API, no auth needed."""

    TOP_STORIES_URL = "https://hacker-news.firebaseio.com/v0/topstories.json"
    SHOW_STORIES_URL = "https://hacker-news.firebaseio.com/v0/showstories.json"
    ITEM_URL = "https://hacker-news.firebaseio.com/v0/item/{}.json"

    @property
    def source_name(self) -> str:
        return "hn"

    async def collect(self, limit: int = 50) -> list[RawTopic]:
        """Collect top stories from Hacker News."""
        topics = []

        try:
            # Get top story IDs
            story_ids = await self.fetch_json(self.TOP_STORIES_URL)

            # Fetch each story (limit to avoid rate issues)
            for sid in story_ids[:limit]:
                try:
                    item = await self.fetch_json(self.ITEM_URL.format(sid))

                    if item and item.get("type") == "story" and item.get("title"):
                        topics.append(RawTopic(
                            source_id=f"hn_{sid}",
                            topic_text=item.get("title", ""),
                            source="hn",
                            source_url=item.get("url") or f"https://news.ycombinator.com/item?id={sid}",
                            engagement=item.get("score", 0),
                            comments=item.get("descendants", 0),
                            published_at=datetime.fromtimestamp(item.get("time", 0))
                        ))
                except Exception:
                    continue

            # Also collect Show HN posts (tagged as VIBE_BUSINESS)
            show_ids = await self.fetch_json(self.SHOW_STORIES_URL)
            for sid in show_ids[:limit]:
                try:
                    item = await self.fetch_json(self.ITEM_URL.format(sid))

                    if item and item.get("type") == "story" and item.get("title"):
                        topics.append(RawTopic(
                            source_id=f"hn_{sid}",
                            topic_text=item.get("title", ""),
                            source="hn:vibe:show",  # Tagged for VIBE_BUSINESS bypass
                            source_url=item.get("url") or f"https://news.ycombinator.com/item?id={sid}",
                            engagement=item.get("score", 0),
                            comments=item.get("descendants", 0),
                            published_at=datetime.fromtimestamp(item.get("time", 0))
                        ))
                except Exception:
                    continue

        except Exception as e:
            print(f"HN crawler error: {e}")

        return topics
