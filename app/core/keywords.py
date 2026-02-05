"""MGX keyword system for topic matching.

Keyword categories:
1. Core keywords - Direct MGX product terms
2. Brand keywords - MGX brand mentions
3. Trending keywords - Hot search terms (models, products, tools)
4. Longtail patterns - Question/attribute/action modifiers
5. MGX-related topics - Technical areas aligned with MGX platform
"""

MGX_KEYWORDS = {
    # 1. Core Keywords - Vibe coding and agent development
    "core_keywords": {
        "weight": 1.0,
        "keywords": [
            # Vibe coding concept
            "vibe coding", "vibe coder", "vibe code",
            "coding agent", "code agent", "ai coding agent",
            "ai coder", "ai programmer",

            # Deep research and agents
            "deep research agent", "research agent",
            "ai agent", "ai agents", "autonomous agent",

            # Vibe business ecosystem - Core concepts
            "vibe business", "vibe businesses", "vibe-based business",
            "vibe economy", "vibe-first business", "vibe-led business", "vibe-driven business",
            "vibe entrepreneur", "vibe solopreneur",
            "ai business automation", "ai-first business",
            "one person startup", "one-person startup",
            "one person unicorn", "one-person unicorn",
            "solopreneur", "solo founder", "solo entrepreneur",
            "ai solopreneur", "ai entrepreneur",

            # Vibe business - Marketing and brand
            "vibe marketing", "vibe-led marketing", "vibe design",
            "emotional branding", "emotional resonance", "cultural resonance",
            "mood-based targeting", "vibe-based personalization",
            "immersive brand experience",

            # Vibe business - AI/Agent tools
            "ai vibe business", "ai-powered vibe business",
            "vibe-aware ai", "emotion-aware ai",
            "ai agent business", "agentic business", "agent-first workflow",
            "no-code ai agents", "natural language agents", "llm agents for business",

            # Vibe business - Creator economy
            "creator economy", "creator-led vibe business",
            "solo business", "one-person ai business",
            "personal brand", "vibe-based personal brand",
            "indie hacker", "indie hackers", "indie maker",
            "side hustle", "side project",
            "bootstrap", "bootstrapped",

            # Vibe business - Business models
            "vibe subscription", "vibe membership",
            "vibe-based pricing", "emotional value pricing",
            "high-margin solo business", "saas founder",

            # Multi-agent systems
            "multi-agent", "multi agent", "multiagent",
            "agent orchestration", "agent coordination",
            "agentic workflow", "agentic ai",

            # AI development
            "ai agent development", "agent development",
            "ai agent framework", "agent framework",
        ]
    },

    # 2. Brand Keywords - MGX and MetaGPT
    "brand_keywords": {
        "weight": 1.0,
        "keywords": [
            "MGX", "mgx.dev", "mgx dev",
            "MetaGPT X", "MetaGPT-X", "metagptx",
            "MetaGPT", "metagpt",
        ]
    },

    # 3. Trending Keywords - Hot search terms
    "trending_keywords": {
        "weight": 0.9,

        # 3.1 Model terms - Latest AI models
        "model_terms": [
            # OpenAI models
            "gpt-5", "gpt5", "gpt 5",
            "gpt-4o", "gpt-4", "chatgpt",
            "o1", "o1-pro", "o1-preview",
            "o3", "o3-mini",
            "sora", "sora2", "sora 2", "sora 2 prompt", "how to use sora2",

            # Google models
            "gemini", "gemini 2", "gemini 3", "gemini2", "gemini3",
            "gemini 2.0", "gemini 2.0 flash",
            "gemini 3 vs gemini2", "gemini 3 vs gemini 2",

            # Anthropic models
            "claude", "claude 4", "claude 3.5", "claude sonnet",
            "claude opus", "claude code", "claude computer use",

            # Open source models
            "llama", "llama 4", "llama 3.3",
            "deepseek", "deepseek v3", "deepseek r1",
            "qwen", "qwen 2.5", "qwen 3",
            "mistral", "mixtral",
            "minimax",

            # Reasoning models
            "reasoning model", "chain of thought", "cot",
        ],

        # 3.2 AI Products - Coding tools and agents
        "ai_products": [
            # Coding assistants (competitors)
            "cursor", "cursor ai", "cursor ide",
            "github copilot", "copilot",
            "windsurf", "codeium",
            "replit", "replit agent",
            "aider", "continue dev",

            # AI coding agents
            "devin", "devin ai",
            "manus", "manus ai",
            "cline", "roo cline",
            "bolt", "bolt.new",
            "lovable", "lovable dev",
            "v0", "v0 dev", "vercel v0",
            "anything app", "anything ai",

            # AI Labs
            "openai", "anthropic", "google ai", "deepmind", "meta ai",

            # Chat products
            "chatgpt", "chatgpt pulse", "chatgpt plus",
            "claude ai", "perplexity",
            "character ai", "poly ai",
            "spicychat", "crushon", "cenice ai",
            "higgsfield ai",

            # No-code/Low-code AI
            "ai website builder", "ai app builder",
            "ai no-code", "no-code ai",

            # Vibe business tools
            "make automation", "n8n", "zapier ai",
            "ai workflow", "ai automation",
        ],

        # 3.3 Tool terms - Utility searches
        "tool_terms": [
            "AI PowerPoint Generator", "AI PPT maker",
            "AI Presentation Templates", "AI slides",
            "AI website builder", "AI site builder",
            "AI code generator", "AI code completion",
            "AI image generator", "AI video generator",
            "AI voice generator", "AI music generator",
        ],

        # 3.4 Category/Comparison terms - High SEO value
        "category_terms": [
            "best vibe coding agent",
            "best ai coding agent", "best ai coder",
            "best coding assistant", "best ai assistant",
            "top 10 ai coding tools", "top ai coding tools",
            "top 10 ai agents", "best ai agents 2025",
            "ai coding tools comparison",
            "ai agent comparison",
        ],
    },

    # 4. Longtail Patterns - Modifiers for long-tail keywords
    "longtail_patterns": {
        "weight": 0.8,

        # Question modifiers
        "question": [
            "how to", "what is", "why", "which", "where",
            "how do i", "can i", "should i",
            "how to use", "how to build", "how to create",
        ],

        # Attribute modifiers
        "attribute": [
            "features", "pricing", "price", "cost",
            "tutorial", "guide", "documentation",
            "review", "reviews", "rating",
            "free", "open source", "self-hosted",
        ],

        # Action modifiers (comparison, alternatives)
        "action": [
            "vs", "versus", "compared to", "comparison",
            "alternative", "alternatives", "better than",
            "replace", "instead of", "or",
        ],

        # Audience modifiers
        "audience": [
            "for beginners", "for developers", "for students",
            "for teams", "for enterprise", "for startups",
            "beginner", "advanced", "professional",
        ],
    },

    # 5. MGX-Related Topics - Aligned with MGX platform capabilities
    "mgx_topics": {
        "weight": 0.85,

        # Technical development topics
        "tech_development": [
            "hugging face", "huggingface",
            "jupyter notebook", "jupyter lab",
            "python development", "python coding",
            "machine learning", "deep learning",
            "neural network", "transformer",
            "fine-tuning", "fine tuning", "finetuning",
            "LoRA", "QLoRA", "PEFT",
        ],

        # Multi-agent system topics
        "multi_agent_topics": [
            "multi-agent system", "multi agent system",
            "agent communication", "agent collaboration",
            "CrewAI", "crew ai",
            "AutoGen", "autogen",
            "LangGraph", "langgraph",
            "agent swarm", "swarm intelligence",
        ],

        # AI development tools
        "ai_dev_tools": [
            "LangChain", "langchain",
            "LlamaIndex", "llamaindex",
            "vector database", "vector db",
            "RAG", "retrieval augmented generation",
            "embeddings", "semantic search",
            "prompt engineering", "prompting",
            "MCP", "model context protocol",
            "function calling", "tool use",
        ],

        # AI website/app building
        "ai_building": [
            "ai website builder", "ai app builder",
            "ai powered website", "ai generated website",
            "no-code ai", "low-code ai",
            "ai for data science", "ai data analysis",
        ],

        # Content types (for topic classification)
        "content_types": [
            "tutorial", "how to", "guide",
            "comparison", "vs", "versus",
            "review", "benchmark", "evaluation",
            "alternative", "alternatives",
            "announcement", "release", "launch",
        ],
    },
}


