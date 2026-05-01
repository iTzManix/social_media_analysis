from dataclasses import dataclass
import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
try:
    from dotenv import load_dotenv

    load_dotenv(BASE_DIR / ".env")
except ModuleNotFoundError:
    # The app can still run with OS environment variables or default settings.
    pass


def _csv_path(value: str) -> str:
    path = Path(value)
    return str(path if path.is_absolute() else BASE_DIR / path)


@dataclass(frozen=True)
class Settings:
    flask_env: str = os.getenv("FLASK_ENV", "development")
    flask_debug: bool = os.getenv("FLASK_DEBUG", "1") == "1"
    api_host: str = os.getenv("API_HOST", "0.0.0.0")
    api_port: int = int(os.getenv("API_PORT", "5000"))
    frontend_origin: str = os.getenv("FRONTEND_ORIGIN", "http://localhost:3000")

    cassandra_hosts: tuple[str, ...] = tuple(
        host.strip() for host in os.getenv("CASSANDRA_HOSTS", "127.0.0.1").split(",") if host.strip()
    )
    cassandra_port: int = int(os.getenv("CASSANDRA_PORT", "9042"))
    cassandra_keyspace: str = os.getenv("CASSANDRA_KEYSPACE", "social_analytics")
    cassandra_datacenter: str = os.getenv("CASSANDRA_DATACENTER", "datacenter1")

    redis_host: str = os.getenv("REDIS_HOST", "127.0.0.1")
    redis_port: int = int(os.getenv("REDIS_PORT", "6379"))
    redis_db: int = int(os.getenv("REDIS_DB", "0"))
    redis_stream: str = os.getenv("REDIS_STREAM", "social-events")
    redis_consumer_group: str = os.getenv("REDIS_CONSUMER_GROUP", "social-processors")
    redis_consumer_name: str = os.getenv("REDIS_CONSUMER_NAME", "processor-1")
    redis_ws_channel: str = os.getenv("REDIS_WS_CHANNEL", "ws:posts")

    twitter_dataset_path: str = _csv_path(
        os.getenv("TWITTER_DATASET_PATH", "datasets/covid kaggle/Covid-19 Twitter Dataset (Apr-Jun 2020).csv")
    )
    reddit_dataset_path: str = _csv_path(
        os.getenv("REDDIT_DATASET_PATH", "datasets/reddit kaggle/reddit_posts_all_time.csv")
    )
    ingestion_delay_seconds: float = float(os.getenv("INGESTION_DELAY_SECONDS", "0.05"))
    ingestion_batch_limit: int = int(os.getenv("INGESTION_BATCH_LIMIT", "1000"))
    trend_window_minutes: int = int(os.getenv("TREND_WINDOW_MINUTES", "60"))


settings = Settings()
