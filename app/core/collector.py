"""Topic collector orchestrator."""

import asyncio
from datetime import datetime, timezone
from typing import Optional

from app.extensions import db
from app.models.topic import FilteredTopic
from app.core.crawlers import get_all_crawlers, get_crawler, RawTopic
from app.core.matcher import TopicMatcher
from app.core.scorer import TopicScorer


class TopicCollector:
    """Orchestrates topic collection, filtering, and storage."""

    # Competitor blogs auto-included for competitive intelligence
    COMPETITOR_BLOGS = {
        "blog:cursor", "blog:replit", "blog:lovable",
        "blog:vercel", "blog:supabase", "blog:manus",
    }

    # Search sources bypass relevance filtering (direct keyword search results)
    SEARCH_SOURCES = {
        "reddit:search", "hn:search", "github:search",
    }

    # VIBE_BUSINESS subreddits - bypass filtering, auto-classify as VIBE_BUSINESS
    VIBE_BUSINESS_SOURCES = {
        # Vibe coding communities
        "reddit:vibe:vibecoding", "reddit:vibe:cursor", "reddit:vibe:VibeCodeDevs",
        # Reddit entrepreneurship subreddits
        "reddit:vibe:SideProject", "reddit:vibe:Entrepreneur",
        "reddit:vibe:startups", "reddit:vibe:SaaS",
        "reddit:vibe:indiehackers", "reddit:vibe:nocode",
        "reddit:vibe:smallbusiness", "reddit:vibe:ecommerce",
        "reddit:vibe:growthhacking", "reddit:vibe:digitalnomad",
        "reddit:vibe:freelance", "reddit:vibe:slavelabour",
        "reddit:vibe:juststart", "reddit:vibe:EntrepreneurRideAlong",
        "reddit:vibe:SAAS_Sales", "reddit:vibe:microsaas",
        "reddit:vibe:buildinpublic",
        "producthunt:vibe",  # Product Hunt - all products/startups
        "hn:vibe:show",  # HN Show HN - product launches
    }

    def __init__(self, min_score: int = 50, freshness_hours: int = 72):
        self.matcher = TopicMatcher()
        self.scorer = TopicScorer(freshness_hours=freshness_hours)
        self.min_score = min_score

    def is_competitor_source(self, source: str) -> bool:
        """Check if source is a competitor we track for intelligence."""
        return source in self.COMPETITOR_BLOGS

    def is_search_source(self, source: str) -> bool:
        """Check if source is a direct search result (bypass filtering)."""
        return source in self.SEARCH_SOURCES or source.endswith(":search")

    def is_vibe_business_source(self, source: str) -> bool:
        """Check if source is a VIBE_BUSINESS-focused source (bypass filtering)."""
        return (source in self.VIBE_BUSINESS_SOURCES or
                source.startswith("reddit:vibe:") or
                source.startswith("producthunt:vibe") or
                source.startswith("hn:vibe:"))

    def should_bypass_filter(self, source: str) -> bool:
        """Check if source should bypass relevance filtering."""
        return (self.is_competitor_source(source) or
                self.is_search_source(source) or
                self.is_vibe_business_source(source))

    async def collect_from_source(self, source: str, limit: int = 50) -> list[RawTopic]:
        """Collect topics from a single source."""
        crawler = get_crawler(source)
        return await crawler.collect(limit=limit)

    async def collect_all(self, sources: Optional[list[str]] = None) -> list[RawTopic]:
        """Collect topics from all sources concurrently."""
        if sources:
            crawlers = [get_crawler(s) for s in sources]
        else:
            crawlers = get_all_crawlers()

        tasks = [crawler.collect() for crawler in crawlers]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        all_topics = []
        for result in results:
            if isinstance(result, list):
                all_topics.extend(result)

        return all_topics

    def process_topic(self, raw: RawTopic, existing_ids: set[str]) -> Optional[FilteredTopic]:
        """Process a raw topic through matching and scoring.

        Args:
            raw: Raw topic from crawler
            existing_ids: Set of source_ids already in database (for duplicate check)

        Returns:
            FilteredTopic if topic passes filters, None otherwise
        """
        # Skip duplicates (O(1) set lookup instead of DB query)
        if raw.source_id in existing_ids:
            return None

        # Check if source should bypass filtering
        bypass_filter = self.should_bypass_filter(raw.source)

        # Match against keywords
        match_result = self.matcher.quick_match(raw.topic_text)

        # Skip non-relevant unless bypass is enabled
        if not match_result.is_relevant and not bypass_filter:
            return None

        # Override relevance for bypass sources
        if bypass_filter and not match_result.is_relevant:
            match_result.is_relevant = True
            match_result.relevance_score = 0.8  # High relevance for bypass sources
            if self.is_vibe_business_source(raw.source):
                match_result.matched_category = "vibe_business_source"
                match_result.reasoning = "Auto-included: VIBE_BUSINESS subreddit"
                if not match_result.topic_type:
                    match_result.topic_type = "VIBE_BUSINESS"
            elif self.is_search_source(raw.source):
                match_result.matched_category = "direct_search"
                match_result.reasoning = "Auto-included: direct keyword search result"
                if not match_result.topic_type:
                    match_result.topic_type = "VIBE_BUSINESS"
            else:
                match_result.matched_category = "competitor_intelligence"
                match_result.reasoning = "Auto-included: competitor blog for reference"

        # Calculate scores
        scores = self.scorer.calculate_total_score(
            relevance_score=match_result.relevance_score,
            source=raw.source,
            engagement=raw.engagement,
            comments=raw.comments,
            published_at=raw.published_at,
        )

        # Skip low-scoring topics (except bypass sources - always include)
        if scores["total_score"] < self.min_score and not bypass_filter:
            return None

        # Create filtered topic
        topic = FilteredTopic(
            topic_text=raw.topic_text,
            source=raw.source,
            source_url=raw.source_url,
            source_id=raw.source_id,
            engagement=raw.engagement,
            comments=raw.comments,
            relevance_score=scores["relevance_score"],
            trend_score=scores["trend_score"],
            freshness_score=scores["freshness_score"],
            total_score=scores["total_score"],
            matched_category=match_result.matched_category,
            matched_keywords=match_result.matched_keywords,
            topic_type=match_result.topic_type,
            llm_reasoning=match_result.reasoning,
            published_at=raw.published_at,
            collected_at=datetime.now(timezone.utc),
        )

        return topic

    async def run_collection(self, sources: Optional[list[str]] = None) -> dict:
        """Run full collection pipeline."""
        start = datetime.now(timezone.utc)

        # Collect raw topics
        raw_topics = await self.collect_all(sources)

        # Pre-fetch existing source_ids (single query instead of N queries)
        existing_ids = {
            t.source_id
            for t in FilteredTopic.query.with_entities(FilteredTopic.source_id).all()
        }

        # Process and save
        collected = len(raw_topics)
        matched = 0
        saved = 0

        for raw in raw_topics:
            # Skip if already processed in this batch
            if raw.source_id in existing_ids:
                continue

            topic = self.process_topic(raw, existing_ids)
            if topic is None:
                continue

            matched += 1

            try:
                db.session.add(topic)
                db.session.commit()
                existing_ids.add(raw.source_id)  # Track for batch dedup
                saved += 1
            except Exception:
                db.session.rollback()

        # Duplicates = topics that were already in DB before this run
        duplicates = sum(1 for raw in raw_topics if raw.source_id in existing_ids) - saved
        duration = (datetime.now(timezone.utc) - start).total_seconds()

        return {
            "status": "completed",
            "collected": collected,
            "matched": matched,
            "saved": saved,
            "duplicates_skipped": max(0, duplicates),
            "duration_seconds": round(duration, 1),
        }

    async def run_search_collection(self, queries: Optional[list[str]] = None) -> dict:
        """Run search-based collection (bypasses relevance filtering).

        Args:
            queries: List of search queries. If None, uses default SEARCH_QUERIES from Reddit crawler.
        """
        from app.core.crawlers.reddit import RedditCrawler

        start = datetime.now(timezone.utc)
        crawler = RedditCrawler()

        # Use provided queries or default
        search_queries = queries or crawler.SEARCH_QUERIES

        # Collect search results
        raw_topics = []
        for query in search_queries:
            results = await crawler.search(query, limit=50)
            raw_topics.extend(results)
            print(f"Reddit search '{query}': {len(results)} results")

        # Pre-fetch existing source_ids
        existing_ids = {
            t.source_id
            for t in FilteredTopic.query.with_entities(FilteredTopic.source_id).all()
        }

        # Process and save (search sources bypass filtering)
        collected = len(raw_topics)
        matched = 0
        saved = 0

        for raw in raw_topics:
            if raw.source_id in existing_ids:
                continue

            topic = self.process_topic(raw, existing_ids)
            if topic is None:
                continue

            matched += 1

            try:
                db.session.add(topic)
                db.session.commit()
                existing_ids.add(raw.source_id)
                saved += 1
            except Exception:
                db.session.rollback()

        duplicates = sum(1 for raw in raw_topics if raw.source_id in existing_ids) - saved
        duration = (datetime.now(timezone.utc) - start).total_seconds()

        return {
            "status": "completed",
            "search_queries": search_queries,
            "collected": collected,
            "matched": matched,
            "saved": saved,
            "duplicates_skipped": max(0, duplicates),
            "duration_seconds": round(duration, 1),
        }