def _extract_keywords_from_config(config: dict) -> list[str]:
    """Extract all keywords from a category config dict."""
    keywords = []
    for key, value in config.items():
        if key == "weight":
            continue
        if isinstance(value, list):
            keywords.extend(value)
        elif isinstance(value, dict):
            for sub_list in value.values():
                if isinstance(sub_list, list):
                    keywords.extend(sub_list)
    return keywords


def get_keywords_by_category() -> dict[str, dict[str, float | list[str]]]:
    """Get keywords organized by category for weighted matching."""
    return {
        category: {
            "weight": config.get("weight", 1.0),
            "keywords": [k.lower() for k in _extract_keywords_from_config(config)]
        }
        for category, config in MGX_KEYWORDS.items()
        if isinstance(config, dict)
    }


def get_all_keywords() -> list[str]:
    """Get flattened list of all keywords for quick matching."""
    all_kw = []
    for data in get_keywords_by_category().values():
        keywords = data.get("keywords")
        if isinstance(keywords, list):
            all_kw.extend(keywords)
    return list(set(all_kw))


ALL_KEYWORDS = get_all_keywords()
KEYWORDS_BY_CATEGORY = get_keywords_by_category()


# Engagement normalization benchmarks by source
ENGAGEMENT_BENCHMARKS = {
    "hn": {"p50": 50, "p90": 200, "p99": 500},
    "reddit": {"p50": 100, "p90": 500, "p99": 2000},
    "github": {"p50": 100, "p90": 500, "p99": 2000},
    "devto": {"p50": 20, "p90": 100, "p99": 300},
    "blog": {"p50": 10, "p90": 50, "p99": 100},
    "news": {"p50": 10, "p90": 50, "p99": 100},
    "trends": {"p50": 50, "p90": 80, "p99": 100},
}


