# DeepResearch Benchmark 文档

基于 Topic Filter Agent 生成的话题，使用 DeepResearch 产出 SEO 调研文章的标准化工作流程。

---

## 1. 话题筛选标准

### 1.1 优先级矩阵

| 优先级 | 类型 | 分数阈值 | 来源 | 适合产出 |
|--------|------|----------|------|----------|
| P0 | VIBE_CODING + AI工具 | ≥60 | reddit:vibe:*, hn | 技术教程、工具对比 |
| P1 | VIBE_BUSINESS + SaaS | ≥70 | reddit:vibe:SaaS, indiehackers | 创业洞察、增长策略 |
| P2 | AI_MODEL_RELEASE | ≥65 | hn, reddit | 模型评测、使用指南 |
| P3 | PRODUCT_LAUNCH | ≥60 | producthunt:vibe | 产品分析、市场定位 |

### 1.2 筛选命令

```bash
# VIBE_CODING 高分话题
curl "http://localhost:5001/api/topic-agent/topics?type=VIBE_CODING&min_score=50&sort_by=score&per_page=20"

# VIBE_BUSINESS 高分话题
curl "http://localhost:5001/api/topic-agent/topics?type=VIBE_BUSINESS&min_score=65&sort_by=score&per_page=30"

# AI 模型发布
curl "http://localhost:5001/api/topic-agent/topics?type=AI_MODEL_RELEASE&min_score=60&sort_by=score"

# 导出 Markdown 格式
curl "http://localhost:5001/api/topic-agent/export?type=VIBE_BUSINESS&format=markdown&min_score=70&limit=20" -o vibe_business_topics.md
```

---

## 2. DeepResearch Prompt 模板

### 2.1 VIBE_BUSINESS 类 - 创业/SaaS 洞察

```
你是一位专注于独立开发者和SaaS创业的深度分析师。请针对以下话题进行深度调研：

**话题**: {topic_text}
**来源**: {source_url}
**社区讨论热度**: {engagement} 互动 / {comments} 评论

---

## 调研要求

### 1. 核心问题拆解
- 这个话题反映了什么市场痛点或机会？
- 目标受众是谁？他们的核心诉求是什么？

### 2. 市场调研
- 当前市场上有哪些类似解决方案？
- 成功案例分析（列出 2-3 个相关产品/公司）
- 市场规模和增长趋势

### 3. 实操建议
- 如果要基于这个话题创业/开发产品，具体怎么做？
- MVP 功能清单建议
- 推荐的技术栈和工具

### 4. 风险评估
- 主要竞争风险
- 技术实现难点
- 市场进入壁垒

### 5. SEO 关键词建议
- 主关键词 (1-2个)
- 长尾关键词 (3-5个)
- 相关搜索意图

---

## 输出格式

请以结构化的深度报告形式输出，包含数据支撑和具体案例。总字数 2000-3000 字。
```

### 2.2 VIBE_CODING 类 - 技术教程/工具评测

```
你是一位资深技术博主，擅长将复杂的AI/开发工具知识转化为实用教程。请针对以下话题进行深度调研：

**话题**: {topic_text}
**来源**: {source_url}
**讨论热度**: {engagement} 互动 / {comments} 评论

---

## 调研要求

### 1. 技术背景
- 这个话题涉及什么技术/工具/概念？
- 为什么现在这个话题受关注？行业背景是什么？

### 2. 核心内容
- 技术原理简述（用非技术人员也能理解的方式）
- 与现有方案的对比（如有）
- 实际应用场景

### 3. 实操指南
- 快速上手教程（步骤清晰）
- 常见问题和解决方案
- 最佳实践建议

### 4. 工具生态
- 相关工具推荐
- 学习资源推荐
- 社区和文档链接

### 5. SEO 优化
- 推荐文章标题 (3个备选)
- 目标关键词
- Meta Description

---

## 输出格式

请以技术博客文章形式输出，语言简洁专业，包含代码示例（如适用）。总字数 1500-2500 字。
```

### 2.3 AI_MODEL_RELEASE 类 - 模型评测

