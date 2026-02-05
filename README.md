# Topic Filter Agent

从 10+ 数据源自动采集热门话题，通过关键词匹配和评分算法过滤出与 MGX 相关的高价值内容，支持 LLM 聚类分析，导出供 DR Agent 生成长文。

## 快速开始

```bash
# 创建 conda 环境
conda create -n topic-filter python=3.11 -y
conda activate topic-filter

# 安装依赖
cd TopicFilterAgent
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env  # 编辑填入 API keys

# 启动服务
./start.sh
# 或直接运行
python run.py  # http://localhost:5001
```

## 功能特性

- **多源采集**: HN, Reddit, GitHub, Dev.to, Product Hunt, 竞品博客 (Cursor/Replit/Lovable/Vercel/Supabase)
- **智能匹配**: 正则关键词 + 动态实体提取 (AI 模型/工具/框架)
- **评分算法**: 相关性(40%) + 热度(20%) + 新鲜度(40%)
- **话题聚类**: LLM 驱动的主题聚合，生成写作角度和目标受众分析
- **多格式导出**: JSON / CSV / Markdown / Excel
- **Web UI**: 审核、批量操作、聚类可视化、一键导出

## API 端点

| 方法 | 端点 | 说明 |
|------|------|------|
| GET | `/api/topic-agent/topics` | 话题列表 (支持筛选/分页/排序) |
| GET | `/api/topic-agent/topics/{id}` | 话题详情 |
| POST | `/api/topic-agent/topics/review` | 批量审核 |
| POST | `/api/topic-agent/collect` | 触发采集 |
| POST | `/api/topic-agent/search-collect` | 搜索式采集 (跳过过滤) |
| POST | `/api/topic-agent/cluster` | LLM 话题聚类 |
| GET | `/api/topic-agent/export` | 导出 (format=json/csv/markdown/excel) |
| GET | `/api/topic-agent/stats` | 统计数据 |
| POST | `/api/topic-agent/topics/batch-suggest` | 批量生成 AI 建议 |

## 项目结构

```
TopicFilterAgent/
├── run.py                  # 入口
├── start.sh                # 启动脚本
├── app/
│   ├── __init__.py         # Flask 工厂
│   ├── config.py           # 配置
│   ├── models/topic.py     # FilteredTopic 模型
│   ├── api/topics.py       # API 路由
│   ├── core/
│   │   ├── collector.py    # 采集编排器
│   │   ├── matcher.py      # 关键词匹配
│   │   ├── scorer.py       # 评分算法
│   │   ├── keywords.py     # MGX 关键词库
│   │   ├── clusterer.py    # LLM 话题聚类
│   │   ├── suggester.py    # AI 建议生成
│   │   ├── llm.py          # OpenAI 客户端
│   │   └── crawlers/       # 数据源爬虫
│   └── static/index.html   # SPA 前端
└── scripts/                # 迁移脚本
```

## 环境变量

```bash
# 必需
OPENAI_API_KEY=sk-xxx
OPENAI_BASE_URL=https://newapi.deepwisdom.ai/v1
OPENAI_MODEL=gpt-4o

# 代理 (中国网络)
HTTP_PROXY=http://172.21.224.1:7897
HTTPS_PROXY=http://172.21.224.1:7897

# 可选
PORT=5001
TOPIC_MIN_SCORE=50
TOPIC_FRESHNESS_HOURS=72
NEWS_API_KEY=xxx  # NewsAPI 数据源
```

## 技术栈

- **后端**: Flask 3.x, SQLAlchemy, httpx (async)
- **数据库**: SQLite (开发) / PostgreSQL (生产)
- **LLM**: OpenAI GPT-4o (可配置其他兼容 API)
- **前端**: Vanilla JS SPA
