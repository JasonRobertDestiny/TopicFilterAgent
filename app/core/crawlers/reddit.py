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

    # VIBE_BUSINESS subreddits - bypass filtering, auto-classify as VIBE_BUSINESS
    VIBE_BUSINESS_SUBREDDITS = [
        # Vibe coding communities (auto-classify as VIBE_BUSINESS)
        "vibecoding",           # Main vibe coding community (124k members)
        "cursor",               # Cursor IDE community
        "VibeCodeDevs",         # Vibe coding developers (15k members)

        # Core indie/solopreneur communities
        "SideProject",          # Side projects, indie makers
        "Entrepreneur",         # Entrepreneurship, startups
        "startups",             # Startup news and discussions
        "SaaS",                 # SaaS products and business
        "indiehackers",         # Indie hackers community
        "nocode",               # No-code tools and businesses

        # Additional creator/business communities
        "smallbusiness",        # Small business owners
        "ecommerce",            # E-commerce entrepreneurs
        "growthhacking",        # Growth strategies
        "digitalnomad",         # Remote work, location independence
        "freelance",            # Freelancers and consultants
        "slavelabour",          # Gig economy, small tasks
        "juststart",            # Affiliate marketing, niche sites
        "EntrepreneurRideAlong",  # Entrepreneurship journey
        "SAAS_Sales",           # SaaS sales and marketing
        "microsaas",            # Micro-SaaS products
        "buildinpublic",        # Build in public movement
    ]

    # Direct search queries - results bypass relevance filtering
    SEARCH_QUERIES = [
        # Vibe coding + business intersection
        "vibe coding",
        "vibe business",
        "vibe economy",
        "built with cursor",
        "built with lovable",
        "built with claude",
        "shipped my saas",
        "launched my app",
        # Solopreneur + AI
        "solopreneur ai",
        "one person startup",
        "ai built startup",
    ]

    USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"

    @property
    def source_name(self) -> str:
        return "reddit"

    async def collect(self, limit: int = 25) -> list[RawTopic]:
        """Collect hot posts from configured subreddits."""
        topics = []
        headers = {"User-Agent": self.USER_AGENT}

        # Collect from regular subreddits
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
                        source_url=f"https://www.reddit.com{p['permalink']}",
                        engagement=p.get("score", 0),
                        comments=p.get("num_comments", 0),
                        published_at=datetime.fromtimestamp(p.get("created_utc", 0))
                    ))

            except Exception as e:
                print(f"Reddit crawler error for r/{subreddit}: {e}")
                continue

        # Collect from VIBE_BUSINESS subreddits (tagged for bypass filtering)
        for subreddit in self.VIBE_BUSINESS_SUBREDDITS:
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
                        source=f"reddit:vibe:{subreddit}",  # Tagged for bypass
                        source_url=f"https://www.reddit.com{p['permalink']}",
                        engagement=p.get("score", 0),
                        comments=p.get("num_comments", 0),
                        published_at=datetime.fromtimestamp(p.get("created_utc", 0))
                    ))

            except Exception as e:
                print(f"Reddit crawler error for r/{subreddit}: {e}")
                continue

        return topics

    async def search(self, query: str, limit: int = 50) -> list[RawTopic]:
        """Search Reddit for specific query. Results tagged for direct inclusion."""
        topics = []
        headers = {"User-Agent": self.USER_AGENT}

        try:
            # Use old.reddit.com (www.reddit.com search is blocked)
            url = "https://old.reddit.com/search.json"
            params = {"q": query, "limit": limit, "sort": "relevance", "t": "year"}
            data = await self.fetch_json(url, headers=headers, params=params)

            for post in data.get("data", {}).get("children", []):
                p = post.get("data", {})
                if not p.get("title"):
                    continue

                topics.append(RawTopic(
                    source_id=f"reddit_{p['id']}",
                    topic_text=p["title"],
                    source="reddit:search",  # Tag as search result for bypass
                    source_url=f"https://www.reddit.com{p['permalink']}",
                    engagement=p.get("score", 0),
                    comments=p.get("num_comments", 0),
                    published_at=datetime.fromtimestamp(p.get("created_utc", 0))
                ))

        except Exception as e:
            print(f"Reddit search error for '{query}': {e}")

        return topics

    async def collect_with_search(self, limit: int = 25) -> list[RawTopic]:
        """Collect from subreddits AND run search queries."""
        topics = await self.collect(limit=limit)

        # Also run search queries
        for query in self.SEARCH_QUERIES:
            search_results = await self.search(query, limit=30)
            topics.extend(search_results)

        return topics
