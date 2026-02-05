"""Article writer - stateless functions for X/Twitter content generation."""

import asyncio
from typing import Optional

from app.core.llm import get_llm_client


SYSTEM_PROMPT = """你是资深中文科技自媒体作者，为 X/Twitter 撰写技术分析文章。

## 写作风格
- 直接了当，不绕弯子
- 用数据和案例支撑观点
- 敢于表达鲜明立场
- 适度使用技术术语但需简要解释

## 结构建议
1. Hook：开头必须抓人（数据/反常识/痛点）
2. What：这是什么
3. Why：为什么重要
4. Impact：对行业/用户的影响
5. CTA：结尾引发思考或互动

## 格式规则
- 蓝V 账户最多 25000 字符，但建议控制在 500-1500 字符
- 适当使用换行分段，避免文字墙
- hashtag 使用 1-3 个，放在结尾

## 禁止
- 翻译腔（"这是一个..."、"值得注意的是"）
- 废话（"综上所述"、"总而言之"）
- 过多 emoji（技术文章 1-2 个足够）
- 没有立场的中庸表达

直接输出文章，不要任何前缀或解释。"""


async def generate_article(
    topic_text: str,
    source_url: str,
    engagement: int,
    temperature: float = 0.7
) -> str:
    """Generate article for a topic. Returns content string.

    Args:
        topic_text: The topic headline
        source_url: Source URL for reference
        engagement: Engagement count (likes/upvotes)
        temperature: LLM temperature (0.0-1.0)

    Returns:
        Generated article content

    Raises:
        ValueError: If LLM client unavailable
        RuntimeError: If generation fails
    """
    client = get_llm_client()
    if not client:
        raise ValueError("LLM client not configured")

    prompt = f"""话题：{topic_text}
来源：{source_url}
热度：{engagement:,} 互动

为 X/Twitter 写一篇技术分析文章。"""

    response = await client.chat(
        prompt=prompt,
        system_prompt=SYSTEM_PROMPT,
        temperature=temperature,
        max_tokens=2000
    )

    if not response:
        raise RuntimeError("LLM returned empty response")

    return _post_process(response)


async def iterate_article(
    previous_content: str,
    feedback: str,
    temperature: float = 0.5
) -> str:
    """Iterate on article based on feedback. Returns new content.

    Args:
        previous_content: Current article content
        feedback: User's modification request
        temperature: LLM temperature (lower = more focused)

    Returns:
        Updated article content

    Raises:
        ValueError: If LLM client unavailable or invalid input
        RuntimeError: If generation fails
    """
    client = get_llm_client()
    if not client:
        raise ValueError("LLM client not configured")

    if not previous_content:
        raise ValueError("previous_content is required")
    if not feedback or not feedback.strip():
        raise ValueError("feedback is required")

    prompt = f"""原文：
{previous_content}

修改意见：{feedback}

根据修改意见重写文章。直接输出修改后的完整文章，不要解释改了什么。"""

    response = await client.chat(
        prompt=prompt,
        system_prompt=SYSTEM_PROMPT,
        temperature=temperature,
        max_tokens=2000
    )

    if not response:
        raise RuntimeError("LLM returned empty response")

    return _post_process(response)


def _post_process(content: str) -> str:
    """Post-process LLM output: ensure Chinese-English spacing."""
    import re
    # Add space between Chinese and English/numbers
    content = re.sub(r'([\u4e00-\u9fff])([A-Za-z0-9])', r'\1 \2', content)
    content = re.sub(r'([A-Za-z0-9])([\u4e00-\u9fff])', r'\1 \2', content)
    return content.strip()


def generate_article_sync(
    topic_text: str,
    source_url: str,
    engagement: int,
    temperature: float = 0.7
) -> str:
    """Synchronous wrapper for generate_article."""
    return asyncio.run(generate_article(topic_text, source_url, engagement, temperature))


def iterate_article_sync(
    previous_content: str,
    feedback: str,
    temperature: float = 0.5
) -> str:
    """Synchronous wrapper for iterate_article."""
    return asyncio.run(iterate_article(previous_content, feedback, temperature))
