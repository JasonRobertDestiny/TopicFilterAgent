"""Topics API endpoints."""

import asyncio
from datetime import datetime, timedelta, timezone
from flask import Blueprint, request, jsonify

from app.extensions import db
from app.models.topic import FilteredTopic
from app.models.article import GeneratedArticle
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


@topics_bp.route('/topic-agent/search-collect', methods=['POST'])
def trigger_search_collection():
    """Trigger search-based topic collection (bypasses relevance filtering).

    Request body:
        queries: Optional list of search queries. If not provided, uses default SEARCH_QUERIES.

    Example:
        POST /api/topic-agent/search-collect
        {"queries": ["vibe business", "solopreneur ai", "indie hacker"]}
    """
    data = request.get_json() or {}
    queries = data.get('queries')

    collector = TopicCollector()

    # Run async search collection
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        result = loop.run_until_complete(collector.run_search_collection(queries))
    finally:
        loop.close()

    return success_response(result)


@topics_bp.route('/topic-agent/export', methods=['GET'])
def export_topics():
    """Export topics with filters.

    Query params:
        status: Filter by status (default: approved)
        type: Filter by topic_type (e.g., VIBE_BUSINESS, VIBE_CODING)
        limit: Max topics to export (default: 100)
        format: Export format - json, csv, markdown, excel (default: json)
        include_suggestions: Include AI suggestions (default: true)
        days: Filter by collection date (optional)
    """
    status = request.args.get('status', 'approved')
    topic_type = request.args.get('type')
    limit = request.args.get('limit', 100, type=int)
    days = request.args.get('days', type=int)
    export_format = request.args.get('format', 'json')
    include_suggestions = request.args.get('include_suggestions', 'true').lower() == 'true'

    # Build query
    query = FilteredTopic.query

    if status:
        query = query.filter(FilteredTopic.status == status)

    if topic_type:
        query = query.filter(FilteredTopic.topic_type == topic_type)

    if days:
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        query = query.filter(FilteredTopic.collected_at >= cutoff)

    query = query.order_by(FilteredTopic.total_score.desc())
    topics = query.limit(limit).all()

    # Markdown export
    if export_format == 'markdown':
        return _export_markdown(topics, topic_type, include_suggestions)

    # Excel export
    if export_format == 'excel':
        return _export_excel(topics, topic_type, include_suggestions)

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
        filename = f'topics_{topic_type or "all"}_{datetime.now().strftime("%Y%m%d")}.csv'
        return Response(
            output.getvalue(),
            mimetype='text/csv',
            headers={'Content-Disposition': f'attachment; filename={filename}'}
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


def _export_markdown(topics, topic_type, include_suggestions):
    """Export topics as Markdown document."""
    from flask import Response

    lines = []
    type_label = topic_type or "All Topics"
    lines.append(f"# {type_label} Export")
    lines.append(f"\n> Exported: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append(f"> Total: {len(topics)} topics\n")

    # Summary table
    lines.append("## Summary\n")
    lines.append("| Metric | Value |")
    lines.append("|--------|-------|")
    lines.append(f"| Total Topics | {len(topics)} |")

    # Source breakdown
    sources = {}
    for t in topics:
        src = t.source.split(':')[0] if ':' in t.source else t.source
        sources[src] = sources.get(src, 0) + 1
    for src, count in sorted(sources.items(), key=lambda x: -x[1]):
        lines.append(f"| {src} | {count} |")

    lines.append("\n---\n")

    # Topic details
    lines.append("## Topics\n")

    for i, t in enumerate(topics, 1):
        lines.append(f"### {i}. {t.topic_text[:100]}{'...' if len(t.topic_text) > 100 else ''}\n")
        lines.append(f"- **Source**: [{t.source}]({t.source_url})")
        lines.append(f"- **Score**: {round(t.total_score or 0, 1)} | **Engagement**: {t.engagement or 0}")
        lines.append(f"- **Type**: {t.topic_type or 'N/A'}")

        if t.matched_keywords:
            kws = t.matched_keywords if isinstance(t.matched_keywords, list) else []
            lines.append(f"- **Keywords**: {', '.join(kws[:8])}")

        if include_suggestions and t.suggested_title:
            lines.append(f"\n**AI Suggestions:**")
            lines.append(f"- Title: {t.suggested_title}")
            if t.suggested_keywords:
                lines.append(f"- Keywords: {', '.join(t.suggested_keywords[:5])}")
            if t.suggested_angle:
                lines.append(f"- Angle: {t.suggested_angle[:200]}")

        lines.append("\n---\n")

    content = '\n'.join(lines)
    filename = f'topics_{topic_type or "all"}_{datetime.now().strftime("%Y%m%d")}.md'

    return Response(
        content,
        mimetype='text/markdown; charset=utf-8',
        headers={'Content-Disposition': f'attachment; filename={filename}'}
    )


def _export_excel(topics, topic_type, include_suggestions):
    """Export topics as Excel file."""
    from flask import Response
    import io

    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment
    except ImportError:
        return error_response("openpyxl not installed. Run: pip install openpyxl", "MISSING_DEPENDENCY", 500)

    wb = Workbook()
    ws = wb.active
    ws.title = "Topics"

    # Header styling
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")

    # Headers
    headers = ['ID', 'Topic', 'Source', 'URL', 'Score', 'Engagement', 'Type', 'Keywords', 'Status', 'Collected']
    if include_suggestions:
        headers.extend(['Suggested Title', 'Suggested Keywords', 'Suggested Angle'])

    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal='center')

    # Data rows
    for row, t in enumerate(topics, 2):
        ws.cell(row=row, column=1, value=t.id)
        ws.cell(row=row, column=2, value=t.topic_text)
        ws.cell(row=row, column=3, value=t.source)
        ws.cell(row=row, column=4, value=t.source_url)
        ws.cell(row=row, column=5, value=round(t.total_score or 0, 1))
        ws.cell(row=row, column=6, value=t.engagement or 0)
        ws.cell(row=row, column=7, value=t.topic_type or '')

        kws = t.matched_keywords if isinstance(t.matched_keywords, list) else []
        ws.cell(row=row, column=8, value=', '.join(kws[:8]))

        ws.cell(row=row, column=9, value=t.status)
        ws.cell(row=row, column=10, value=t.collected_at.strftime('%Y-%m-%d %H:%M') if t.collected_at else '')

        if include_suggestions:
            ws.cell(row=row, column=11, value=t.suggested_title or '')
            suggested_kws = t.suggested_keywords if isinstance(t.suggested_keywords, list) else []
            ws.cell(row=row, column=12, value=', '.join(suggested_kws))
            ws.cell(row=row, column=13, value=t.suggested_angle or '')

    # Column widths
    ws.column_dimensions['A'].width = 6
    ws.column_dimensions['B'].width = 60
    ws.column_dimensions['C'].width = 15
    ws.column_dimensions['D'].width = 40
    ws.column_dimensions['E'].width = 8
    ws.column_dimensions['F'].width = 12
    ws.column_dimensions['G'].width = 18
    ws.column_dimensions['H'].width = 30
    ws.column_dimensions['I'].width = 10
    ws.column_dimensions['J'].width = 16
    if include_suggestions:
        ws.column_dimensions['K'].width = 50
        ws.column_dimensions['L'].width = 30
        ws.column_dimensions['M'].width = 60

    # Save to buffer
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    filename = f'topics_{topic_type or "all"}_{datetime.now().strftime("%Y%m%d")}.xlsx'

    return Response(
        output.getvalue(),
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        headers={'Content-Disposition': f'attachment; filename={filename}'}
    )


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


# ============== Suggestion Endpoints ==============

@topics_bp.route('/topic-agent/topics/<int:topic_id>/suggest', methods=['POST'])
def generate_topic_suggestion(topic_id):
    """Generate AI suggestions for a single topic."""
    from app.core.suggester import generate_topic_suggestions

    topic = FilteredTopic.query.get_or_404(topic_id)

    # Check if suggestions already exist
    if topic.suggested_title:
        return success_response({
            "topic_id": topic_id,
            "status": "already_exists",
            "suggestions": {
                "title": topic.suggested_title,
                "keywords": topic.suggested_keywords,
                "angle": topic.suggested_angle,
            }
        })

    # Generate suggestions
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        success = loop.run_until_complete(generate_topic_suggestions(topic))
    finally:
        loop.close()

    if not success:
        return error_response("Failed to generate suggestions", "LLM_ERROR", 500)

    db.session.commit()

    return success_response({
        "topic_id": topic_id,
        "status": "generated",
        "suggestions": {
            "title": topic.suggested_title,
            "keywords": topic.suggested_keywords,
            "angle": topic.suggested_angle,
        }
    })


@topics_bp.route('/topic-agent/topics/batch-suggest', methods=['POST'])
def batch_generate_suggestions():
    """Generate suggestions for multiple topics."""
    from app.core.suggester import generate_topic_suggestions

    data = request.get_json() or {}
    limit = data.get('limit', 10)
    status_filter = data.get('status', 'approved')
    force = data.get('force', False)

    # Query topics without suggestions (or all if force=True)
    query = FilteredTopic.query.filter_by(status=status_filter)
    if not force:
        query = query.filter(FilteredTopic.suggested_title.is_(None))
    query = query.order_by(FilteredTopic.total_score.desc())
    topics = query.limit(limit).all()

    if not topics:
        return success_response({
            "processed": 0,
            "successful": 0,
            "failed": 0,
            "message": "No topics to process"
        })

    # Process topics
    successful = 0
    failed = 0

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        for topic in topics:
            success = loop.run_until_complete(generate_topic_suggestions(topic))
            if success:
                successful += 1
            else:
                failed += 1
    finally:
        loop.close()

    db.session.commit()

    return success_response({
        "processed": len(topics),
        "successful": successful,
        "failed": failed,
    })


# ============== Scheduler Endpoints ==============

@topics_bp.route('/topic-agent/scheduler/status', methods=['GET'])
def scheduler_status():
    """Get scheduler status."""
    from app.core.scheduler import get_scheduler_state
    return success_response(get_scheduler_state())


@topics_bp.route('/topic-agent/scheduler/pause', methods=['POST'])
def scheduler_pause():
    """Pause the scheduler."""
    from app.core.scheduler import pause_scheduler

    if pause_scheduler():
        return success_response({"status": "paused"})
    return error_response("Scheduler not running", "SCHEDULER_NOT_RUNNING")


@topics_bp.route('/topic-agent/scheduler/resume', methods=['POST'])
def scheduler_resume():
    """Resume the scheduler."""
    from app.core.scheduler import resume_scheduler

    if resume_scheduler():
        return success_response({"status": "resumed"})
    return error_response("Scheduler not initialized", "SCHEDULER_NOT_INITIALIZED")


@topics_bp.route('/topic-agent/scheduler/trigger', methods=['POST'])
def scheduler_trigger():
    """Manually trigger a collection."""
    from app.core.scheduler import trigger_collection_now

    try:
        result = trigger_collection_now()
        return success_response({
            "status": "triggered",
            "result": result,
        })
    except Exception as e:
        return error_response(str(e), "COLLECTION_ERROR", 500)


# ============== Topic Clustering Endpoints ==============

@topics_bp.route('/topic-agent/cluster', methods=['POST'])
def cluster_topics():
    """Cluster sources into abstract topics using LLM.

    Request body:
        days: int - Look back N days (default 7)
        min_score: float - Minimum score threshold (default 50)
        min_engagement: int - Minimum engagement threshold for hot topics (default 0)
        type: str - Filter by topic type (e.g., VIBE_BUSINESS)
        source: str - Filter by source (e.g., reddit, hn, blog)
        limit: int - Maximum sources to consider (default 100)
        exclude_keywords: list[str] - Keywords to exclude (e.g., ["metagpt", "MetaGPT"])
        sort_by: str - Sort by "score" or "engagement" (default score)
        format: str - Output format: json, markdown, or csv (default json)

    Returns:
        List of clustered topics with aggregated sources (CSV includes DR prompts)
    """
    from app.core.clusterer import TopicClusterer
    from flask import Response

    data = request.get_json() or {}
    days = data.get('days', 7)
    min_score = data.get('min_score', 50.0)
    min_engagement = data.get('min_engagement', 0)
    topic_type = data.get('type')
    source = data.get('source')
    limit = data.get('limit', 100)
    exclude_keywords = data.get('exclude_keywords')
    sort_by = data.get('sort_by', 'score')
    output_format = data.get('format', 'json')
    max_topics = data.get('max_topics', 7)  # Number of topic clusters to generate

    clusterer = TopicClusterer(max_topics=max_topics)

    # Run clustering
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        topics = loop.run_until_complete(clusterer.cluster(
            days=days,
            min_score=min_score,
            min_engagement=min_engagement,
            topic_type=topic_type,
            source=source,
            limit=limit,
            exclude_keywords=exclude_keywords,
            sort_by=sort_by,
        ))
    except Exception as e:
        return error_response(str(e), "CLUSTER_ERROR", 500)
    finally:
        loop.close()

    if not topics:
        return success_response({
            "topics": [],
            "message": "No topics to cluster or insufficient data"
        })

    # Format output
    if output_format == 'markdown':
        content = clusterer.export_markdown(topics)
        filename = f'clustered_topics_{datetime.now().strftime("%Y%m%d_%H%M")}.md'
        return Response(
            content,
            mimetype='text/markdown; charset=utf-8',
            headers={'Content-Disposition': f'attachment; filename={filename}'}
        )

    if output_format == 'csv':
        content = clusterer.export_csv(topics)
        filename = f'clustered_topics_dr_{datetime.now().strftime("%Y%m%d_%H%M")}.csv'
        return Response(
            content,
            mimetype='text/csv; charset=utf-8',
            headers={'Content-Disposition': f'attachment; filename={filename}'}
        )

    return success_response({
        "topic_count": len(topics),
        "topics": clusterer.export_json(topics),
    })


# ============== Article Writer Endpoints ==============

@topics_bp.route('/topic-agent/articles', methods=['POST'])
def create_article():
    """Generate article for a topic.

    Request body:
        topic_id: int - Required, the topic to write about

    Returns:
        Generated article with content and metadata
    """
    import logging
    from app.core.article_writer import generate_article_sync

    logger = logging.getLogger(__name__)
    data = request.get_json() or {}
    topic_id = data.get('topic_id')

    if not topic_id:
        return error_response('topic_id is required')

    topic = db.session.get(FilteredTopic, topic_id)
    if not topic:
        return error_response('Topic not found', status=404)

    try:
        content = generate_article_sync(
            topic_text=topic.topic_text,
            source_url=topic.source_url or '',
            engagement=topic.engagement or 0
        )

        article = GeneratedArticle(
            topic_id=topic_id,
            content=content
        )
        db.session.add(article)
        db.session.commit()

        return success_response(article.to_dict())

    except ValueError as e:
        logger.warning("Article generation config error: %s", e)
        return error_response(str(e), status=400)
    except Exception as e:
        logger.exception("Article generation failed for topic_id=%s", topic_id)
        return error_response("Article generation failed, please retry later", status=500)


@topics_bp.route('/topic-agent/articles/<int:article_id>', methods=['GET'])
def get_article(article_id):
    """Get article by ID."""
    article = db.session.get(GeneratedArticle, article_id)
    if not article:
        return error_response('Article not found', status=404)

    return success_response(article.to_dict())


@topics_bp.route('/topic-agent/articles/<int:article_id>/feedbacks', methods=['POST'])
def iterate_article(article_id):
    """Iterate on article based on feedback.

    Request body:
        feedback: str - Required, modification instructions

    Returns:
        Updated article content
    """
    import logging
    from app.core.article_writer import iterate_article_sync

    logger = logging.getLogger(__name__)
    data = request.get_json() or {}
    feedback = data.get('feedback', '').strip()

    if not feedback:
        return error_response('feedback is required')

    article = db.session.get(GeneratedArticle, article_id)
    if not article:
        return error_response('Article not found', status=404)

    try:
        new_content = iterate_article_sync(
            previous_content=article.content,
            feedback=feedback
        )

        article.content = new_content
        db.session.commit()

        return success_response(article.to_dict())

    except ValueError as e:
        logger.warning("Article iteration config error: %s", e)
        return error_response(str(e), status=400)
    except Exception as e:
        logger.exception("Article iteration failed for article_id=%s", article_id)
        return error_response("Article iteration failed, please retry later", status=500)