```
你是一位AI模型评测专家。请针对以下模型/技术发布进行深度调研：

**话题**: {topic_text}
**来源**: {source_url}
**社区反响**: {engagement} 互动 / {comments} 评论

---

## 调研要求

### 1. 发布概述
- 发布方是谁？发布时间？
- 核心改进/新特性
- 官方宣称的性能指标

### 2. 技术分析
- 架构变化（如有公开信息）
- 与前代/竞品的对比
- 基准测试结果

### 3. 实际体验
- 适用场景
- 定价和可用性
- API/SDK 使用方式

### 4. 行业影响
- 对开发者的意义
- 对现有产品/工作流的影响
- 未来趋势预测

### 5. SEO 建议
- 推荐标题
- 关键词策略

---

## 输出格式

以专业评测报告形式输出，数据和观点并重。总字数 2000-3000 字。
```

---

## 3. Benchmark 候选话题 (2026-01-25)

以下是当前系统中适合用于 DR 调研的高质量话题：

### 3.1 VIBE_BUSINESS 类

| # | 分数 | 话题 | 来源 | 互动/评论 |
|---|------|------|------|-----------|
| 1 | 91 | How I grew my SaaS to 50k+ ARR in a few months | reddit:vibe:SaaS | 68/23 |
| 2 | 87 | Why EU Founders Are Moving From Stripe And What They're Using Instead | reddit:vibe:SaaS | 62/57 |
| 3 | 86 | Status Check: What is everyone building right now? | reddit:vibe:SideProject | 18/80 |
| 4 | 83 | How do I get AI to mention my brand? (AEO/GEO for businesses) | reddit:vibe:Entrepreneur | 38/30 |
| 5 | 83 | For founders who got their first 10+ customers: most time-effective strategy | reddit:vibe:SaaS | 19/45 |
| 6 | 82 | AI killed critical thinking - prove me wrong | reddit:vibe:SaaS | 11/58 |
| 7 | 80 | I've sent 45,000+ cold DMs - what actually works | reddit:vibe:buildinpublic | 24/24 |
| 8 | 78 | How do you market a SaaS MVP without sounding spammy? | reddit:vibe:SaaS | 9/17 |

### 3.2 VIBE_CODING 类

| # | 分数 | 话题 | 来源 | 互动/评论 |
|---|------|------|------|-----------|
| 1 | 64 | SAAS is now ultra saturated, due to vibe coding | reddit:webdev | 7/3 |
| 2 | 52 | vibeCodingSinceForever | reddit:search | 4898/78 |

### 3.3 推荐调研主题 (5-10篇)

基于话题质量和 SEO 价值，推荐以下调研主题：

**第一批 (高优先级):**

1. **SaaS 增长策略** - "How I grew my SaaS to 50k+ ARR"
   - 角度: 独立开发者 SaaS 增长实战指南
   - 关键词: SaaS growth, indie hacker, ARR

2. **欧洲创业支付方案** - "Why EU Founders Are Moving From Stripe"
   - 角度: 2026 欧洲 SaaS 支付解决方案对比
   - 关键词: Stripe alternatives, EU payment, SaaS billing

3. **AI SEO (AEO/GEO)** - "How do I get AI to mention my brand"
   - 角度: AI 时代的品牌曝光策略
   - 关键词: AI SEO, AEO, generative engine optimization

4. **冷启动获客** - "45,000+ cold DMs - what actually works"
   - 角度: 2026 冷启动获客实战手册
   - 关键词: cold outreach, customer acquisition, DM strategy

5. **Vibe Coding 影响** - "SaaS is ultra saturated due to vibe coding"
   - 角度: AI 编程对 SaaS 市场的冲击
   - 关键词: vibe coding, AI programming, SaaS competition

**第二批 (可选):**

6. **SaaS MVP 营销** - "Market MVP without sounding spammy"
7. **AI 与批判性思维** - "AI killed critical thinking"
8. **早期客户获取** - "First 10+ customers strategy"

---

## 4. 工作流程

### Step 1: 筛选话题
```bash
# 获取今日高分话题
curl "http://localhost:5001/api/topic-agent/topics?min_score=70&days=3&sort_by=score&per_page=20"
```

