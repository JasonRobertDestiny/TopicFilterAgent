"""Crawler registry and factory."""

from app.core.crawlers.base import BaseCrawler, RawTopic
from app.core.crawlers.hn import HNCrawler
from app.core.crawlers.reddit import RedditCrawler
from app.core.crawlers.github import GitHubCrawler
from app.core.crawlers.devto import DevToCrawler
from app.core.crawlers.blog import BlogCrawler
from app.core.crawlers.news import NewsAPICrawler
from app.core.crawlers.trends import TrendsCrawler
from app.core.crawlers.html_blog import ManusCrawler, CursorCrawler, LovableCrawler
from app.core.crawlers.producthunt import ProductHuntCrawler


# Registry of available crawlers with metadata
CRAWLER_REGISTRY = {
    # Tier 1: High-signal daily sources
    "hn": {
        "class": HNCrawler,
        "name": "Hacker News",
        "frequency": "daily",
        "priority": 1,
    },
    "reddit": {
        "class": RedditCrawler,
        "name": "Reddit",
        "frequency": "daily",
        "priority": 1,
    },
    "github": {
        "class": GitHubCrawler,
        "name": "GitHub Trending",
        "frequency": "daily",
        "priority": 1,
    },

    # Tier 2: Content sources
    "devto": {
        "class": DevToCrawler,
        "name": "Dev.to",
        "frequency": "daily",
        "priority": 2,
    },
    "blog": {
        "class": BlogCrawler,
        "name": "AI Company Blogs",
        "frequency": "daily",
        "priority": 2,
    },

    # Tier 3: News and trends
    "news": {
        "class": NewsAPICrawler,
        "name": "NewsAPI",
        "frequency": "daily",
        "priority": 3,
        "requires": "NEWS_API_KEY",
    },
    "trends": {
        "class": TrendsCrawler,
        "name": "Google Trends",
        "frequency": "weekly",
        "priority": 3,
    },
    "manus": {
        "class": ManusCrawler,
        "name": "Manus Blog",
        "frequency": "daily",
        "priority": 2,
    },
    "cursor": {
        "class": CursorCrawler,
        "name": "Cursor Blog",
        "frequency": "daily",
        "priority": 2,
    },
    "lovable": {
        "class": LovableCrawler,
        "name": "Lovable Blog",
        "frequency": "daily",
        "priority": 2,
    },
    "producthunt": {
        "class": ProductHuntCrawler,
        "name": "Product Hunt",
        "frequency": "daily",
        "priority": 2,
    },
}


def get_crawler(source: str) -> BaseCrawler:
    """Get crawler instance by source name."""
    config = CRAWLER_REGISTRY.get(source)
    if not config:
        raise ValueError(f"Unknown crawler source: {source}")
    return config["class"]()


def get_all_crawlers() -> list[BaseCrawler]:
    """Get instances of all registered crawlers."""
    return [config["class"]() for config in CRAWLER_REGISTRY.values()]


def get_crawlers_by_priority(priority: int = None) -> list[BaseCrawler]:
    """Get crawlers filtered by priority level."""
    crawlers = []
    for config in CRAWLER_REGISTRY.values():
        if priority is None or config.get("priority", 99) <= priority:
            crawlers.append(config["class"]())
    return crawlers


def list_sources() -> list[dict]:
    """List all available sources with metadata."""
    return [
        {
            "source": source,
            "name": config["name"],
            "frequency": config.get("frequency", "daily"),
            "priority": config.get("priority", 99),
            "requires": config.get("requires"),
        }
        for source, config in CRAWLER_REGISTRY.items()
    ]


__all__ = [
    'BaseCrawler',
    'RawTopic',
    'HNCrawler',
    'RedditCrawler',
    'GitHubCrawler',
    'DevToCrawler',
    'BlogCrawler',
    'NewsAPICrawler',
    'TrendsCrawler',
    'ManusCrawler',
    'CursorCrawler',
    'LovableCrawler',
    'ProductHuntCrawler',
    'CRAWLER_REGISTRY',
    'get_crawler',
    'get_all_crawlers',
    'get_crawlers_by_priority',
    'list_sources',
]
