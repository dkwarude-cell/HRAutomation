import asyncio
import json
from typing import Any, Awaitable, Callable, Optional

import httpx


class LLMUnavailableError(RuntimeError):
    """The LLM could not produce a usable answer (not configured, or retries exhausted)."""


class BaseAgent:
    MAX_RETRIES = 3
    RETRY_DELAYS = [1, 3, 10]
    RATE_LIMIT_WAIT = 60
    _warned_not_configured = False

    async def with_retry(
        self,
        func: Callable[..., Awaitable[Any]],
        *args,
        fallback: Optional[Callable[[], Awaitable[Any]]] = None,
        **kwargs,
    ) -> Any:
        """Run func(*args, **kwargs), retrying transient errors.

        Timeouts, HTTP 429/5xx and malformed JSON are retried with backoff. Errors that
        retrying cannot fix (LLM not configured, other HTTP 4xx) stop immediately.
        When the call cannot succeed, `fallback()` is awaited if given (pass a
        zero-argument callable bound to the agent's own inputs, e.g.
        `lambda: self.fallback(candidate, job_role)`); otherwise LLMUnavailableError is raised.
        """
        last_error = None
        not_configured = False

        for attempt in range(self.MAX_RETRIES):
            delay = self.RETRY_DELAYS[min(attempt, len(self.RETRY_DELAYS) - 1)]
            try:
                return await func(*args, **kwargs)
            except LLMUnavailableError as e:
                last_error = str(e)
                not_configured = True
                break  # not configured: retrying cannot help
            except httpx.TimeoutException:
                last_error = "timeout"
            except httpx.HTTPStatusError as e:
                code = e.response.status_code
                if code == 429:
                    last_error = "rate_limited"
                    retry_after = e.response.headers.get("retry-after", "")
                    delay = float(retry_after) if retry_after.replace(".", "", 1).isdigit() else self.RATE_LIMIT_WAIT
                elif code >= 500:
                    last_error = f"server_error_{code}"
                else:
                    last_error = f"http_{code}"
                    break  # bad key, bad request, etc.: retrying cannot help
            except httpx.HTTPError as e:
                last_error = f"connection_error: {e.__class__.__name__}"
            except (json.JSONDecodeError, ValueError):
                last_error = "invalid_response"

            if attempt < self.MAX_RETRIES - 1:
                await asyncio.sleep(delay)

        if not_configured:
            # Expected when running without an LLM key: say so once, not for every candidate.
            if not BaseAgent._warned_not_configured:
                BaseAgent._warned_not_configured = True
                from app.core.logging import logger
                logger.warning("llm_not_configured", message=f"{last_error}; agents use formula-based fallbacks")
        else:
            await self.log_error(f"LLM call failed ({last_error}); "
                                 f"{'using fallback' if fallback else 'no fallback given'}")
        if fallback is not None:
            return await fallback()
        raise LLMUnavailableError(last_error or "LLM call failed")

    async def fallback(self, *args, **kwargs) -> Any:
        """Override in subclasses to provide fallback behavior."""
        raise NotImplementedError(
            f"{self.__class__.__name__} has no fallback defined"
        )

    async def log_error(self, message: str) -> None:
        from app.core.logging import logger
        logger.error("agent_error", agent=self.__class__.__name__, message=message)
