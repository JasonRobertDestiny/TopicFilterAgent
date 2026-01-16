"""Core module package."""

from app.core.keywords import MGX_KEYWORDS, ALL_KEYWORDS, ENGAGEMENT_BENCHMARKS
from app.core.matcher import TopicMatcher, MatchResult
from app.core.scorer import TopicScorer
from app.core.collector import TopicCollector

__all__ = [
    'MGX_KEYWORDS',
    'ALL_KEYWORDS',
    'ENGAGEMENT_BENCHMARKS',
    'TopicMatcher',
    'MatchResult',
    'TopicScorer',
    'TopicCollector',
]
