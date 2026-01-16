# Topic Filter Agent - MVP PRD

> Version: 1.1 | Date: 2026-01-09 | Status: Ready for Implementation

---

## 1. Project Overview

### 1.1 What This Project Does

**Topic Filter Agent** is a standalone full-stack system that:
1. **Collects** trending topics from external sources (HN, Reddit, GitHub, Dev.to, blogs)
2. **Filters** topics relevant to MGX keywords using LLM
3. **Scores & Ranks** topics by potential ROI
4. **Displays** filtered topics in a polished Web UI
5. **Exports** high-quality topic data for downstream DR Agent (other team)

### 1.2 What This Project Does NOT Do

| Out of Scope | Who Handles |
|--------------|-------------|
| Content generation | DR Agent (other team) |
| Article publishing | Publishing team |
| Page monitoring | ExternalMetricsMonitor (future) |
| Feedback loop | Phase 2 integration |

### 1.3 Core Value Proposition

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                         Topic Filter Agent Pipeline                              │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│   INPUT                    PROCESS                         OUTPUT               │
│                                                                                  │
│  ┌─────────────┐      ┌─────────────────────┐      ┌──────────────────────┐    │
│  │ HN/Reddit/  │      │   Topic Filter      │      │  High-Quality JSON   │    │
│  │ GitHub/Blog │─────▶│   Agent             │─────▶│  - Topics            │    │
│  │ Dev.to      │      │                     │      │  - Keywords          │    │
│  │ ~200/day    │      │  Collect → Filter   │      │  - Scores            │    │
│  └─────────────┘      │  → Score → Review   │      │  - Suggestions       │    │
│                       └─────────────────────┘      └──────────────────────┘    │
│                              │                              │                   │
│                              ▼                              ▼                   │
│                       ┌─────────────┐              ┌─────────────┐             │
│                       │  Web UI     │              │  DR Agent   │             │
│                       │  (Review)   │              │ (Other Team)│             │
│                       └─────────────┘              └─────────────┘             │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Information Sources

### 2.1 Source Matrix

| Source | Content | Frequency | Priority | Implementation |
|--------|---------|-----------|----------|----------------|
| **Blogs (P0)** |
| Lovable Blog | New articles | Daily | P0 | RSS/Scrape |
| Replit Blog | New articles | Daily | P0 | RSS/Scrape |
| Cursor Blog | New articles | Daily | P0 | RSS/Scrape |
| **Community (P0)** |
| Dev.to | AI/Coding Agent tags | Daily | P0 | Official API |
| Hacker News | AI/Coding hot posts | Daily | P0 | Firebase API |
| Reddit | r/LocalLLaMA, r/MachineLearning | Daily | P0 | JSON API |
| **Trending (P1)** |
| GitHub Trending | Hot repos | Daily | P1 | 3rd party API |
| Google Trends | AI/Coding trends | Weekly | P1 | pytrends |
| **Optional (P2)** |
| NewsAPI | News aggregation | Daily | P2 | API (key) |
| MCP Trends Hub | Unified trends | Daily | P2 | --use-mcp |

### 2.2 Crawler Specifications

| Crawler | Source | API Type | Rate Limit |
|---------|--------|----------|------------|
| `HNCrawler` | Hacker News | Firebase (no auth) | None |
| `RedditCrawler` | Reddit | Public JSON | 60 req/min |
| `GitHubCrawler` | GitHub Trending | 3rd party APIs | Variable |
| `DevToCrawler` | Dev.to | Official API | 10 req/sec |
| `BlogCrawler` | RSS feeds | RSS parsing | None |
| `TrendsCrawler` | Google Trends | pytrends | Limited |

### 2.3 Expected Volume

```
Per Collection Run (~2 min):
├── HN Top Stories: 50 items
├── Reddit (3 subs): 75 items
├── GitHub Trending: 30 items
├── Dev.to: 30 items
├── Blog RSS: 30 items
└── Total Raw: ~215 items

After LLM Filtering:
├── Relevant: ~40-50 items (20%)
├── Score >= 50: ~30-40 items
└── After Human Review: ~25 approved
```

---

## 3. MGX Keyword System

