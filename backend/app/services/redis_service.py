import json
from typing import Optional

import redis.asyncio as aioredis

from app.config import settings


class RedisService:
    def __init__(self):
        self._client: Optional[aioredis.Redis] = None

    async def get_client(self) -> aioredis.Redis:
        if self._client is None:
            self._client = aioredis.from_url(
                settings.redis_url,
                encoding="utf-8",
                decode_responses=True,
            )
        return self._client

    async def push_to_queue(self, queue_name: str, *values: str) -> int:
        client = await self.get_client()
        return await client.rpush(queue_name, *values)

    async def pop_from_queue(self, queue_name: str, count: int = 10) -> list[str]:
        client = await self.get_client()
        pipeline = client.pipeline()
        for _ in range(count):
            pipeline.lpop(queue_name)
        results = await pipeline.execute()
        return [r for r in results if r is not None]

    async def publish_event(self, channel: str, message: str | dict) -> int:
        client = await self.get_client()
        if isinstance(message, dict):
            message = json.dumps(message)
        return await client.publish(channel, message)

    async def get_queue_length(self, queue_name: str) -> int:
        client = await self.get_client()
        return await client.llen(queue_name)

    async def list_queue(self, queue_name: str, start: int = 0, end: int = -1) -> list[str]:
        client = await self.get_client()
        return await client.lrange(queue_name, start, end)

    async def get(self, key: str) -> Optional[str]:
        client = await self.get_client()
        return await client.get(key)

    async def set(self, key: str, value: str, ex: Optional[int] = None) -> bool:
        client = await self.get_client()
        return bool(await client.set(key, value, ex=ex))

    async def delete(self, *keys: str) -> int:
        client = await self.get_client()
        return await client.delete(*keys)

    async def ping(self) -> bool:
        try:
            client = await self.get_client()
            return bool(await client.ping())
        except Exception:
            return False

    async def close(self):
        if self._client:
            await self._client.aclose()
            self._client = None


redis_service = RedisService()