### Step 2: 选择话题并填充 Prompt
1. 从列表中选择目标话题
2. 复制对应类型的 Prompt 模板
3. 填充变量: `{topic_text}`, `{source_url}`, `{engagement}`, `{comments}`

### Step 3: 执行 DeepResearch
1. 打开 DeepResearch (Gemini/ChatGPT/Claude)
2. 粘贴填充好的 Prompt
3. 等待生成调研报告

### Step 4: 质量评估

| 评估维度 | 权重 | 评分标准 |
|----------|------|----------|
| 信息准确性 | 30% | 数据来源可靠，无明显错误 |
| 内容深度 | 25% | 有独特洞察，非泛泛而谈 |
| 实操价值 | 25% | 读者能直接应用 |
| SEO 适配 | 20% | 关键词自然融入，结构清晰 |

**评分等级:**
- A (≥85): 可直接发布
- B (70-84): 需小修改
- C (60-69): 需大幅修改
- D (<60): 重新生成

### Step 5: 标记话题状态
```bash
# 话题调研完成后标记为 approved
curl -X POST http://localhost:5001/api/topic-agent/topics/review \
  -H "Content-Type: application/json" \
  -d '{"topic_ids": [730], "action": "approve", "reviewer": "jason"}'
```

---

## 5. 快速复制区

### Prompt 1: SaaS 增长策略

```
你是一位专注于独立开发者和SaaS创业的深度分析师。请针对以下话题进行深度调研：

**话题**: How I grew my SaaS to 50k+ ARR in a few months
**来源**: https://www.reddit.com/r/SaaS/comments/1qhk7mz/how_i_grew_my_saas_to_50k_arr_in_a_few_months/
**社区讨论热度**: 68 互动 / 23 评论

---

## 调研要求

### 1. 核心问题拆解
- 这个话题反映了什么市场痛点或机会？
- 目标受众是谁？他们的核心诉求是什么？

### 2. 市场调研
- 当前市场上有哪些类似解决方案？
- 成功案例分析（列出 2-3 个相关产品/公司）
- 市场规模和增长趋势

### 3. 实操建议
- 如果要复制这个增长路径，具体怎么做？
- 关键里程碑和执行清单
- 推荐的工具和资源

### 4. 风险评估
- 主要竞争风险
- 可复制性分析
- 常见失败原因

### 5. SEO 关键词建议
- 主关键词 (1-2个)
- 长尾关键词 (3-5个)
- 相关搜索意图

---

请以结构化的深度报告形式输出，包含数据支撑和具体案例。总字数 2000-3000 字。
```

### Prompt 2: EU 支付方案对比

```
你是一位专注于独立开发者和SaaS创业的深度分析师。请针对以下话题进行深度调研：

**话题**: Why EU Founders Are Moving From Stripe And What They're Using Instead
**来源**: https://www.reddit.com/r/SaaS/comments/1qh7c9x/why_eu_founders_are_moving_from_stripe_and_what/
**社区讨论热度**: 62 互动 / 57 评论

---

## 调研要求

### 1. 核心问题拆解
- 欧洲创业者为什么要离开 Stripe？
- 主要痛点是什么（费用、合规、功能）？

### 2. 替代方案对比
- 列出主要替代方案 (Paddle, Lemon Squeezy, Gumroad, etc.)
- 功能对比表格
- 费率对比

### 3. 决策框架
- 什么情况下应该选择哪个方案？
- 迁移成本和注意事项
- EU VAT/税务合规建议

### 4. 案例分析
- 成功迁移的案例
- 踩坑经验

### 5. SEO 关键词建议
- 目标关键词
- 文章标题建议

---

请以结构化的深度报告形式输出。总字数 2000-3000 字。
```

### Prompt 3: AI SEO (AEO/GEO)

