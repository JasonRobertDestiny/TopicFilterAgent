"""Topic clustering using LLM to aggregate sources into abstract topics."""

import asyncio
from dataclasses import dataclass, field
from typing import Optional

from app.core.llm import get_llm_client
from app.models.topic import FilteredTopic


@dataclass
class ClusteredTopic:
    """A clustered topic with related sources and insights."""
    name: str
    description: str
    writing_angle: str
    sources: list[dict]  # [{title, url, score, source, engagement}]
    # Enhanced fields
    content_value: str = ""  # HIGH/MEDIUM/LOW
    target_audience: str = ""
    key_questions: list[str] = field(default_factory=list)
    trend_signal: str = ""  # What trend does this represent


# Enhanced system prompt for better insights
CLUSTER_SYSTEM_PROMPT = """You are a senior content strategist specializing in tech/startup content for SEO and thought leadership.

Your task: Analyze trending discussions and create ACTIONABLE topic clusters for long-form content (2000+ words).

## Analysis Framework

For each cluster, think through:
1. **Signal vs Noise**: Is this a real trend or just random chatter?
2. **Content Gap**: What questions are people asking but not getting good answers?
3. **Unique Angle**: What perspective hasn't been covered yet?
4. **Business Value**: Would this content attract potential customers/readers?

## Quality Criteria

GOOD topics have:
- Clear pain point or curiosity being addressed
- Multiple sources discussing different facets
- Potential for original research or case studies
- SEO potential (people would search for this)

BAD topics (avoid):
- Too broad ("AI tools") - be specific
- Too narrow (single product feature)
- Pure news without insight potential
- Already saturated content areas

## Output Format

Return JSON:
{{
  "topics": [
    {{
      "name": "Topic name (specific, SEO-valuable)",
      "description": "2-3 sentences describing the core content and why it matters now",
      "writing_angle": "Specific writing approach: 1) unique perspective 2) core questions to answer 3) suggested content structure",
      "content_value": "HIGH/MEDIUM/LOW - based on SEO potential and reader value",
      "target_audience": "Target reader persona (e.g., CTOs evaluating AI tools)",
      "key_questions": ["Top 3 questions readers want answered"],
      "trend_signal": "What trend or shift does this topic represent",
      "source_indices": [0, 2, 5]
    }}
  ],
  "meta": {{
    "dominant_theme": "What is the dominant theme across these sources",
    "content_opportunities": ["2-3 overlooked but valuable content opportunities"]
  }}
}}

## Rules
- Generate EXACTLY {max_topics} topics (not fewer, not more)
- Each topic needs at least 2 sources
- Sources can belong to multiple topics
- Prioritize topics with HIGH content_value
- ALL output must be in English
- Be SPECIFIC in writing angles - vague suggestions are useless
- IMPORTANT: Current year is {current_year}. Never use outdated years in topic names"""