### 3.1 Category 1: Core Keywords (Weight: 1.0)

```python
CORE_KEYWORDS = [
    "vibe coding",
    "coding agent",
    "deep research agent",
    "vibe business",
    "multi-agent",
    "ai agent development",
    "agentic workflow"
]
```

### 3.2 Category 2: Brand Keywords (Weight: 1.0)

```python
BRAND_KEYWORDS = [
    "MGX", "MetaGPT X", "MetaGPT", "mgx.dev"
]
```

### 3.3 Category 3: Trending Keywords (Weight: 0.9)

```python
TRENDING_KEYWORDS = {
    "model_terms": [
        "sora2", "sora 2", "how to use sora2",
        "gemini3", "gemini 3", "gemini 2",
        "chatgpt pulse", "chatgpt",
        "claude 4", "gpt-5", "llama 4",
        "deepseek", "qwen", "minimax"
    ],
    "ai_products": [
        "higgsfield ai", "spicychat", "crushon", "cenice ai",
        "poly ai", "character ai",
        "cursor", "copilot", "windsurf", "codeium",
        "replit agent", "lovable", "bolt", "v0",
        "devin", "manus", "cline", "aider"
    ],
    "tool_terms": [
        "AI PowerPoint Generator",
        "AI Presentation Templates",
        "AI website builder",
        "AI code generator"
    ],
    "category_terms": [
        "best vibe coding agent",
        "top 10 ai coding tools",
        "best ai agents 2025"
    ]
}
```

### 3.4 Category 4: Long-tail Patterns (Weight: 0.8)

```python
LONGTAIL_PATTERNS = {
    "question": ["how to", "what is", "why", "which", "best"],
    "attribute": ["features", "pricing", "tutorial", "guide", "review"],
    "action": ["vs", "alternative", "compared to"],
    "audience": ["for beginners", "for developers", "for students"]
}
```

### 3.5 MGX-Related Topic Types

| Type | Example | ROI Expectation |
|------|---------|-----------------|
| AI_MODEL_RELEASE | "Claude 4 release", "GPT-5 announcement" | High (short burst) |
| PRODUCT_LAUNCH | "Cursor 0.45 features" | High |
| SERVICE_OUTAGE | "ChatGPT down", "GitHub outage" | Medium (instant traffic) |
| TECH_BENCHMARK | "AI coding benchmark" | Medium (long tail) |
| HOW_TO | "How to use Sora 2" | Medium (evergreen) |
| COMPARISON | "Cursor vs Copilot" | Medium-High |
| OPEN_SOURCE | GitHub trending AI repos | Medium |
| MULTI_AGENT | Multi-agent discussions | High (core business) |

---

## 4. Data Model

### 4.1 FilteredTopic

```python
class FilteredTopic(db.Model):
    __tablename__ = 'filtered_topics'

    id = Column(Integer, primary_key=True)

    # Core
    topic_text = Column(String(500), nullable=False, index=True)
    source = Column(String(50), nullable=False)      # hn/reddit/github/devto/blog
    source_url = Column(String(500))
    source_id = Column(String(100), unique=True)     # Dedup key

    # Engagement
    engagement = Column(Integer, default=0)          # points/stars
    comments = Column(Integer, default=0)

    # Scores (0.0 - 1.0)
    relevance_score = Column(Float)
    trend_score = Column(Float)
    freshness_score = Column(Float)
    total_score = Column(Float, index=True)          # 0-100

    # Match results
    matched_category = Column(String(50))            # core/brand/trending/longtail
    matched_keywords = Column(JSON)                  # ["cursor", "ai coding"]
    topic_type = Column(String(50))                  # AI_MODEL_RELEASE, etc.
    llm_reasoning = Column(Text)                     # Chinese explanation

    # Status
    status = Column(String(20), default='pending', index=True)
    reviewed_by = Column(String(100))
    reviewed_at = Column(DateTime)

    # Timestamps
    published_at = Column(DateTime)                  # Original source time
    collected_at = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)

    # AI suggestions for export
    suggested_title = Column(String(255))
    suggested_keywords = Column(JSON)
    suggested_angle = Column(Text)
```

---

## 5. Scoring Algorithm

