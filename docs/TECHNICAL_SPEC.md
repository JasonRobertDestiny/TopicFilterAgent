# Topic Filter Agent 技术文档

## 1. 项目概述

### 1.1 定位
Topic Filter Agent 是 MGX (MetaGPT X) SEO 内容生产流水线的第一环节，负责从多个外部信息源采集热门话题，通过关键词匹配和评分系统筛选出与 MGX 产品相关的高价值内容线索。

### 1.2 核心功能

- **多源采集**: 从 HN、Reddit、GitHub、Dev.to、博客等 7 个信息源并发抓取
- **智能匹配**: 基于 5 类加权关键词系统进行相关性判断
- **评分排序**: 综合相关性、热度、时效性计算 ROI 得分
- **人工审核**: 支持批量审批/拒绝，导出给下游 DR Agent

### 1.3 技术栈
```
Backend:   Flask 3.x + SQLAlchemy + Flask-Migrate
Frontend:  Vanilla JS SPA (无框架依赖)
Database:  SQLite (开发) / PostgreSQL (生产)
Async:     asyncio + httpx (并发爬虫)
LLM:       OpenAI API (可选语义匹配)
```

---

## 2. 系统架构

### 2.1 数据流

```
┌─────────────────────────────────────────────────────────────────┐
│                        External Sources                          │
├──────────┬──────────┬──────────┬──────────┬──────────┬──────────┤
│ HN API   │ Reddit   │ GitHub   │ Dev.to   │ RSS Blogs│ G.Trends │
└────┬─────┴────┬─────┴────┬─────┴────┬─────┴────┬─────┴────┬─────┘
     │          │          │          │          │          │
     └──────────┴──────────┴────┬─────┴──────────┴──────────┘
                                │
                    ┌───────────▼───────────┐
                    │   TopicCollector      │
                    │   (并发采集协调器)      │
                    └───────────┬───────────┘
                                │ RawTopic[]
                    ┌───────────▼───────────┐
                    │   TopicMatcher        │
                    │   (关键词匹配引擎)      │
                    └───────────┬───────────┘
                                │ MatchResult
                    ┌───────────▼───────────┐
                    │   TopicScorer         │
                    │   (评分计算器)         │
                    └───────────┬───────────┘
                                │ scores dict
                    ┌───────────▼───────────┐
                    │   SQLite Database     │
                    │   (FilteredTopic)     │
                    └───────────┬───────────┘
                                │
              ┌─────────────────┼─────────────────┐
              │                 │                 │
     ┌────────▼────────┐ ┌──────▼──────┐ ┌───────▼───────┐
     │   Web UI        │ │  JSON API   │ │  CSV Export   │
     │   (审核界面)     │ │  (集成接口)  │ │  (DR Agent)   │
     └─────────────────┘ └─────────────┘ └───────────────┘
```

### 2.2 目录结构

```
TopicFilterAgent/
├── app/
│   ├── __init__.py          # Flask app factory
│   ├── extensions.py        # SQLAlchemy, Migrate 初始化
│   ├── api/
│   │   └── topics.py        # REST API 路由 (6 endpoints)
│   ├── core/
│   │   ├── collector.py     # 采集流水线协调器
│   │   ├── matcher.py       # 关键词匹配引擎
│   │   ├── scorer.py        # 评分算法
│   │   ├── keywords.py      # MGX 关键词体系 (200+词)
│   │   └── crawlers/        # 爬虫模块
│   │       ├── base.py      # BaseCrawler 抽象基类
│   │       ├── hn.py        # Hacker News
│   │       ├── reddit.py    # Reddit (15 subreddits)
│   │       ├── github.py    # GitHub Trending
│   │       ├── devto.py     # Dev.to
│   │       ├── blog.py      # RSS 博客 (14 sources)
│   │       ├── news.py      # NewsAPI
│   │       └── trends.py    # Google Trends
│   ├── models/
│   │   └── topic.py         # FilteredTopic ORM 模型
│   └── static/
│       └── index.html       # SPA 前端 (1700+ 行)
├── migrations/              # Flask-Migrate 数据库迁移
├── run.py                   # 开发服务器入口
├── topic_filter.db          # SQLite 数据库文件
└── .env                     # 环境变量配置
```

---

## 3. 核心组件详解

### 3.1 爬虫系统 (`app/core/crawlers/`)

#### 基类设计
```python
# base.py
@dataclass
class RawTopic:
    source_id: str           # 去重主键 (如 "hn_12345")
    topic_text: str          # 话题标题
    source: str              # 来源标识 (hn/reddit/github/...)
    source_url: str          # 原文链接
    engagement: int          # 互动量 (点赞/星标)
    comments: int            # 评论数
    published_at: datetime   # 发布时间

class BaseCrawler(ABC):
    @abstractmethod
    async def collect(self, limit: int) -> list[RawTopic]: ...

    @property
    @abstractmethod
    def source_name(self) -> str: ...
```