# Topic type classification rules
TOPIC_TYPES = {
    "AI_MODEL_RELEASE": [
        "release", "launch", "announce", "introducing", "new model",
        "gpt-5", "gpt5", "claude 4", "gemini 3", "llama 4",
        "deepseek", "qwen", "mistral", "o3", "o1",
    ],
    "PRODUCT_LAUNCH": [
        "launch", "release", "beta", "alpha", "preview",
        "new feature", "now available", "introducing",
    ],
    "HOW_TO": [
        "how to", "tutorial", "guide", "step by step",
        "getting started", "learn", "beginner",
    ],
    "COMPARISON": [
        "vs", "versus", "compared", "comparison", "better than",
        "alternative", "or", "which is better",
    ],
    "BENCHMARK": [
        "benchmark", "performance", "speed", "evaluation",
        "test results", "comparison", "score",
    ],
    "OPEN_SOURCE": [
        "open source", "open-source", "github", "repository",
        "self-hosted", "free", "mit license", "apache",
    ],
    "MULTI_AGENT": [
        "multi-agent", "multi agent", "agent system",
        "agent orchestration", "crew", "swarm",
        "autogen", "crewai", "langgraph",
    ],
    "CODING_AGENT": [
        "coding agent", "code agent", "ai coder",
        "devin", "cursor", "copilot", "aider",
        "vibe coding", "vibe coder",
    ],
    "VIBE_BUSINESS": [
        # Core vibe business terms
        "vibe business", "vibe economy", "vibe-first", "vibe-led", "vibe-driven",
        "vibe marketing", "vibe design", "vibe-based",
        # Solopreneur / Indie
        "solopreneur", "solo founder", "solo entrepreneur", "solo business",
        "one-person", "one person unicorn", "one-person startup",
        "indie hacker", "indie maker", "side hustle", "side project",
        "bootstrap", "bootstrapped", "saas founder",
        # AI entrepreneur
        "ai entrepreneur", "ai solopreneur", "agentic business",
        "ai-first business", "ai-powered business",
        # Creator economy
        "creator economy", "creator-led", "personal brand",
        # Business models
        "emotional branding", "emotional value", "high-margin",
    ],
}
