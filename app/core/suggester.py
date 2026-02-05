"""AI-powered suggestion generator for topics."""

from dataclasses import dataclass
from typing import Optional

from app.core.llm import LLMClient, get_llm_client


@dataclass
class TopicSuggestions:
    """Suggestions generated for a topic."""

    title: str
    keywords: list[str]
    angle: str


class TopicSuggester:
    """Generate SEO-optimized suggestions for topics."""

    SYSTEM_PROMPT = """You are an SEO expert for MGX (MetaGPT X), a multi-agent AI development platform.
Your job is to create compelling, SEO-optimized content suggestions for trending AI topics.

MGX targets developers and tech leaders interested in:
- AI-assisted programming (Vibe Coding)
- AI coding agents (Cursor, Devin, Manus)
- Multi-agent AI systems
- LLM integration and fine-tuning
"""

    def __init__(self, llm_client: Optional[LLMClient] = None):
        self.llm_client = llm_client

    def _get_client(self) -> Optional[LLMClient]:
        """Get LLM client, lazily initialized."""
        if self.llm_client:
            return self.llm_client
        return get_llm_client()

    async def generate_suggestions(
        self,
        topic_text: str,
        source: str,
        topic_type: Optional[str] = None,
        matched_keywords: Optional[list[str]] = None,
    ) -> Optional[TopicSuggestions]:
        """Generate title, keywords, and angle for a topic."""
        client = self._get_client()
        if not client:
            return None

        keywords_str = ", ".join(matched_keywords) if matched_keywords else "none"

        prompt = f"""Create SEO-optimized content suggestions for this trending topic:

Topic: "{topic_text}"
Source: {source}
Type: {topic_type or "unknown"}
Matched Keywords: {keywords_str}

Generate:
1. title: A compelling blog post title (50-70 chars, include primary keyword)
2. keywords: 5-8 target keywords for SEO (mix of head and long-tail)
3. angle: A unique content angle that positions MGX as thought leader (2-3 sentences)

Respond in JSON only:
{{
    "title": "Your compelling title here",
    "keywords": ["keyword1", "keyword2", "keyword3", "keyword4", "keyword5"],
    "angle": "The unique angle for this content..."
}}"""

        try:
            result = await client.chat_json(
                prompt=prompt,
                system_prompt=self.SYSTEM_PROMPT,
                temperature=0.7,
                max_tokens=1024,
            )

            if result.get("parse_error"):
                return None

            return TopicSuggestions(
                title=result.get("title", ""),
                keywords=result.get("keywords", []),
                angle=result.get("angle", ""),
            )
        except Exception as e:
            print(f"Suggestion generation failed: {e}")
            return None


async def generate_topic_suggestions(topic) -> bool:
    """Generate and save suggestions for a FilteredTopic.

    Args:
        topic: FilteredTopic model instance

    Returns:
        True if suggestions were generated and saved, False otherwise
    """
    suggester = TopicSuggester()

    suggestions = await suggester.generate_suggestions(
        topic_text=topic.topic_text,
        source=topic.source,
        topic_type=topic.topic_type,
        matched_keywords=topic.matched_keywords,
    )

    if not suggestions:
        return False

    # Update topic with suggestions
    topic.suggested_title = suggestions.title
    topic.suggested_keywords = suggestions.keywords
    topic.suggested_angle = suggestions.angle

    return True
