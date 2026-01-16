"""Topic scoring algorithm."""

from datetime import datetime, timezone
from typing import Optional

from app.core.keywords import ENGAGEMENT_BENCHMARKS


class TopicScorer:
    """Calculate topic scores based on relevance, trend, and freshness."""

    # Weights for final score
    WEIGHTS = {
        "relevance": 0.40,
        "trend": 0.20,      # Engagement has some value
        "freshness": 0.40,  # Recency is prioritized
    }

    def __init__(self, freshness_hours: int = 72):
        self.freshness_hours = freshness_hours

    def calculate_trend_score(self, source: str, engagement: int, comments: int = 0) -> float:
        """Calculate trend score based on engagement normalized by source."""
        benchmarks = ENGAGEMENT_BENCHMARKS.get(source, ENGAGEMENT_BENCHMARKS["blog"])

        # Use p90 as the reference point for 1.0 score
        p90 = benchmarks["p90"]

        # Combine engagement and comments (comments weighted at 0.3)
        combined = engagement + comments * 0.3

        # Normalize to 0-1 range
        score = min(combined / p90, 1.0)

        return round(score, 3)

    def calculate_freshness_score(self, published_at: Optional[datetime]) -> float:
        """Calculate freshness score with time decay."""
        if not published_at:
            return 0.5  # Default for unknown publish time

        now = datetime.now(timezone.utc)

        # Make published_at timezone-aware if it isn't
        if published_at.tzinfo is None:
            published_at = published_at.replace(tzinfo=timezone.utc)

        age_hours = (now - published_at).total_seconds() / 3600

        if age_hours <= 0:
            return 1.0
        elif age_hours >= self.freshness_hours:
            return 0.0
        else:
            # Linear decay
            return round(1.0 - (age_hours / self.freshness_hours), 3)

    def calculate_total_score(
        self,
        relevance_score: float,
        source: str,
        engagement: int,
        comments: int = 0,
        published_at: Optional[datetime] = None,
    ) -> dict:
        """Calculate all scores and return as dictionary."""
        trend_score = self.calculate_trend_score(source, engagement, comments)
        freshness_score = self.calculate_freshness_score(published_at)

        # Weighted sum, scaled to 0-100
        total = (
            relevance_score * self.WEIGHTS["relevance"] +
            trend_score * self.WEIGHTS["trend"] +
            freshness_score * self.WEIGHTS["freshness"]
        ) * 100

        return {
            "relevance_score": round(relevance_score, 3),
            "trend_score": trend_score,
            "freshness_score": freshness_score,
            "total_score": round(total, 1),
        }
