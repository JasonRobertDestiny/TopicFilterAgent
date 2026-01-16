"""FilteredTopic model for storing collected and filtered topics."""

from datetime import datetime
from enum import Enum

from app.extensions import db


class TopicType(str, Enum):
    """Topic type classification."""

    AI_MODEL_RELEASE = "AI_MODEL_RELEASE"
    PRODUCT_LAUNCH = "PRODUCT_LAUNCH"
    SERVICE_OUTAGE = "SERVICE_OUTAGE"
    TECH_BENCHMARK = "TECH_BENCHMARK"
    HOW_TO = "HOW_TO"
    COMPARISON = "COMPARISON"
    OPEN_SOURCE = "OPEN_SOURCE"
    MULTI_AGENT = "MULTI_AGENT"
    INDUSTRY_NEWS = "INDUSTRY_NEWS"
    OTHER = "OTHER"


class TopicStatus(str, Enum):
    """Topic review status."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class FilteredTopic(db.Model):
    """Model for filtered topics from external sources."""

    __tablename__ = 'filtered_topics'

    id = db.Column(db.Integer, primary_key=True)

    # Core fields
    topic_text = db.Column(db.String(500), nullable=False, index=True)
    source = db.Column(db.String(50), nullable=False)
    source_url = db.Column(db.String(500))
    source_id = db.Column(db.String(100), unique=True)

    # Engagement metrics
    engagement = db.Column(db.Integer, default=0)
    comments = db.Column(db.Integer, default=0)

    # Scoring (0.0-1.0 for components, 0-100 for total)
    relevance_score = db.Column(db.Float)
    trend_score = db.Column(db.Float)
    freshness_score = db.Column(db.Float)
    total_score = db.Column(db.Float, index=True)

    # Matching results
    matched_category = db.Column(db.String(50))
    matched_keywords = db.Column(db.JSON)
    topic_type = db.Column(db.String(50))
    llm_reasoning = db.Column(db.Text)

    # Status workflow
    status = db.Column(db.String(20), default='pending', index=True)
    reviewed_by = db.Column(db.String(100))
    reviewed_at = db.Column(db.DateTime)
    rejection_reason = db.Column(db.String(255))

    # Timestamps
    published_at = db.Column(db.DateTime)
    collected_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # AI suggestions for DR Agent
    suggested_title = db.Column(db.String(255))
    suggested_keywords = db.Column(db.JSON)
    suggested_angle = db.Column(db.Text)

    def to_dict(self):
        """Serialize to dictionary."""
        return {
            "id": self.id,
            "topic_text": self.topic_text,
            "source": self.source,
            "source_url": self.source_url,
            "engagement": self.engagement,
            "comments": self.comments,
            "total_score": self.total_score,
            "relevance_score": self.relevance_score,
            "trend_score": self.trend_score,
            "freshness_score": self.freshness_score,
            "matched_category": self.matched_category,
            "matched_keywords": self.matched_keywords,
            "topic_type": self.topic_type,
            "llm_reasoning": self.llm_reasoning,
            "status": self.status,
            "reviewed_by": self.reviewed_by,
            "reviewed_at": self.reviewed_at.isoformat() if self.reviewed_at else None,
            "published_at": self.published_at.isoformat() if self.published_at else None,
            "collected_at": self.collected_at.isoformat() if self.collected_at else None,
            "suggested_title": self.suggested_title,
            "suggested_keywords": self.suggested_keywords,
            "suggested_angle": self.suggested_angle,
        }

    def to_export_dict(self):
        """Serialize for DR Agent export."""
        return {
            "id": self.id,
            "topic_text": self.topic_text,
            "source": self.source,
            "source_url": self.source_url,
            "topic_type": self.topic_type,
            "matched_keywords": self.matched_keywords,
            "suggestions": {
                "title": self.suggested_title,
                "keywords": self.suggested_keywords,
                "angle": self.suggested_angle,
            } if self.suggested_title else None,
        }

    def __repr__(self):
        return f'<FilteredTopic {self.id}: {self.topic_text[:50]}...>'
