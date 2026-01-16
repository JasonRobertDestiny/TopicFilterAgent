"""Reddit crawler using public JSON API."""

from datetime import datetime

from app.core.crawlers.base import BaseCrawler, RawTopic


class RedditCrawler(BaseCrawler):
    """Reddit crawler - Public JSON API, no auth for basic access."""

    # Comprehensive AI/ML/Dev subreddits ranked by signal quality
    SUBREDDITS = [
        # Tier 1: High-signal AI communities
        "LocalLLaMA",           # LLM enthusiasts, model releases, fine-tuning
        "MachineLearning",      # Academic ML, research papers
        "artificial",           # General AI news and discussion
        "OpenAI",               # OpenAI product updates, ChatGPT
        "ClaudeAI",             # Anthropic/Claude discussions
        "ChatGPT",              # ChatGPT tips, use cases
        "ChatGPTCoding",        # AI coding assistance

        # Tier 2: Developer tools and agents
        "singularity",          # AGI, future tech
        "StableDiffusion",      # Image generation, ComfyUI
        "Oobabooga",            # Text generation WebUI
        "AutoGPT",              # AI agents, automation

        # Tier 3: Programming and tools
        "programming",          # General programming
        "ExperiencedDevs",      # Senior dev discussions
        "webdev",               # Web development
        "learnprogramming",     # Beginner tutorials (how-to content)
    ]
    USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"

    @property
    def source_name(self) -> str:
        return "reddit"

    async def collect(self, limit: int = 25) -> list[RawTopic]:
        """Collect hot posts from configured subreddits."""
        topics = []
        headers = {"User-Agent": self.USER_AGENT}

        for subreddit in self.SUBREDDITS:
            try:
                url = f"https://www.reddit.com/r/{subreddit}/hot.json"
                data = await self.fetch_json(url, headers=headers, params={"limit": limit})

                for post in data.get("data", {}).get("children", []):
                    p = post.get("data", {})
                    if not p.get("title"):
                        continue

                    topics.append(RawTopic(
                        source_id=f"reddit_{p['id']}",
                        topic_text=p["title"],
                        source="reddit",
                        source_url=f"https://reddit.com{p['permalink']}",
                        engagement=p.get("score", 0),
                        comments=p.get("num_comments", 0),
                        published_at=datetime.fromtimestamp(p.get("created_utc", 0))
                    ))

            except Exception as e:
                print(f"Reddit crawler error for r/{subreddit}: {e}")
                continue

        return topics