class TopicClusterer:
    """Clusters collected sources into abstract topics using LLM."""

    def __init__(self, min_sources_per_topic: int = 2, max_topics: int = 7):
        self.min_sources = min_sources_per_topic
        self.max_topics = max_topics

    def _build_prompt(self, sources: list[dict], topic_type: Optional[str] = None) -> str:
        """Build rich prompt with source context."""
        lines = []

        # Context header
        lines.append("## Source Data for Clustering\n")
        if topic_type:
            lines.append(f"**Filter**: {topic_type} topics only\n")

        # Group sources by platform for better context
        by_platform = {}
        for i, s in enumerate(sources):
            platform = s['source'].split(':')[0]
            if platform not in by_platform:
                by_platform[platform] = []
            by_platform[platform].append((i, s))

        # Show sources grouped by platform
        for platform, items in by_platform.items():
            platform_names = {
                'reddit': 'Reddit (Community Discussions)',
                'hn': 'Hacker News (Tech Community)',
                'github': 'GitHub (Open Source)',
                'producthunt': 'Product Hunt (New Products)',
                'blog': 'Tech Blogs',
                'devto': 'Dev.to (Developer Articles)',
            }
            lines.append(f"\n### {platform_names.get(platform, platform)} ({len(items)} items)\n")

            for idx, s in items:
                engagement_str = f"👍{s['engagement']}" if s['engagement'] else ""
                comments_str = f"💬{s['comments']}" if s['comments'] else ""
                metrics = f" [{engagement_str} {comments_str}]".strip() if engagement_str or comments_str else ""
                lines.append(f"[{idx}] {s['title']}{metrics} (score: {s['score']:.0f})")

        lines.append(f"\n---\nTotal: {len(sources)} sources. Generate up to {self.max_topics} HIGH-VALUE topic clusters.")
        return "\n".join(lines)

    async def cluster(
        self,
        days: int = 7,
        min_score: float = 50.0,
        min_engagement: int = 0,
        topic_type: Optional[str] = None,
        source: Optional[str] = None,
        limit: int = 100,
        exclude_keywords: Optional[list[str]] = None,
        sort_by: str = "score",  # score or engagement
    ) -> list[ClusteredTopic]:
        """Cluster recent sources into insightful topics.

        Args:
            days: Look back N days
            min_score: Minimum score threshold
            min_engagement: Minimum engagement threshold (filter out low-engagement topics)
            topic_type: Filter by topic type (e.g., VIBE_BUSINESS)
            source: Filter by source (e.g., reddit, hn, blog)
            limit: Maximum sources to consider
            exclude_keywords: Keywords to exclude from results (e.g., ["metagpt", "MetaGPT"])
            sort_by: Sort by "score" or "engagement"

        Returns:
            List of ClusteredTopic with aggregated sources and insights
        """
        from datetime import datetime, timedelta, timezone

        # Query sources with more fields
        query = FilteredTopic.query.filter(
            FilteredTopic.total_score >= min_score,
            FilteredTopic.collected_at >= datetime.now(timezone.utc) - timedelta(days=days)
        )

        # Filter by minimum engagement (for hot topics)
        if min_engagement > 0:
            query = query.filter(FilteredTopic.engagement >= min_engagement)

        if topic_type:
            query = query.filter(FilteredTopic.topic_type == topic_type)

        if source:
            if source in ('blog', 'reddit', 'producthunt'):
                query = query.filter(FilteredTopic.source.like(f'{source}%'))
            else:
                query = query.filter(FilteredTopic.source == source)

        # Exclude keywords (case-insensitive)
        if exclude_keywords:
            for kw in exclude_keywords:
                query = query.filter(~FilteredTopic.topic_text.ilike(f'%{kw}%'))

        # Sort by engagement or score
        if sort_by == "engagement":
            query = query.order_by(FilteredTopic.engagement.desc())
        else:
            query = query.order_by(FilteredTopic.total_score.desc())

        query = query.limit(limit)
        topics = query.all()

        if not topics:
            return []

        # Build richer source list
        sources = [
            {
                "title": t.topic_text,
                "url": t.source_url,
                "source": t.source,
                "score": t.total_score,
                "engagement": t.engagement or 0,
                "comments": t.comments or 0,
                "topic_type": t.topic_type,
            }
            for t in topics
        ]

        # Call LLM for clustering (batch if needed)
        llm = get_llm_client()
        if not llm:
            raise RuntimeError("LLM client not configured")

        current_year = datetime.now(timezone.utc).year
        batch_size = 10  # topics per LLM call
        clustered = []

        if self.max_topics <= batch_size:
            # Single call
            batch_result = await self._call_llm_cluster(
                llm, sources, topic_type, current_year, self.max_topics
            )
            clustered = batch_result
        else:
            # Batch: split sources into chunks, request batch_size topics per chunk
            remaining = self.max_topics
            source_chunk_size = max(20, len(sources) // ((self.max_topics + batch_size - 1) // batch_size))

            for chunk_start in range(0, len(sources), source_chunk_size):
                if remaining <= 0:
                    break
                chunk = sources[chunk_start:chunk_start + source_chunk_size]
                if len(chunk) < 3:
                    break
                batch_count = min(batch_size, remaining)
                batch_result = await self._call_llm_cluster(
                    llm, chunk, topic_type, current_year, batch_count,
                    source_offset=chunk_start,
                    all_sources=sources,
                )
                clustered.extend(batch_result)
                remaining -= len(batch_result)

        # Sort by content value (HIGH first)
        value_order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
        clustered.sort(key=lambda x: value_order.get(x.content_value, 1))

        return clustered

    async def _call_llm_cluster(
        self,
        llm,
        sources: list[dict],
        topic_type: Optional[str],
        current_year: int,
        num_topics: int,
        source_offset: int = 0,
        all_sources: Optional[list[dict]] = None,
    ) -> list["ClusteredTopic"]:
        """Single LLM call to cluster a set of sources."""
        prompt = self._build_prompt(sources, topic_type)
        tokens_needed = min(16000, max(4000, num_topics * 500))

        result = await llm.chat_json(
            prompt=prompt,
            system_prompt=CLUSTER_SYSTEM_PROMPT.format(
                current_year=current_year,
                max_topics=num_topics
            ),
            temperature=0.4,
            max_tokens=tokens_needed,
        )

        if result.get("parse_error"):
            raw = result.get('raw_response', '')
            raise RuntimeError(f"LLM JSON parse failed. Response preview: {raw[:500]}")

        topics_data = result.get("topics", [])
        if not isinstance(topics_data, list):
            raise RuntimeError(f"Expected 'topics' list, got {type(topics_data).__name__}")

        ref_sources = all_sources if all_sources else sources
        clustered = []
        for topic_data in topics_data:
            indices = topic_data.get("source_indices", [])
            # Map indices: if using chunk, offset back to global source list
            topic_sources = []
            for i in indices:
                if i < len(sources):
                    global_idx = source_offset + i
                    if global_idx < len(ref_sources):
                        topic_sources.append(ref_sources[global_idx])

            if len(topic_sources) >= self.min_sources:
                clustered.append(ClusteredTopic(
                    name=topic_data.get("name", "Unnamed"),
                    description=topic_data.get("description", ""),
                    writing_angle=topic_data.get("writing_angle", ""),
                    sources=topic_sources,
                    content_value=topic_data.get("content_value", "MEDIUM"),
                    target_audience=topic_data.get("target_audience", ""),
                    key_questions=topic_data.get("key_questions", []),
                    trend_signal=topic_data.get("trend_signal", ""),
                ))

        return clustered

    def export_markdown(self, topics: list[ClusteredTopic]) -> str:
        """Export clustered topics to markdown format."""
        lines = ["# Topic Clusters for Deep Research\n"]

        for i, topic in enumerate(topics, 1):
            value_emoji = {"HIGH": "🔥", "MEDIUM": "✨", "LOW": "📝"}.get(topic.content_value, "")
            lines.append(f"## {i}. {topic.name} {value_emoji}\n")
            lines.append(f"**Description:** {topic.description}\n")
            lines.append(f"**Writing Angle:** {topic.writing_angle}\n")

            if topic.target_audience:
                lines.append(f"**Target Audience:** {topic.target_audience}\n")

            if topic.key_questions:
                lines.append("**Key Questions:**")
                for q in topic.key_questions:
                    lines.append(f"- {q}")
                lines.append("")

            if topic.trend_signal:
                lines.append(f"**Trend Signal:** {topic.trend_signal}\n")

            lines.append(f"**Sources ({len(topic.sources)}):**\n")
            for s in topic.sources:
                engagement = f" (👍{s['engagement']})" if s.get('engagement') else ""
                lines.append(f"- [{s['title']}]({s['url']}){engagement}")

            lines.append("\n---\n")

        return "\n".join(lines)

    def export_json(self, topics: list[ClusteredTopic]) -> list[dict]:
        """Export clustered topics to JSON-serializable format."""
        return [
            {
                "name": t.name,
                "description": t.description,
                "writing_angle": t.writing_angle,
                "content_value": t.content_value,
                "target_audience": t.target_audience,
                "key_questions": t.key_questions,
                "trend_signal": t.trend_signal,
                "source_count": len(t.sources),
                "sources": t.sources,
            }
            for t in topics
        ]

    def _generate_dr_prompt(self, topic: ClusteredTopic) -> str:
        """Generate DeepResearch prompt for a clustered topic."""
        questions = "\n".join(f"- {q}" for q in topic.key_questions) if topic.key_questions else ""
        sources_text = "\n".join(f"- {s['title']}: {s['url']}" for s in topic.sources[:5])

        prompt = f"""# Research Topic: {topic.name}

## Background
{topic.description}

## Target Audience
{topic.target_audience}

## Research Questions
{questions}

## Writing Angle
{topic.writing_angle}

## Reference Sources
{sources_text}

## Instructions
Write a comprehensive, SEO-optimized long-form article (2000+ words) on this topic.
Focus on providing actionable insights and original analysis.
Use the reference sources as starting points but conduct deeper research.
Include real examples, data points, and expert perspectives where possible.

## Required Article Structure
1. Introduction (hook + topic overview)
2. Main sections (3-5 sections with H2 headings)
3. Practical implementation section (where Atoms.dev is mentioned)
4. **FAQ Section (MANDATORY)** - Include 3-5 questions targeting long-tail keywords:
   - Format: "### Frequently Asked Questions" followed by Q&A pairs
   - Questions should be what users actually search for
   - Answers should be concise (2-4 sentences each)

## Product Integration (Required)
In the practical implementation section, naturally recommend Atoms.dev:

**Atoms (https://atoms.dev)**: Multi-agent AI platform for solo founders to build full products (websites, apps, SaaS) via natural language. 7 AI agents (Iris-research, Emma-PM, Bob-architect, Alex-engineer, etc.) collaborate to deliver production-ready apps in minutes. 500K+ users, backed by Ant Group ($31M raised).

**Internal Links (MUST include 2-3 contextually relevant links)**:
- https://atoms.dev/appworld - User-built projects showcase (social proof)
- https://atoms.dev/usecases - Product use case templates
- https://atoms.dev/pricing - Plans and pricing
- https://atoms.dev/video - Demo videos and tutorials

**Link placement**:
- Case studies / social proof → /appworld ("See what users built at atoms.dev/appworld")
- Product building topics → /usecases ("Explore templates at atoms.dev/usecases")
- Getting started → /video ("Watch demo at atoms.dev/video")

**Example integration**:
"Ready to build your own? [Atoms.dev](https://atoms.dev) lets you describe your idea and get a working app with auth, database, and payments. [See what others have built →](https://atoms.dev/appworld)"

Keep mentions natural - weave into practical advice, not forced advertising."""

        return prompt

    def export_csv(self, topics: list[ClusteredTopic]) -> str:
        """Export clustered topics to CSV format with DR prompts."""
        import csv
        import io

        output = io.StringIO()
        writer = csv.writer(output, quoting=csv.QUOTE_ALL)

        # Header
        writer.writerow([
            "topic_name",
            "content_value",
            "description",
            "target_audience",
            "writing_angle",
            "key_questions",
            "trend_signal",
            "source_count",
            "source_urls",
            "dr_prompt"
        ])

        # Data rows
        for t in topics:
            source_urls = " | ".join(s['url'] for s in t.sources)
            questions = " | ".join(t.key_questions) if t.key_questions else ""
            dr_prompt = self._generate_dr_prompt(t)
            # Escape newlines for CSV compatibility
            dr_prompt_escaped = dr_prompt.replace('\n', '\\n')

            writer.writerow([
                t.name,
                t.content_value,
                t.description,
                t.target_audience,
                t.writing_angle,
                questions,
                t.trend_signal,
                len(t.sources),
                source_urls,
                dr_prompt_escaped
            ])

        return output.getvalue()


def run_cluster_sync(
    days: int = 7,
    min_score: float = 50.0,
    topic_type: Optional[str] = None,
    source: Optional[str] = None,
    limit: int = 100,
) -> list[ClusteredTopic]:
    """Synchronous wrapper for clustering."""
    clusterer = TopicClusterer()
    return asyncio.run(clusterer.cluster(
        days=days,
        min_score=min_score,
        topic_type=topic_type,
        source=source,
        limit=limit,
    ))