```
你是一位专注于独立开发者和SaaS创业的深度分析师。请针对以下话题进行深度调研：

**话题**: How do I get AI to mention my brand? In other words, what actually works to improve AEO/GEO for businesses?
**来源**: https://www.reddit.com/r/Entrepreneur/comments/1qh19oy/how_do_i_get_ai_to_mention_by_brand_in_other/
**社区讨论热度**: 38 互动 / 30 评论

---

## 调研要求

### 1. 概念解释
- 什么是 AEO (Answer Engine Optimization)?
- 什么是 GEO (Generative Engine Optimization)?
- 与传统 SEO 的区别

### 2. 实操策略
- 如何让 ChatGPT/Claude/Gemini 推荐你的品牌？
- 具体的内容策略
- 技术实现方式

### 3. 案例分析
- 成功案例（品牌被 AI 推荐）
- 失败案例和教训

### 4. 工具和资源
- 监测工具
- 内容优化工具
- 学习资源

### 5. 未来趋势
- AI 搜索的发展方向
- 品牌应该如何准备

---

请以结构化的深度报告形式输出。总字数 2000-3000 字。
```

### Prompt 4: 冷启动获客

```
你是一位专注于独立开发者和SaaS创业的深度分析师。请针对以下话题进行深度调研：

**话题**: I've sent 45,000+ cold DMs across Reddit, Twitter, and Instagram. Here's what actually works (and what gets you banned).
**来源**: https://www.reddit.com/r/buildinpublic/comments/1qh8877/ive_sent_45000_cold_dms_across_reddit_twitter_and/
**社区讨论热度**: 24 互动 / 24 评论

---

## 调研要求

### 1. 数据分析
- 45,000 DM 的转化数据拆解
- 各平台效果对比
- 最佳发送时间和频率

### 2. 实操策略
- 有效的 DM 模板
- 个性化技巧
- 避免被封的策略

### 3. 平台规则
- Reddit/Twitter/Instagram DM 规则
- 什么行为会导致封号
- 如何申诉

### 4. 替代方案
- 除了 cold DM 还有什么获客方式？
- 内容营销 vs 冷启动
- 社区参与策略

### 5. ROI 分析
- 时间成本 vs 收益
- 适合什么阶段的产品
- 自动化工具推荐

---

请以结构化的深度报告形式输出。总字数 2000-3000 字。
```

### Prompt 5: Vibe Coding 市场影响

```
你是一位资深技术博主，擅长将复杂的AI/开发工具知识转化为实用教程。请针对以下话题进行深度调研：

**话题**: SAAS is now ultra saturated, due to vibe coding
**来源**: https://reddit.com/r/webdev/comments/1qgx9mt/saas_is_now_ultra_saturated_due_to_vibe_coding/
**讨论热度**: 7 互动 / 3 评论

---

## 调研要求

### 1. 概念定义
- 什么是 Vibe Coding？
- 代表工具有哪些 (Cursor, Bolt, Lovable, etc.)?
- 与传统编程的区别

### 2. 市场影响
- SaaS 市场饱和度分析
- 独立开发者的机会与威胁
- 哪些品类受影响最大？

### 3. 应对策略
- 如何在 vibe coding 时代脱颖而出？
- 差异化竞争策略
- 技术护城河还有效吗？

### 4. 未来预测
- Vibe coding 的发展趋势
- 对程序员职业的影响
- 新的机会在哪里？

### 5. SEO 优化
- 推荐文章标题 (3个备选)
- 目标关键词
- Meta Description

---

请以技术博客文章形式输出。总字数 1500-2500 字。
```

---

## 6. 输出管理

调研完成后的文章存储位置：

```
exports/
├── dr_articles/
│   ├── 2026-01-25_saas_growth_50k_arr.md
│   ├── 2026-01-25_eu_stripe_alternatives.md
│   ├── 2026-01-25_ai_seo_aeo_geo.md
│   ├── 2026-01-25_cold_dm_strategy.md
│   └── 2026-01-25_vibe_coding_market.md
└── benchmarks/
    └── dr_quality_scores.csv
```

质量评分记录格式：
```csv
date,topic_id,topic,score,accuracy,depth,actionable,seo,notes
2026-01-25,730,SaaS 50k ARR,85,90,80,85,85,数据详实
```

---

## 更新日志

- 2026-01-25: 初始版本，包含 5 个 ready-to-use prompts
