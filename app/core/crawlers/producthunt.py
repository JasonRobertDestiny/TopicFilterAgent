"""Product Hunt crawler using RSS feed."""

import re
from datetime import datetime
from xml.etree import ElementTree

from app.core.crawlers.base import BaseCrawler, RawTopic


class ProductHuntCrawler(BaseCrawler):
    """Product Hunt crawler - RSS feed, no auth needed."""

    FEED_URL = "https://www.producthunt.com/feed"

    @property
    def source_name(self) -> str:
        return "producthunt"

    async def collect(self, limit: int = 50) -> list[RawTopic]:
        """Collect products from Product Hunt RSS feed."""
        topics = []

        try:
            async with self.get_client() as client:
                response = await client.get(self.FEED_URL)
                response.raise_for_status()

                root = ElementTree.fromstring(response.text)
            ns = {"atom": "http://www.w3.org/2005/Atom"}

            entries = root.findall("atom:entry", ns)[:limit]

            for entry in entries:
                try:
                    entry_id = entry.find("atom:id", ns)
                    title = entry.find("atom:title", ns)
                    link = entry.find("atom:link", ns)
                    content = entry.find("atom:content", ns)
                    published = entry.find("atom:published", ns)

                    if title is None or entry_id is None or not title.text:
                        continue

                    # Extract post ID from entry_id (tag:www.producthunt.com,2005:Post/1234567)
                    post_id = entry_id.text.split("/")[-1] if entry_id.text else "unknown"

                    # Extract description from content HTML
                    description = ""
                    if content is not None and content.text:
                        # Extract first <p> content
                        match = re.search(r"<p>\s*(.+?)\s*</p>", content.text)
                        if match:
                            description = match.group(1).strip()

                    # Combine title and description
                    topic_text = title.text or ""
                    if description:
                        topic_text = f"{title.text}: {description}"

                    # Get source URL
                    source_url = ""
                    if link is not None:
                        source_url = link.get("href") or ""

                    # Parse published date
                    published_at = None
                    if published is not None and published.text:
                        try:
                            published_at = datetime.fromisoformat(
                                published.text.replace("Z", "+00:00")
                            )
                        except ValueError:
                            pass

                    topics.append(
                        RawTopic(
                            source_id=f"ph_{post_id}",
                            topic_text=topic_text,
                            source="producthunt:vibe",  # Tagged for VIBE_BUSINESS bypass
                            source_url=source_url,
                            engagement=0,  # RSS doesn't provide upvote count
                            comments=0,
                            published_at=published_at,
                        )
                    )
                except Exception:
                    continue

        except Exception as e:
            print(f"Product Hunt crawler error: {e}")

        return topics
