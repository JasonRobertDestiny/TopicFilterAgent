"""Generated article model - simplified V1."""

from datetime import datetime, timezone

from app.extensions import db


class GeneratedArticle(db.Model):
    """LLM 生成的 X/Twitter 文章 - 简化版"""
    __tablename__ = 'generated_articles'

    id = db.Column(db.Integer, primary_key=True)
    topic_id = db.Column(
        db.Integer,
        db.ForeignKey('filtered_topics.id', ondelete='CASCADE'),
        nullable=False,
        index=True
    )
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    # Relationship
    topic = db.relationship('FilteredTopic', backref='articles')

    @property
    def char_count(self) -> int:
        """Calculate character count on demand."""
        return len(self.content) if self.content else 0

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            'id': self.id,
            'topic_id': self.topic_id,
            'topic_text': self.topic.topic_text if self.topic else None,
            'source_url': self.topic.source_url if self.topic else None,
            'content': self.content,
            'char_count': self.char_count,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
