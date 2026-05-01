import argparse
import json

from config import settings
from application.procesamiento.event_mapper import social_event_from_payload
from domain.services.sentiment_analysis_service import SentimentAnalysisService
from domain.services.trend_detection_service import TrendDetectionService
from infrastructure.redis.streams import RedisStreamRepository
from infrastructure.repositories.post_repository import PostRepository
from infrastructure.repositories.redis_cache_repository import RedisCacheRepository
from infrastructure.repositories.trend_repository import TrendRepository
from infrastructure.repositories.user_repository import UserRepository


class StreamProcessor:
    def __init__(
        self,
        stream_repository: RedisStreamRepository | None = None,
        post_repository: PostRepository | None = None,
        user_repository: UserRepository | None = None,
        trend_repository: TrendRepository | None = None,
        cache_repository: RedisCacheRepository | None = None,
    ) -> None:
        self.stream_repository = stream_repository or RedisStreamRepository()
        self.post_repository = post_repository or PostRepository()
        self.user_repository = user_repository or UserRepository()
        self.trend_repository = trend_repository or TrendRepository()
        self.cache_repository = cache_repository or RedisCacheRepository()
        self.sentiment_service = SentimentAnalysisService()
        self.trend_service = TrendDetectionService(settings.trend_window_minutes)

    def process_once(self, count: int = 10, block_ms: int = 5000) -> int:
        processed = 0
        messages = self.stream_repository.read(settings.redis_consumer_name, count=count, block_ms=block_ms)
        for _, stream_messages in messages:
            for message_id, fields in stream_messages:
                event_type = fields.get("event_type")
                payload = json.loads(fields.get("payload", "{}"))
                if event_type == "PostCreated":
                    self.handle_post_created(payload)
                self.stream_repository.ack(message_id)
                processed += 1
        return processed

    def run_forever(self, count: int = 10) -> None:
        while True:
            self.process_once(count=count)

    def run_until_empty(self, count: int = 500, max_idle_cycles: int = 2) -> int:
        total = 0
        idle_cycles = 0
        while idle_cycles < max_idle_cycles:
            processed = self.process_once(count=count, block_ms=1000)
            total += processed
            idle_cycles = idle_cycles + 1 if processed == 0 else 0
            if processed:
                print(f"Processed {total} event(s)...")
        return total

    def handle_post_created(self, payload: dict) -> None:
        social_event = social_event_from_payload(payload)
        post = self.sentiment_service.analyze(social_event.post)
        self.user_repository.save(social_event.user)
        self.post_repository.save(post, username=social_event.user.username)
        self.cache_repository.update_post_counters(post)
        self.cache_repository.publish_ws_metrics_update(post)
        self.cache_repository.publish_ws_ranking_update(post)
        for trend in self.trend_service.register_post(post):
            self.trend_repository.save(trend)
        self.cache_repository.publish_ws_post(post)


def main() -> None:
    parser = argparse.ArgumentParser(description="Consume Redis Stream events and persist analytics.")
    parser.add_argument("--once", action="store_true", help="Process one polling cycle and exit.")
    parser.add_argument("--until-empty", action="store_true", help="Process until no new events remain.")
    parser.add_argument("--count", type=int, default=10)
    args = parser.parse_args()

    processor = StreamProcessor()
    if args.until_empty:
        processed = processor.run_until_empty(count=args.count)
        print(f"Processed {processed} event(s).")
    elif args.once:
        processed = processor.process_once(count=args.count)
        print(f"Processed {processed} event(s).")
    else:
        processor.run_forever(count=args.count)


if __name__ == "__main__":
    main()
