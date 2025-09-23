import redis
import json
from app.config import settings
import os

REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))

redis_client = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=0, decode_responses=True)

def cache_user(user_id: int, user_data: dict, ttl: int = 60):
    redis_client.setex(f"user:{user_id}", ttl, json.dumps(user_data))


def get_cached_user(user_id: int):
    data = redis_client.get(f"user:{user_id}")
    return json.loads(data) if data else None


def clear_user_cache(user_id: int):
    redis_client.delete(f"user:{user_id}")
