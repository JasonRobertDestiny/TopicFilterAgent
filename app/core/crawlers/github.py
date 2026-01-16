"""GitHub Trending crawler using official GitHub Search API."""

from datetime import datetime, timedelta, timezone

from app.core.crawlers.base import BaseCrawler, RawTopic


class GitHubCrawler(BaseCrawler):
    """GitHub Trending crawler - Uses official GitHub Search API."""

    # AI/ML related search queries for trending repos
    SEARCH_QUERIES = [
        "topic:llm stars:>50",
        "topic:ai-agents stars:>50",
        "topic:machine-learning stars:>100",
    ]

    @property
    def source_name(self) -> str:
        return "github"

    async def collect(self, limit: int = 30) -> list[RawTopic]:
        """Collect trending repositories from GitHub using Search API."""
        topics = []
        seen_repos = set()

        # Get repos pushed in last 7 days
        date_cutoff = (datetime.now(timezone.utc) - timedelta(days=7)).strftime("%Y-%m-%d")
        headers = {"Accept": "application/vnd.github+json"}

        for query in self.SEARCH_QUERIES:
            if len(topics) >= limit:
                break

            try:
                full_query = f"{query} pushed:>{date_cutoff}"
                url = "https://api.github.com/search/repositories"
                params = {
                    "q": full_query,
                    "sort": "stars",
                    "order": "desc",
                    "per_page": min(limit, 30),
                }

                data = await self.fetch_json(url, headers=headers, params=params)

                for repo in data.get("items", []):
                    full_name = repo.get("full_name", "")
                    if not full_name or full_name in seen_repos:
                        continue
                    seen_repos.add(full_name)

                    name = repo.get("name", "")
                    description = repo.get("description", "") or ""

                    topics.append(RawTopic(
                        source_id=f"gh_{full_name.replace('/', '_')}",
                        topic_text=f"{name}: {description}".strip(),
                        source="github",
                        source_url=repo.get("html_url", f"https://github.com/{full_name}"),
                        engagement=repo.get("stargazers_count", 0),
                        comments=repo.get("forks_count", 0),
                        published_at=datetime.now(timezone.utc),
                    ))

                    if len(topics) >= limit:
                        break

            except Exception as e:
                print(f"GitHub crawler error for query '{query}': {e}")
                continue

        return topics
