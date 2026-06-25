import asyncio
import json
import httpx
from typing import Any


class BaseAgent:
    MAX_RETRIES = 3
    RETRY_DELAYS = [1, 3, 10]

    async def with_retry(self, func, *args, **kwargs) -> Any:
        """Execute func with automatic retry logic for transient errors."""
        last_error = None

        for attempt in range(self.MAX_RETRIES):
            try:
                return await func(*args, **kwargs)
            except httpx.TimeoutException:
                last_error = "timeout"
                await asyncio.sleep(self.RETRY_DELAYS[min(attempt, 2)])
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 429:
                    await asyncio.sleep(60)
                    last_error = "rate_limited"
                elif e.response.status_code >= 500:
                    await asyncio.sleep(self.RETRY_DELAYS[min(attempt, 2)])
                    last_error = "server_error"
                else:
                    raise
            except (json.JSONDecodeError, ValueError):
                last_error = "json_error"
                await asyncio.sleep(self.RETRY_DELAYS[min(attempt, 2)])

        await self.log_error(f"All {self.MAX_RETRIES} retries exhausted. Last error: {last_error}")
        return await self.fallback(*args, **kwargs)

    async def fallback(self, *args, **kwargs) -> Any:
        """Override in subclasses to provide fallback behavior."""
        raise NotImplementedError(
            f"{self.__class__.__name__} has no fallback defined"
        )

    async def log_error(self, message: str) -> None:
        from app.core.logging import logger
        logger.error("agent_error", agent=self.__class__.__name__, message=message)
