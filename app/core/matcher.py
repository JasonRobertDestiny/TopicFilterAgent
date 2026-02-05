"""Topic matcher using keyword matching and LLM semantic analysis."""

import re
from dataclasses import dataclass
from typing import Optional

from app.core.keywords import MGX_KEYWORDS


@dataclass
class MatchResult:
    """Result of topic matching."""

    is_relevant: bool
    relevance_score: float
    matched_category: Optional[str]
    matched_keywords: list[str]
    topic_type: Optional[str]
    reasoning: str


class TopicMatcher:
    """Match topics against MGX keywords using multi-stage approach."""

    # Patterns for long-tail matching
    PATTERNS = [
        (r"(how to|tutorial|guide).*(ai|coding|agent)", "HOW_TO"),
        (r"(best|top \d+).*(ai|coding|agent|tool)", "COMPARISON"),
        (r"(\w+)\s+vs\s+(\w+)", "COMPARISON"),
        (r"(release|launch|announce).*(ai|model|tool)", "PRODUCT_LAUNCH"),
        (r"(claude|gpt|gemini|llama).*(release|launch|\d+)", "AI_MODEL_RELEASE"),
        (r"(down|outage|error|issue).*(chatgpt|github|openai)", "SERVICE_OUTAGE"),
        (r"(benchmark|eval|test|score).*(ai|llm|model)", "TECH_BENCHMARK"),
        (r"(open.?source|github).*(ai|model|tool)", "OPEN_SOURCE"),
        (r"(multi.?agent|agent.?system|agentic)", "MULTI_AGENT"),
        # Vibe coding (AI-assisted programming technique)
        (r"(vibe\s*(coding|coder))", "VIBE_CODING"),
        # Vibe business ecosystem (solopreneur/indie business model)
        (r"(vibe\s*(business|marketing|design|economy|subscription|membership))", "VIBE_BUSINESS"),
        (r"(vibe-?(first|led|driven|based|aware))", "VIBE_BUSINESS"),
        (r"(solopreneur|solo\s*founder|solo\s*entrepreneur|solo\s*business)", "VIBE_BUSINESS"),
        (r"(one.?person\s*(startup|company|business|unicorn))", "VIBE_BUSINESS"),
        (r"(indie\s*(hacker|maker)|side\s*(hustle|project))", "VIBE_BUSINESS"),
        (r"(bootstrap(ped)?|saas\s*founder)", "VIBE_BUSINESS"),
        (r"(creator\s*(economy|led)|personal\s*brand)", "VIBE_BUSINESS"),
        (r"(no.?code|low.?code).*(startup|business|entrepreneur|ai)", "VIBE_BUSINESS"),
        (r"(ai\s*(entrepreneur|solopreneur|automation|workflow))", "VIBE_BUSINESS"),
        (r"(ai-?(first|powered)\s*business)", "VIBE_BUSINESS"),
        (r"(agentic\s*(business|workflow)|agent-?first)", "VIBE_BUSINESS"),
        (r"(emotional\s*(branding|value)|high-?margin)", "VIBE_BUSINESS"),
    ]

    # Dynamic extraction patterns for entities not in keyword list
    ENTITY_PATTERNS = [
        # AI model versions (gpt-4.5, claude-3.5, gemini-2.0, llama-4, etc.)
        r"\b(gpt-?[\d.]+[a-z]*|o[13]-?(?:mini|pro|preview)?)\b",
        r"\b(claude-?[\d.]+(?:\s*(?:sonnet|opus|haiku))?)\b",
        r"\b(gemini-?[\d.]+(?:\s*(?:pro|flash|ultra))?)\b",
        r"\b(llama-?[\d.]+[a-z]*)\b",
        r"\b(deepseek-?(?:v[\d]+|r[\d]+|coder)?)\b",
        r"\b(qwen-?[\d.]+[a-z]*)\b",
        r"\b(mistral-?[\d.]*[a-z]*|mixtral[\d.]*)\b",
        # AI products and tools
        r"\b(cursor(?:\s+ai)?|windsurf|codeium|copilot)\b",
        r"\b(devin|manus|cline|aider|bolt\.new|lovable|v0)\b",
        r"\b(langchain|llamaindex|langgraph|autogen|crewai)\b",
        # Technical terms
        r"\b(rag|mcp|lora|qlora|peft|rlhf|dpo)\b",
        r"\b(fine-?tuning|embeddings?|vector\s*db)\b",
        r"\b(transformer|attention|tokenizer)\b",
        # Action keywords
        r"\b(vs|versus|alternative|benchmark|tutorial|guide)\b",
    ]

    def __init__(self, llm_client=None, use_llm: bool = False, llm_threshold: float = 0.3):
        """Initialize matcher.

        Args:
            llm_client: Optional LLM client for semantic matching
            use_llm: Enable LLM fallback when quick_match scores below threshold
            llm_threshold: Score threshold below which LLM matching is triggered
        """
        self.llm_client = llm_client
        self.use_llm = use_llm
        self.llm_threshold = llm_threshold

    def extract_entities(self, text: str) -> list[str]:
        """Extract AI-related entities from text using patterns."""
        entities = []
        text_lower = text.lower()

        for pattern in self.ENTITY_PATTERNS:
            matches = re.findall(pattern, text_lower, re.IGNORECASE)
            entities.extend(matches)

        # Dedupe and clean
        return list(set(e.strip() for e in entities if e.strip()))

    def quick_match(self, topic_text: str) -> MatchResult:
        """Fast keyword matching without LLM."""
        topic_lower = topic_text.lower()
        matched_keywords = []
        matched_category = None
        best_weight = 0.0

        # Check each category
        for category, config in MGX_KEYWORDS.items():
            if category == "longtail_patterns":
                continue

            weight = config.get("weight", 0.8)
            keywords = config.get("keywords", [])

            # Handle nested categories (like trending_keywords)
            if not keywords:
                for sub_key, sub_list in config.items():
                    if sub_key != "weight" and isinstance(sub_list, list):
                        keywords.extend(sub_list)

            for kw in keywords:
                if kw.lower() in topic_lower:
                    matched_keywords.append(kw)
                    if weight > best_weight:
                        best_weight = weight
                        matched_category = category

        # Extract additional entities not in keyword list
        extracted_entities = self.extract_entities(topic_text)
        for entity in extracted_entities:
            if entity not in [k.lower() for k in matched_keywords]:
                matched_keywords.append(entity)

        # Pattern matching for topic type
        topic_type = None
        for pattern, t_type in self.PATTERNS:
            if re.search(pattern, topic_lower, re.IGNORECASE):
                topic_type = t_type
                break

        # Calculate relevance score
        if matched_keywords:
            # Base score + bonus for more keywords (max 1.0)
            base_score = 0.5 + len(matched_keywords) * 0.08
            relevance_score = min(base_score, 1.0) * max(best_weight, 0.7)
            is_relevant = True
            reasoning = f"Matched: {', '.join(matched_keywords[:8])}"
        else:
            relevance_score = 0.0
            is_relevant = False
            reasoning = "No keyword match found"

        return MatchResult(
            is_relevant=is_relevant,
            relevance_score=relevance_score,
            matched_category=matched_category,
            matched_keywords=matched_keywords[:15],  # Allow more keywords
            topic_type=topic_type,
            reasoning=reasoning,
        )

    async def llm_match(self, topic_text: str, source: str, engagement: int) -> MatchResult:
        """LLM-based semantic matching for deeper analysis."""
        if not self.llm_client:
            return self.quick_match(topic_text)

        prompt = f'''You are an SEO expert for MGX (MetaGPT X), a multi-agent AI development platform.

Evaluate if this topic is relevant to MGX's target audience:

Topic: "{topic_text}"
Source: {source}
Engagement: {engagement}

MGX Core Business:
- Vibe Coding: AI-assisted programming
- Coding Agent: AI programming agents
- Multi-Agent Systems: Agent orchestration

Evaluate:
1. Is this topic related to AI coding tools, AI agents, or AI models?
2. Would users searching this be interested in MGX?
3. What keyword category does it match?
4. What type of topic is this?

Output JSON only:
{{
    "relevance_score": 0.0-1.0,
    "matched_category": "core|brand|competitor|model|category|none",
    "matched_keywords": ["keyword1", "keyword2"],
    "topic_type": "AI_MODEL_RELEASE|PRODUCT_LAUNCH|SERVICE_OUTAGE|TECH_BENCHMARK|HOW_TO|COMPARISON|OPEN_SOURCE|MULTI_AGENT|OTHER",
    "reasoning": "1-2 sentence Chinese explanation"
}}'''

        try:
            data = await self.llm_client.chat_json(prompt, temperature=0.3)

            if data.get("parse_error"):
                return self.quick_match(topic_text)

            return MatchResult(
                is_relevant=data.get("relevance_score", 0) >= 0.3,
                relevance_score=data.get("relevance_score", 0),
                matched_category=data.get("matched_category"),
                matched_keywords=data.get("matched_keywords", []),
                topic_type=data.get("topic_type"),
                reasoning=data.get("reasoning", ""),
            )
        except Exception as e:
            print(f"LLM match error: {e}")
            return self.quick_match(topic_text)

    async def match_with_llm_fallback(
        self, topic_text: str, source: str, engagement: int
    ) -> MatchResult:
        """Match with optional LLM fallback for low-confidence results."""
        result = self.quick_match(topic_text)

        # If LLM is enabled and quick_match score is below threshold, try LLM
        if self.use_llm and self.llm_client and result.relevance_score < self.llm_threshold:
            llm_result = await self.llm_match(topic_text, source, engagement)
            # Use LLM result if it found higher relevance
            if llm_result.relevance_score > result.relevance_score:
                return llm_result

        return result

    def match(self, topic_text: str) -> MatchResult:
        """Synchronous matching using quick match only."""
        return self.quick_match(topic_text)
