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

    def __init__(self, min_score: int = 50, freshness_hours: int = 72):
        self.matcher = TopicMatcher()
        self.scorer = TopicScorer(freshness_hours=freshness_hours)
        self.min_score = min_score

    def is_competitor_source(self, source: str) -> bool:
        """Check if source is a competitor we track for intelligence."""
        return source in self.COMPETITOR_BLOGS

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

    def process_topic(self, raw: RawTopic) -> Optional[FilteredTopic]:
        """Process a raw topic through matching and scoring."""
        # Check for duplicate
        existing = FilteredTopic.query.filter_by(source_id=raw.source_id).first()
        if existing:
            return None

        # Competitor sources auto-included for competitive intelligence
        is_competitor = self.is_competitor_source(raw.source)

        # Match against keywords
        match_result = self.matcher.quick_match(raw.topic_text)

        # Skip non-relevant unless it's a competitor source
        if not match_result.is_relevant and not is_competitor:
            return None

        # Override relevance for competitor sources
        if is_competitor and not match_result.is_relevant:
            match_result.is_relevant = True
            match_result.relevance_score = 0.7  # Base relevance for competitors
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

        # Skip low-scoring topics (except competitors - always include for reference)
        if scores["total_score"] < self.min_score and not is_competitor:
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

        # Process and save
        collected = len(raw_topics)
        matched = 0
        saved = 0
        duplicates = 0

        for raw in raw_topics:
            topic = self.process_topic(raw)

            if topic is None:
                if FilteredTopic.query.filter_by(source_id=raw.source_id).first():
                    duplicates += 1
                continue

            matched += 1

            try:
                db.session.add(topic)
                db.session.commit()
                saved += 1
            except Exception:
                db.session.rollback()

        duration = (datetime.now(timezone.utc) - start).total_seconds()

        return {
            "status": "completed",
            "collected": collected,
            "matched": matched,
            "saved": saved,
            "duplicates_skipped": duplicates,
            "duration_seconds": round(duration, 1),
        }
