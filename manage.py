import argparse

from infrastructure.cassandra.connection import init_schema
from infrastructure.redis.connection import get_redis_client


def main() -> None:
    parser = argparse.ArgumentParser(description="Backend maintenance commands.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("init-schema", help="Create Cassandra keyspace and tables.")
    subparsers.add_parser("reset-data", help="Delete Redis keys and truncate Cassandra project tables.")
    args = parser.parse_args()

    if args.command == "init-schema":
        init_schema()
        print("Cassandra schema initialized.")
    elif args.command == "reset-data":
        reset_data()
        print("Redis and Cassandra project data cleared.")


def reset_data() -> None:
    from infrastructure.cassandra.connection import get_cassandra_session

    redis_client = get_redis_client()
    redis_client.flushdb()

    session = get_cassandra_session()
    for table in (
        "posts_by_id",
        "posts_by_platform_date",
        "posts_by_sentiment_date",
        "users",
        "hashtags",
        "hashtag_usage_counts",
        "trends",
        "trends_by_platform",
        "sentiment_metrics",
        "daily_metrics",
    ):
        session.execute(f"TRUNCATE {table}")


if __name__ == "__main__":
    main()
