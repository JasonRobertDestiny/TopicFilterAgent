"""Blog RSS crawler for AI company and competitor blogs."""

import asyncio
import os
from datetime import datetime
from typing import Optional

import feedparser
import httpx

from app.core.crawlers.base import BaseCrawler, RawTopic


class BlogCrawler(BaseCrawler):
    """Blog RSS crawler - Parses RSS feeds from AI companies and dev tools."""

    # Comprehensive blog RSS feeds organized by category
    BLOGS = {
        # Tier 1: Major AI Labs (highest authority)
        "openai": {
            "name": "OpenAI Blog",
            "rss": "https://openai.com/blog/rss.xml",
            "fallback": "https://openai.com/blog"
        },
        "anthropic": {
            "name": "Anthropic News",
            "rss": "https://www.anthropic.com/news/rss.xml",
            "fallback": "https://www.anthropic.com/news"
        },
        "google_ai": {
            "name": "Google AI Blog",
            "rss": "https://blog.google/technology/ai/rss/",
            "fallback": "https://blog.google/technology/ai/"
        },
        "deepmind": {
            "name": "DeepMind Blog",
            "rss": "https://deepmind.google/blog/rss.xml",
            "fallback": "https://deepmind.google/blog/"
        },
        "meta_ai": {
            "name": "Meta AI Blog",
            "rss": "https://ai.meta.com/blog/rss/",
            "fallback": "https://ai.meta.com/blog/"
        },

        # Tier 2: AI Coding Tools (competitor intelligence)
        "cursor": {
            "name": "Cursor Blog",
            "rss": "https://www.cursor.com/blog/rss.xml",
            "fallback": "https://www.cursor.com/blog"
        },
        "replit": {
            "name": "Replit Blog",
            "rss": "https://blog.replit.com/feed.xml",
            "fallback": "https://blog.replit.com"
        },
        "lovable": {
            "name": "Lovable Blog",
            "rss": "https://lovable.dev/blog/rss.xml",
            "fallback": "https://lovable.dev/blog"
        },
        "vercel": {
            "name": "Vercel Blog",
            "rss": "https://vercel.com/atom",
            "fallback": "https://vercel.com/blog"
        },
        "supabase": {
            "name": "Supabase Blog",
            "rss": "https://supabase.com/blog/rss.xml",
            "fallback": "https://supabase.com/blog"
        },

        # Tier 3: AI Newsletters and Curated Sources
        "tldr_ai": {
            "name": "TLDR AI",
            "rss": "https://tldr.tech/ai/rss",
            "fallback": "https://tldr.tech/ai"
        },
        "the_batch": {
            "name": "The Batch (DeepLearning.AI)",
            "rss": "https://www.deeplearning.ai/the-batch/feed/",
            "fallback": "https://www.deeplearning.ai/the-batch/"
        },

        # Tier 4: Developer Resources
        "langchain": {
            "name": "LangChain Blog",
            "rss": "https://blog.langchain.dev/rss/",
            "fallback": "https://blog.langchain.dev/"
        },
        "huggingface": {
            "name": "Hugging Face Blog",
            "rss": "https://huggingface.co/blog/feed.xml",
            "fallback": "https://huggingface.co/blog"
        },
    }

    @property
    def source_name(self) -> str:
        return "blog"

    def parse_date(self, entry) -> Optional[datetime]:
        """Parse publication date from RSS entry."""
        if hasattr(entry, 'published_parsed') and entry.published_parsed:
            try:
                return datetime(*entry.published_parsed[:6])
            except Exception:
                pass
        return None

    async def fetch_feed(self, client: httpx.AsyncClient, url: str) -> Optional[str]:
        """Fetch RSS feed content with timeout."""
        try:
            response = await client.get(url, timeout=10.0)
            response.raise_for_status()
            return response.text
        except Exception:
            return None

    async def collect(self, limit: int = 30) -> list[RawTopic]:
        """Collect articles from blog RSS feeds."""
        topics = []
        per_blog_limit = max(1, limit // len(self.BLOGS))

        proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY")

        async with httpx.AsyncClient(
            proxy=proxy,
            follow_redirects=True,
            timeout=15.0
        ) as client:
            # Fetch all feeds concurrently
            tasks = {
                blog_id: self.fetch_feed(client, config["rss"])
                for blog_id, config in self.BLOGS.items()
            }

            results = await asyncio.gather(*tasks.values(), return_exceptions=True)
            feed_contents = dict(zip(tasks.keys(), results))

            for blog_id, config in self.BLOGS.items():
                content = feed_contents.get(blog_id)
                if not content or isinstance(content, Exception):
                    continue

                try:
                    feed = feedparser.parse(content)

                    for entry in feed.entries[:per_blog_limit]:
                        title = entry.get("title", "")
                        if not title:
                            continue

                        link = entry.get("link", config["fallback"])
                        entry_id = entry.get("id", link)

                        topics.append(RawTopic(
                            source_id=f"blog_{blog_id}_{hash(entry_id)}",
                            topic_text=title,
                            source=f"blog:{blog_id}",  # Include blog_id for scoring boost
                            source_url=link,
                            engagement=0,
                            comments=0,
                            published_at=self.parse_date(entry)
                        ))

                except Exception as e:
                    print(f"Blog parse error for {config['name']}: {e}")
                    continue

        return topics[:limit]
