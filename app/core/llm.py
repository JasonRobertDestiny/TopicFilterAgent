"""LLM client wrapper with async support, retry, and proxy configuration."""

import asyncio
import json
import re
from typing import Any, Optional

from openai import AsyncOpenAI


class LLMClient:
    """Async OpenAI client with retry logic and robust JSON parsing."""

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.openai.com/v1",
        model: str = "gpt-4o",
        http_proxy: Optional[str] = None,
        max_retries: int = 3,
        timeout: float = 60.0,
    ):
        self.model = model
        self.max_retries = max_retries

        # Configure httpx client with proxy if provided
        http_client = None
        if http_proxy:
            import httpx
            http_client = httpx.AsyncClient(
                proxy=http_proxy,
                timeout=httpx.Timeout(timeout),
            )

        self.client = AsyncOpenAI(
            api_key=api_key,
            base_url=base_url,
            http_client=http_client,
            timeout=timeout,
        )

    async def chat(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> str:
        """Send chat request and return response text."""
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        last_error: Optional[Exception] = None
        for attempt in range(self.max_retries):
            try:
                response = await self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
                content = response.choices[0].message.content
                return content.strip() if content else ""

            except Exception as e:
                last_error = e
                if attempt < self.max_retries - 1:
                    # Exponential backoff: 1s, 2s, 4s
                    wait = 2 ** attempt
                    await asyncio.sleep(wait)

        if last_error:
            raise last_error
        raise RuntimeError("LLM request failed with no error")

    async def chat_json(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: int = 4096,
    ) -> dict[str, Any]:
        """Send chat request expecting JSON response with robust parsing."""
        response = await self.chat(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return self._parse_json_response(response)

    def _parse_json_response(self, response: str) -> dict[str, Any]:
        """Parse JSON from LLM response with multiple fallback strategies."""
        if not response:
            return {}

        # Strategy 1: Direct parse
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            pass

        # Strategy 2: Extract from markdown code block
        code_block_pattern = r"```(?:json)?\s*\n?([\s\S]*?)\n?```"
        match = re.search(code_block_pattern, response)
        if match:
            try:
                return json.loads(match.group(1).strip())
            except json.JSONDecodeError:
                pass

        # Strategy 3: Find JSON object in text
        json_pattern = r"\{[\s\S]*\}"
        match = re.search(json_pattern, response)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                pass

        # Strategy 4: Find JSON array in text
        array_pattern = r"\[[\s\S]*\]"
        match = re.search(array_pattern, response)
        if match:
            try:
                return {"items": json.loads(match.group(0))}
            except json.JSONDecodeError:
                pass

        # All strategies failed
        return {"raw_response": response, "parse_error": True}

    async def close(self):
        """Close the client."""
        await self.client.close()


# Singleton instance
_llm_client: Optional[LLMClient] = None


def get_llm_client() -> Optional[LLMClient]:
    """Get or create singleton LLM client from Flask config."""
    global _llm_client

    if _llm_client is not None:
        return _llm_client

    # Import Flask current_app to get config
    try:
        from flask import current_app
        config = current_app.config
    except RuntimeError:
        # Outside app context, try environment variables
        import os
        api_key = os.environ.get('OPENAI_API_KEY')
        if not api_key:
            return None

        _llm_client = LLMClient(
            api_key=api_key,
            base_url=os.environ.get('OPENAI_BASE_URL', 'https://api.openai.com/v1'),
            model=os.environ.get('OPENAI_MODEL', 'gpt-4o'),
            http_proxy=os.environ.get('HTTP_PROXY'),
        )
        return _llm_client

    api_key = config.get('OPENAI_API_KEY')
    if not api_key:
        return None

    _llm_client = LLMClient(
        api_key=api_key,
        base_url=config.get('OPENAI_BASE_URL', 'https://api.openai.com/v1'),
        model=config.get('OPENAI_MODEL', 'gpt-4o'),
        http_proxy=config.get('HTTP_PROXY'),
    )
    return _llm_client


def reset_llm_client():
    """Reset the singleton (for testing)."""
    global _llm_client
    _llm_client = None