#### 爬虫注册表
```python
# __init__.py
CRAWLER_REGISTRY = {
    # Tier 1: 高信号每日源
    "hn":     {"class": HNCrawler,     "priority": 1, "frequency": "daily"},
    "reddit": {"class": RedditCrawler, "priority": 1, "frequency": "daily"},
    "github": {"class": GitHubCrawler, "priority": 1, "frequency": "daily"},

    # Tier 2: 内容源
    "devto":  {"class": DevToCrawler,  "priority": 2, "frequency": "daily"},
    "blog":   {"class": BlogCrawler,   "priority": 2, "frequency": "daily"},

    # Tier 3: 新闻和趋势
    "news":   {"class": NewsAPICrawler,"priority": 3, "requires": "NEWS_API_KEY"},
    "trends": {"class": TrendsCrawler, "priority": 3, "frequency": "weekly"},
}
```

#### 各爬虫配置

| 爬虫 | API/方法 | 数据源 | 特点 |
|------|---------|--------|------|
| HNCrawler | Firebase API | news.ycombinator.com | 实时 top/new stories |
| RedditCrawler | Reddit JSON API | 15 个 AI/编程 subreddits | hot posts |
| GitHubCrawler | GitHub API | Trending repositories | 星标数、语言分类 |
| DevToCrawler | Dev.to API | 19 个 AI/编程 tags | 最近文章 |
| BlogCrawler | RSS/Atom | 14 个 AI 公司博客 | OpenAI, Anthropic, etc. |
| NewsAPICrawler | NewsAPI.org | 6 个科技媒体 | 需要 API Key |
| TrendsCrawler | pytrends | Google Trends | 热搜词 + 相关查询 |

### 3.2 关键词系统 (`app/core/keywords.py`)

#### 5 类关键词体系

```python
MGX_KEYWORDS = {
    # 1. 核心关键词 (权重 1.0) - 直接产品词
    "core_keywords": {
        "weight": 1.0,
        "keywords": [
            "vibe coding", "vibe coder", "coding agent",
            "multi-agent", "agentic workflow", "ai agent development",
            # ... 36 个关键词
        ]
    },

    # 2. 品牌关键词 (权重 1.0) - MGX 品牌词
    "brand_keywords": {
        "weight": 1.0,
        "keywords": ["MGX", "mgx.dev", "MetaGPT X", "MetaGPT", ...]
    },

    # 3. 趋势关键词 (权重 0.9) - 热门搜索词
    "trending_keywords": {
        "weight": 0.9,
        "model_terms": ["gpt-5", "claude 4", "gemini 3", "deepseek", ...],
        "ai_products": ["cursor", "devin", "copilot", "bolt.new", ...],
        "tool_terms": ["AI PPT maker", "AI code generator", ...],
        "category_terms": ["best ai coding agent", "top 10 ai agents", ...]
    },

    # 4. 长尾模式 (权重 0.8) - 修饰词组合
    "longtail_patterns": {
        "weight": 0.8,
        "question": ["how to", "what is", "which", ...],
        "attribute": ["features", "pricing", "tutorial", ...],
        "action": ["vs", "alternative", "compared to", ...],
        "audience": ["for beginners", "for developers", ...]
    },

    # 5. MGX 相关主题 (权重 0.85) - 技术领域
    "mgx_topics": {
        "weight": 0.85,
        "tech_development": ["hugging face", "fine-tuning", "LoRA", ...],
        "multi_agent_topics": ["CrewAI", "AutoGen", "LangGraph", ...],
        "ai_dev_tools": ["LangChain", "RAG", "MCP", "function calling", ...],
        "ai_building": ["ai website builder", "no-code ai", ...]
    }
}
```

#### 话题类型分类

```python
TOPIC_TYPES = {
    "AI_MODEL_RELEASE":  ["release", "gpt-5", "claude 4", "deepseek", ...],
    "PRODUCT_LAUNCH":    ["launch", "beta", "now available", ...],
    "HOW_TO":            ["how to", "tutorial", "guide", ...],
    "COMPARISON":        ["vs", "versus", "alternative", ...],
    "BENCHMARK":         ["benchmark", "performance", "evaluation", ...],
    "OPEN_SOURCE":       ["open source", "github", "self-hosted", ...],
    "MULTI_AGENT":       ["multi-agent", "agent orchestration", ...],
    "CODING_AGENT":      ["coding agent", "devin", "cursor", "vibe coding", ...]
}
```

### 3.3 评分算法 (`app/core/scorer.py`)

#### 评分公式

```
total_score = relevance * 0.4 + trend * 0.3 + freshness * 0.3
```

