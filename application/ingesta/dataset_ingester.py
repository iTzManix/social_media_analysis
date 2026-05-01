import argparse
import csv
from itertools import zip_longest
from pathlib import Path
import time

from config import settings
from domain.services.normalization_service import NormalizationService
from infrastructure.redis.streams import RedisStreamRepository


class DatasetIngester:
    def __init__(self, stream_repository: RedisStreamRepository | None = None) -> None:
        self.normalizer = NormalizationService()
        self.stream_repository = stream_repository or RedisStreamRepository()

    def ingest_twitter(self, path: str | None = None, limit: int | None = None, delay: float | None = None) -> int:
        return self._ingest_file(
            path or settings.twitter_dataset_path,
            "twitter",
            self.normalizer.normalize_twitter_row,
            limit,
            delay,
        )

    def ingest_reddit(self, path: str | None = None, limit: int | None = None, delay: float | None = None) -> int:
        return self._ingest_file(
            path or settings.reddit_dataset_path,
            "reddit",
            self.normalizer.normalize_reddit_row,
            limit,
            delay,
        )

    def ingest_mixed(self, limit: int | None = None, delay: float | None = None) -> int:
        limit = settings.ingestion_batch_limit if limit is None else limit
        delay = settings.ingestion_delay_seconds if delay is None else delay
        count = 0
        with open(settings.twitter_dataset_path, newline="", encoding="utf-8", errors="replace") as twitter_file, open(
            settings.reddit_dataset_path, newline="", encoding="utf-8", errors="replace"
        ) as reddit_file:
            twitter_rows = csv.DictReader(twitter_file)
            reddit_rows = csv.DictReader(reddit_file)
            for twitter_row, reddit_row in zip_longest(twitter_rows, reddit_rows):
                for row, normalizer in (
                    (twitter_row, self.normalizer.normalize_twitter_row),
                    (reddit_row, self.normalizer.normalize_reddit_row),
                ):
                    if row is None:
                        continue
                    self._publish(normalizer(row))
                    count += 1
                    if delay:
                        time.sleep(delay)
                    if limit and count >= limit:
                        return count
        return count

    def ingest_all(self, limit: int | None = None, delay: float | None = None) -> int:
        limit = settings.ingestion_batch_limit if limit is None else limit
        delay = settings.ingestion_delay_seconds if delay is None else delay
        unlimited = limit == 0
        count = 0
        for path in self._dataset_files(settings.twitter_dataset_path):
            count += self._ingest_file(
                str(path),
                "twitter",
                self.normalizer.normalize_twitter_row,
                0 if unlimited else max(limit - count, 0),
                delay,
            )
            if not unlimited and count >= limit:
                return count
        for path in self._dataset_files(settings.reddit_dataset_path):
            count += self._ingest_file(
                str(path),
                "reddit",
                self.normalizer.normalize_reddit_row,
                0 if unlimited else max(limit - count, 0),
                delay,
            )
            if not unlimited and count >= limit:
                return count
        return count

    def _ingest_file(self, path: str, platform: str, normalizer, limit: int | None, delay: float | None) -> int:
        limit = settings.ingestion_batch_limit if limit is None else limit
        limit = None if limit == 0 else limit
        delay = settings.ingestion_delay_seconds if delay is None else delay
        count = 0
        with open(path, newline="", encoding="utf-8", errors="replace") as file:
            for row in csv.DictReader(file):
                social_event = normalizer(row)
                self._publish(social_event)
                count += 1
                if delay:
                    time.sleep(delay)
                if limit and count >= limit:
                    break
        return count

    def _dataset_files(self, configured_path: str) -> list[Path]:
        path = Path(configured_path)
        folder = path.parent
        return sorted(folder.glob("*.csv"))

    def _publish(self, social_event) -> None:
        self.stream_repository.publish("PostCreated", social_event.to_payload())


def main() -> None:
    parser = argparse.ArgumentParser(description="Publish dataset rows to Redis Streams.")
    parser.add_argument("--source", choices=["twitter", "reddit", "mixed", "all"], default="mixed")
    parser.add_argument("--limit", type=int, default=settings.ingestion_batch_limit)
    parser.add_argument("--delay", type=float, default=settings.ingestion_delay_seconds)
    args = parser.parse_args()

    ingester = DatasetIngester()
    if args.source == "twitter":
        count = ingester.ingest_twitter(limit=args.limit, delay=args.delay)
    elif args.source == "reddit":
        count = ingester.ingest_reddit(limit=args.limit, delay=args.delay)
    elif args.source == "all":
        count = ingester.ingest_all(limit=args.limit, delay=args.delay)
    else:
        count = ingester.ingest_mixed(limit=args.limit, delay=args.delay)
    print(f"Published {count} events to {settings.redis_stream}.")


if __name__ == "__main__":
    main()
