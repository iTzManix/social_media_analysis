from config import settings

_client = None


def get_redis_client():
    global _client
    if _client:
        return _client
    import redis

    _client = redis.Redis(
        host=settings.redis_host,
        port=settings.redis_port,
        db=settings.redis_db,
        decode_responses=True,
    )
    return _client
