import json
import redis
from app import models
from app.database import SessionLocal
from app.config import settings

redis_client = redis.Redis(host=settings.REDIS_HOST, port=settings.REDIS_PORT, decode_responses=True)

def get_user_from_cache(user_id: int, db):
    cached = redis_client.get(f"user:{user_id}")
    if cached:
        data = json.loads(cached)
        user = models.User()
        user.id = data.get("id")
        user.email = data.get("email")
        user.role = data.get("role", "user")
        user.avatar_url = data.get("avatar_url")
        user.is_verified = data.get("is_verified", False)
        return user

    user = db.query(models.User).filter(models.User.id == user_id).first()
    if user:
        redis_client.setex(f"user:{user.id}", 300, json.dumps({
            "id": user.id,
            "email": user.email,
            "role": user.role,
            "avatar_url": user.avatar_url,
            "is_verified": user.is_verified
        }))
    return user