### 5.1 Formula

```
Total Score = Relevance × 0.40 + Trend × 0.30 + Freshness × 0.30

Score Range: 0-100
```

### 5.2 Component Breakdown

| Component | Weight | Calculation |
|-----------|--------|-------------|
| Relevance | 40% | LLM semantic match score (0-1) |
| Trend | 30% | Normalized engagement by source |
| Freshness | 30% | Time decay (100% at 0h → 0% at 72h) |

### 5.3 Engagement Normalization

```python
BENCHMARKS = {
    "hn": {"p50": 50, "p90": 200, "p99": 500},
    "reddit": {"p50": 100, "p90": 500, "p99": 2000},
    "github": {"p50": 50, "p90": 200, "p99": 1000},
    "devto": {"p50": 20, "p90": 100, "p99": 300},
    "blog": {"p50": 10, "p90": 50, "p99": 100},
}
```

---

## 6. API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/topics` | List topics with filters |
| GET | `/api/topics/{id}` | Get topic detail |
| POST | `/api/topics/review` | Batch approve/reject |
| POST | `/api/collect` | Trigger collection |
| GET | `/api/export` | Export approved topics |
| GET | `/api/stats` | Dashboard stats |

### 6.1 List Topics

```http
GET /api/topics?status=pending&min_score=50&source=hn&days=7

Response:
{
  "success": true,
  "data": {
    "topics": [{
      "id": 1,
      "topic_text": "Cursor IDE 0.45 multi-file editing",
      "source": "hn",
      "source_url": "https://...",
      "engagement": 156,
      "total_score": 85.5,
      "matched_keywords": ["cursor", "ai coding"],
      "topic_type": "PRODUCT_LAUNCH",
      "status": "pending"
    }],
    "pagination": {"page": 1, "total": 45},
    "summary": {"pending": 45, "approved": 128, "rejected": 33}
  }
}
```

### 6.2 Export for DR Agent

```http
GET /api/export?status=approved&limit=20

Response:
{
  "success": true,
  "data": {
    "topics": [{
      "topic_text": "Cursor IDE 0.45 multi-file editing",
      "source": "hn",
      "source_url": "https://...",
      "topic_type": "PRODUCT_LAUNCH",
      "matched_keywords": ["cursor", "ai coding"],
      "suggestions": {
        "title": "Cursor 0.45: Multi-File Editing Revolution",
        "keywords": ["cursor 0.45", "cursor multi-file"],
        "angle": "Compare with Windsurf and Copilot"
      }
    }],
    "count": 20,
    "exported_at": "2026-01-09T12:00:00Z"
  }
}
```

---

## 7. Frontend UI Design

### 7.1 Design Requirements

