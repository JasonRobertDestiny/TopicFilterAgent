"""Topics API endpoints."""

import asyncio
from datetime import datetime, timedelta, timezone
from flask import Blueprint, request, jsonify

from app.extensions import db
from app.models.topic import FilteredTopic
from app.core.collector import TopicCollector

topics_bp = Blueprint('topics', __name__)


def success_response(data):
    """Return success response."""
    return jsonify({"success": True, "data": data})


def error_response(message, code="ERROR", status=400):
    """Return error response."""
    return jsonify({"success": False, "error": {"code": code, "message": message}}), status


@topics_bp.route('/topic-agent/topics', methods=['GET'])
def list_topics():
    """List topics with filters."""
    # Parse query parameters
    status = request.args.get('status')
    source = request.args.get('source')
    topic_type = request.args.get('type')
    min_score = request.args.get('min_score', type=float)
    days = request.args.get('days', 7, type=int)
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    search = request.args.get('search', '')
    sort_by = request.args.get('sort_by', 'score')

    # Build query
    query = FilteredTopic.query

    if status:
        query = query.filter(FilteredTopic.status == status)

    if source:
        # Support prefix matching for blog sources (blog:openai, blog:replit, etc.)
        if source == 'blog':
            query = query.filter(FilteredTopic.source.like('blog:%'))
        else:
            query = query.filter(FilteredTopic.source == source)

    if topic_type:
        query = query.filter(FilteredTopic.topic_type == topic_type)

    if min_score is not None:
        query = query.filter(FilteredTopic.total_score >= min_score)

    if days:
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        query = query.filter(FilteredTopic.collected_at >= cutoff)

    if search:
        query = query.filter(FilteredTopic.topic_text.ilike(f'%{search}%'))

    # Apply sort order
    if sort_by == 'created_at':
        query = query.order_by(FilteredTopic.collected_at.desc())
    elif sort_by == 'engagement':
        query = query.order_by(FilteredTopic.engagement.desc())
    else:  # default: score
        query = query.order_by(FilteredTopic.total_score.desc())

    # Paginate
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    # Get counts by status
    pending_count = FilteredTopic.query.filter_by(status='pending').count()
    approved_count = FilteredTopic.query.filter_by(status='approved').count()
    rejected_count = FilteredTopic.query.filter_by(status='rejected').count()

    return success_response({
        "topics": [t.to_dict() for t in pagination.items],
        "pagination": {
            "page": page,
            "per_page": per_page,
            "total": pagination.total,
            "pages": pagination.pages,
        },
        "summary": {
            "pending": pending_count,
            "approved": approved_count,
            "rejected": rejected_count,
        }
    })


@topics_bp.route('/topic-agent/topics/<int:topic_id>', methods=['GET'])
def get_topic(topic_id):
    """Get topic detail."""
    topic = FilteredTopic.query.get_or_404(topic_id)
    return success_response(topic.to_dict())


@topics_bp.route('/topic-agent/topics/review', methods=['POST'])
def review_topics():
    """Batch approve/reject topics."""
    data = request.get_json()

    if not data:
        return error_response("Request body required")

    topic_ids = data.get('topic_ids', [])
    action = data.get('action')
    reviewer = data.get('reviewer', 'anonymous')
    rejection_reason = data.get('rejection_reason')

    if not topic_ids:
        return error_response("topic_ids required")

    if action not in ('approve', 'reject'):
        return error_response("action must be 'approve' or 'reject'")

    new_status = 'approved' if action == 'approve' else 'rejected'
    updated = []

    for tid in topic_ids:
        topic = FilteredTopic.query.get(tid)
        if topic:
            topic.status = new_status
            topic.reviewed_by = reviewer
            topic.reviewed_at = datetime.now(timezone.utc)
            if rejection_reason and action == 'reject':
                topic.rejection_reason = rejection_reason
            updated.append({"id": tid, "status": new_status})

    db.session.commit()

    return success_response({
        "updated": len(updated),
        "topics": updated,
    })