#### 各分项计算

| 分项 | 计算方法 | 范围 |
|------|---------|------|
| **relevance** | 来自 matcher，基于关键词命中和类别权重 | 0.0 - 1.0 |
| **trend** | engagement / source_benchmark_p90 | 0.0 - 1.0 (capped) |
| **freshness** | 1 - (hours_since_publish / 72) | 0.0 - 1.0 |

#### 互动量基准 (按来源)

```python
ENGAGEMENT_BENCHMARKS = {
    "hn":     {"p50": 50,  "p90": 200,  "p99": 500},
    "reddit": {"p50": 100, "p90": 500,  "p99": 2000},
    "github": {"p50": 100, "p90": 500,  "p99": 2000},
    "devto":  {"p50": 20,  "p90": 100,  "p99": 300},
    "blog":   {"p50": 10,  "p90": 50,   "p99": 100},
    "news":   {"p50": 10,  "p90": 50,   "p99": 100},
    "trends": {"p50": 50,  "p90": 80,   "p99": 100},
}
```

### 3.4 采集协调器 (`app/core/collector.py`)

```python
class TopicCollector:
    def __init__(self, min_score=50, freshness_hours=72):
        self.matcher = TopicMatcher()
        self.scorer = TopicScorer(freshness_hours=freshness_hours)
        self.min_score = min_score

    async def run_collection(self, sources=None) -> dict:
        """执行完整采集流水线"""
        # 1. 并发采集所有源
        raw_topics = await self.collect_all(sources)

        # 2. 逐条处理
        for raw in raw_topics:
            # 2.1 去重检查
            if FilteredTopic.query.filter_by(source_id=raw.source_id).first():
                continue

            # 2.2 关键词匹配
            match = self.matcher.quick_match(raw.topic_text)
            if not match.is_relevant:
                continue

            # 2.3 评分计算
            scores = self.scorer.calculate_total_score(...)
            if scores["total_score"] < self.min_score:
                continue

            # 2.4 存入数据库
            db.session.add(FilteredTopic(...))
            db.session.commit()
```

---

## 4. API 接口

### 4.1 路由前缀
所有接口统一前缀: `/api/topic-agent/`

### 4.2 接口列表

| 接口 | 方法 | 功能 | 参数 |
|------|------|------|------|
| `/topics` | GET | 话题列表 | status, source, type, min_score, days, sort_by, page, per_page |
| `/topics/<id>` | GET | 话题详情 | - |
| `/topics/review` | POST | 批量审核 | topic_ids[], action (approve/reject) |
| `/collect` | POST | 触发采集 | sources[] (可选) |
| `/export` | GET | 导出话题 | format (json/csv), status |
| `/stats` | GET | 统计数据 | - |

### 4.3 响应格式

```json
// 成功响应
{
    "success": true,
    "data": { ... }
}

// 错误响应
{
    "success": false,
    "error": "Error message"
}
```

### 4.4 典型请求示例

```bash
# 获取待审核话题 (按分数排序)
GET /api/topic-agent/topics?status=pending&sort_by=score&limit=20

# 批量审批
POST /api/topic-agent/topics/review
{"topic_ids": [1, 2, 3], "action": "approve"}

# 导出 CSV 给 DR Agent
GET /api/topic-agent/export?format=csv&status=approved
```

---

## 5. 数据库模型

### 5.1 FilteredTopic 表结构

```python
class FilteredTopic(db.Model):
    __tablename__ = 'filtered_topics'

    # 主键
    id = Column(Integer, primary_key=True)

    # 基础信息
    topic_text = Column(String(500), nullable=False)
    source = Column(String(50), nullable=False)      # hn/reddit/github/...
    source_url = Column(String(1000))
    source_id = Column(String(200), unique=True)     # 去重键

    # 互动指标
    engagement = Column(Integer, default=0)          # 点赞/星标
    comments = Column(Integer, default=0)

    # 评分
    relevance_score = Column(Float, default=0)       # 0-1
    trend_score = Column(Float, default=0)           # 0-1
    freshness_score = Column(Float, default=0)       # 0-1
    total_score = Column(Float, default=0)           # 0-100

    # 匹配结果
    matched_category = Column(String(50))            # core/brand/trending/...
    matched_keywords = Column(JSON)                  # ["keyword1", "keyword2"]
    topic_type = Column(String(50))                  # AI_MODEL_RELEASE/...
    llm_reasoning = Column(Text)                     # 匹配说明

    # 审核状态
    status = Column(String(20), default='pending')   # pending/approved/rejected
    reviewed_at = Column(DateTime)
    reviewed_by = Column(String(100))

    # 下游建议 (可选)
    suggested_title = Column(String(500))
    suggested_keywords = Column(JSON)
    suggested_angle = Column(Text)

    # 时间戳
    published_at = Column(DateTime)                  # 原文发布时间
    collected_at = Column(DateTime)                  # 采集时间
```