Using **frontend-design skill** for Observatory Theme:
- Dark space aesthetic (bg: #0d1117)
- Accent colors: Cyan (#56d4dd), Orange (#f0883e), Purple (#a78bfa)
- Glass morphism panels with subtle glow
- Smooth micro-interactions
- Professional data visualization

### 7.2 Main Dashboard

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│  Topic Filter Agent                                        [Collect Now] [Export]│
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                  │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐ ┌──────────────┐           │
│  │   Pending    │ │   Approved   │ │   Rejected   │ │   Today      │           │
│  │      45      │ │     156      │ │      33      │ │   +42 new    │           │
│  └──────────────┘ └──────────────┘ └──────────────┘ └──────────────┘           │
│                                                                                  │
│  Filters: [Source ▼] [Score ≥50 ▼] [Type ▼] [7 days ▼]           [Search...]   │
│                                                                                  │
│  ┌─────────────────────────────────────────────────────────────────────────────┐│
│  │ □ │Score│ Topic                              │Source│Type      │Age │Action ││
│  ├───┼─────┼────────────────────────────────────┼──────┼──────────┼────┼───────┤│
│  │ □ │ 85  │ Cursor IDE 0.45 multi-file editing │  HN  │PRODUCT   │ 2h │ ✓ ✗   ││
│  │   │     │ [cursor] [ai coding]               │      │          │    │       ││
│  ├───┼─────┼────────────────────────────────────┼──────┼──────────┼────┼───────┤│
│  │ □ │ 78  │ Claude 4 Opus benchmark results    │Reddit│AI_MODEL  │ 5h │ ✓ ✗   ││
│  │   │     │ [claude] [benchmark]               │      │          │    │       ││
│  └─────────────────────────────────────────────────────────────────────────────┘│
│                                                                                  │
│  [Select All]  [Approve (3)]  [Reject]                   Page 1/3  [<] [>]      │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### 7.3 Topic Detail Modal

- Score breakdown with visual bars
- Source info with link
- LLM reasoning in Chinese
- AI suggestions for DR Agent
- Approve/Reject buttons

### 7.4 Color System

| Element | Condition | Color |
|---------|-----------|-------|
| Score >= 80 | High | Green #3fb950 |
| Score 60-79 | Medium | Cyan #56d4dd |
| Score 40-59 | Low | Orange #f0883e |
| Score < 40 | Poor | Red #f85149 |

---

## 8. Project Structure

```
TopicFilterAgent/
├── PRD.md                      # This document
├── README.md                   # Setup guide
├── requirements.txt
├── .env.example
├── run.py                      # Entry point
│
├── app/
│   ├── __init__.py             # Flask factory
│   ├── config.py               # Config
│   ├── extensions.py           # Flask extensions
│   │
│   ├── models/
│   │   └── topic.py            # FilteredTopic
│   │
│   ├── api/
│   │   └── topics.py           # API routes
│   │
│   ├── core/
│   │   ├── collector.py        # Orchestrator
│   │   ├── matcher.py          # LLM matching
│   │   ├── scorer.py           # Scoring
│   │   ├── keywords.py         # MGX keywords config
│   │   └── crawlers/
│   │       ├── hn.py
│   │       ├── reddit.py
│   │       ├── github.py
│   │       ├── devto.py
│   │       └── blog.py
│   │
│   └── static/
│       └── index.html          # SPA frontend
│
└── tests/
```

---

## 9. Implementation Plan

### Phase 1: Core MVP (5 days)

| Day | Tasks |
|-----|-------|
| 1 | Project setup, models, HN + Blog crawlers |
| 2 | Keyword matching, scoring algorithm |
| 3 | API endpoints (CRUD) |
| 4 | Frontend: Topic list with filters |
| 5 | Frontend: Batch review, export |

**Deliverables:**
- Collect from HN + 3 blogs
- LLM filtering
- Web UI for review
- JSON export

### Phase 2: Enhanced Sources (3 days)

| Day | Tasks |
|-----|-------|
| 6 | Reddit + Dev.to + GitHub crawlers |
| 7 | Topic detail modal, stats dashboard |
| 8 | AI suggestions, polish UI |

**Deliverables:**
- 6 data sources
- Statistics dashboard
- AI-generated suggestions

### Phase 3: Production (2 days)

| Day | Tasks |
|-----|-------|
| 9 | Celery scheduled collection |
| 10 | Error handling, documentation |

---

## 10. Tech Stack

| Component | Technology |
|-----------|------------|
| Backend | Flask 3.x |
| Database | SQLite (dev) / PostgreSQL (prod) |
| LLM | OpenAI GPT-4o |
| Frontend | Vanilla JS + Observatory Theme |
| Task Queue | Celery + Redis (Phase 3) |

---

## 11. Environment Variables

```bash
# Flask
FLASK_ENV=development
SECRET_KEY=xxx

# LLM
OPENAI_API_KEY=sk-xxx
OPENAI_BASE_URL=https://newapi.deepwisdom.ai/v1
OPENAI_MODEL=gpt-4o

# Proxy (China)
HTTP_PROXY=http://172.21.224.1:7897
HTTPS_PROXY=http://172.21.224.1:7897

# Settings
TOPIC_MIN_SCORE=50
TOPIC_FRESHNESS_HOURS=72
```

---

## 12. Success Metrics

| Metric | Target |
|--------|--------|
| Collection time | < 2 min/run |
| Human review time | < 10 min/day |
| Match accuracy | > 80% |
| Approval rate | > 70% |
| Export volume | 20+ topics/day |

---

*Ready for implementation. Start with Phase 1.*