@topics_bp.route('/topic-agent/collect', methods=['POST'])
def trigger_collection():
    """Trigger topic collection."""
    data = request.get_json() or {}
    sources = data.get('sources')

    collector = TopicCollector()

    # Run async collection
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        result = loop.run_until_complete(collector.run_collection(sources))
    finally:
        loop.close()

    return success_response(result)


@topics_bp.route('/topic-agent/export', methods=['GET'])
def export_topics():
    """Export approved topics for DR Agent."""
    status = request.args.get('status', 'approved')
    limit = request.args.get('limit', 100, type=int)
    export_format = request.args.get('format', 'json')
    include_suggestions = request.args.get('include_suggestions', 'true').lower() == 'true'

    query = FilteredTopic.query.filter_by(status=status)
    query = query.order_by(FilteredTopic.total_score.desc())
    topics = query.limit(limit).all()

    # CSV export
    if export_format == 'csv':
        import csv
        import io
        from flask import Response

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['ID', 'Topic', 'Source', 'URL', 'Score', 'Engagement', 'Type', 'Status'])

        for t in topics:
            writer.writerow([
                t.id,
                t.topic_text,
                t.source,
                t.source_url,
                round(t.total_score or 0, 1),
                t.engagement or 0,
                t.topic_type or '',
                t.status
            ])

        output.seek(0)
        return Response(
            output.getvalue(),
            mimetype='text/csv',
            headers={'Content-Disposition': f'attachment; filename=topics_{status}_{datetime.now().strftime("%Y%m%d")}.csv'}
        )

    # JSON export (default)
    if include_suggestions:
        export_data = [t.to_export_dict() for t in topics]
    else:
        export_data = [{
            "id": t.id,
            "topic_text": t.topic_text,
            "source": t.source,
            "source_url": t.source_url,
            "topic_type": t.topic_type,
            "matched_keywords": t.matched_keywords,
        } for t in topics]

    return success_response({
        "topics": export_data,
        "count": len(topics),
        "exported_at": datetime.now(timezone.utc).isoformat(),
    })


@topics_bp.route('/topic-agent/stats', methods=['GET'])
def get_stats():
    """Get dashboard statistics."""
    days = request.args.get('days', 7, type=int)
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    # Status counts
    pending = FilteredTopic.query.filter_by(status='pending').count()
    approved = FilteredTopic.query.filter_by(status='approved').count()
    rejected = FilteredTopic.query.filter_by(status='rejected').count()

    # Period stats
    period_topics = FilteredTopic.query.filter(FilteredTopic.collected_at >= cutoff)
    total_collected = period_topics.count()

    # By source
    from sqlalchemy import func
    source_stats = db.session.query(
        FilteredTopic.source,
        func.count(FilteredTopic.id).label('count')
    ).filter(
        FilteredTopic.collected_at >= cutoff
    ).group_by(FilteredTopic.source).all()

    # By topic type
    type_stats = db.session.query(
        FilteredTopic.topic_type,
        func.count(FilteredTopic.id).label('count'),
        func.avg(FilteredTopic.total_score).label('avg_score')
    ).filter(
        FilteredTopic.collected_at >= cutoff,
        FilteredTopic.topic_type.isnot(None)
    ).group_by(FilteredTopic.topic_type).all()

    # Today's count
    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    today_count = FilteredTopic.query.filter(FilteredTopic.collected_at >= today_start).count()

    return success_response({
        "overview": {
            "total_collected": total_collected,
            "today_new": today_count,
        },
        "by_status": {
            "pending": pending,
            "approved": approved,
            "rejected": rejected,
        },
        "by_source": [
            {"source": s, "count": c} for s, c in source_stats
        ],
        "by_topic_type": [
            {"type": t, "count": c, "avg_score": round(a, 1) if a else 0}
            for t, c, a in type_stats
        ],
    })
