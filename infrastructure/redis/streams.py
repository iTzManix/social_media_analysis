import json

from config import settings


class RedisStreamRepository:
    def __init__(self, client=None) -> None:
        from infrastructure.redis.connection import get_redis_client

        self.client = client or get_redis_client()
        self.stream = settings.redis_stream
        self.group = settings.redis_consumer_group

    def publish(self, event_type: str, payload: dict) -> str:
        return self.client.xadd(self.stream, {"event_type": event_type, "payload": json.dumps(payload)})

    def ensure_group(self) -> None:
        try:
            self.client.xgroup_create(self.stream, self.group, id="0", mkstream=True)
        except Exception as exc:
            if "BUSYGROUP" not in str(exc):
                raise

    def read(self, consumer_name: str, count: int = 10, block_ms: int = 5000):
        self.ensure_group()
        return self.client.xreadgroup(
            self.group,
            consumer_name,
            {self.stream: ">"},
            count=count,
            block=block_ms,
        )

    def ack(self, message_id: str) -> None:
        self.client.xack(self.stream, self.group, message_id)