### 5.2 索引

```sql
CREATE INDEX ix_filtered_topics_status ON filtered_topics(status);
CREATE INDEX ix_filtered_topics_source ON filtered_topics(source);
CREATE INDEX ix_filtered_topics_total_score ON filtered_topics(total_score);
CREATE UNIQUE INDEX ix_filtered_topics_source_id ON filtered_topics(source_id);
```

---

## 6. 环境配置

### 6.1 必需环境变量 (`.env`)

```bash
# OpenAI API (可选 LLM 匹配)
OPENAI_API_KEY=sk-xxx
OPENAI_BASE_URL=https://newapi.deepwisdom.ai/v1
OPENAI_MODEL=gpt-4o

# 代理配置 (中国网络)
HTTP_PROXY=http://172.21.224.1:7897
HTTPS_PROXY=http://172.21.224.1:7897

# 可选: NewsAPI
NEWS_API_KEY=your_newsapi_key
```

### 6.2 Conda 环境

```bash
# 创建环境
conda create -n topic-filter python=3.11

# 安装依赖
pip install flask flask-sqlalchemy flask-migrate
pip install httpx feedparser pytrends
pip install openai  # 可选
```

---

## 7. 运行指南

### 7.1 开发服务器

```bash
# 激活环境
conda activate topic-filter

# 运行
python run.py
# 或
/home/jason/miniconda3/envs/topic-filter/bin/python run.py

# 服务地址
http://localhost:5000
```

### 7.2 数据库迁移

```bash
# 初始化 (仅首次)
flask db init

# 生成迁移
flask db migrate -m "Add new column"

# 应用迁移
flask db upgrade
```

### 7.3 手动触发采集

```bash
# 采集所有源
curl -X POST http://localhost:5000/api/topic-agent/collect

# 指定特定源
curl -X POST http://localhost:5000/api/topic-agent/collect \
  -H "Content-Type: application/json" \
  -d '{"sources": ["hn", "reddit", "github"]}'
```

---

## 8. 当前运行状态

### 8.1 数据概览 (截至最近采集)

```
总采集话题: 502
匹配通过:   85 (17% 匹配率)
最低分数:   50.8
最高分数:   100.0
平均分数:   67.3
```

### 8.2 来源分布

| 来源 | 数量 | 占比 |
|------|------|------|
| Reddit | 53 | 62% |
| GitHub | 25 | 29% |
| HN | 6 | 7% |
| DevTo | 1 | 1% |

### 8.3 话题类型分布

| 类型 | 数量 | 平均分 |
|------|------|--------|
| AI_MODEL_RELEASE | 10 | 74.2 |
| MULTI_AGENT | 2 | 82.8 |
| COMPARISON | 4 | 59.8 |
| TECH_BENCHMARK | 2 | 67.3 |
| PRODUCT_LAUNCH | 1 | 63.5 |
| 未分类 | 66 | - |

---

## 9. 扩展开发

### 9.1 添加新爬虫

1. 创建 `app/core/crawlers/{source}.py`:
```python
from app.core.crawlers.base import BaseCrawler, RawTopic

class NewCrawler(BaseCrawler):
    @property
    def source_name(self) -> str:
        return "newsource"

    async def collect(self, limit: int = 50) -> list[RawTopic]:
        # 实现采集逻辑
        ...
```

2. 注册到 `app/core/crawlers/__init__.py`:
```python
from app.core.crawlers.newsource import NewCrawler

CRAWLER_REGISTRY["newsource"] = {
    "class": NewCrawler,
    "name": "New Source",
    "priority": 2,
    "frequency": "daily",
}
```

### 9.2 添加新关键词

编辑 `app/core/keywords.py`:
```python
MGX_KEYWORDS["trending_keywords"]["model_terms"].extend([
    "new-model-1", "new-model-2"
])
```

### 9.3 调整评分权重

编辑 `app/core/scorer.py`:
```python
# 修改权重配置
SCORING_WEIGHTS = {
    "relevance": 0.4,  # 相关性权重
    "trend": 0.3,      # 热度权重
    "freshness": 0.3,  # 时效性权重
}
```

---

## 10. 已知限制

1. **Blog/Trends 爬虫延迟**: 部分 RSS 源在中国网络下响应较慢
2. **NewsAPI 需付费**: 免费层有请求限制
3. **无实时推送**: 当前为手动或定时触发采集
4. **单机部署**: 暂无分布式采集支持

---

## 11. 后续规划

- [ ] 添加定时任务 (APScheduler/Celery)
- [ ] LLM 语义匹配增强
- [ ] 话题聚类去重
- [ ] Webhook 通知
- [ ] 多用户权限
