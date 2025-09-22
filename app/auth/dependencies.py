import redis, json
from app import models
from sqlalchemy.orm import Session

redis_client = redis.Redis(host="redis", port=6379, decode_responses=True)

def get_user_from_cache(user_id: int, db: Session):
    cached = redis_client.get(f"user:{user_id}")
    if cached:
        return models.User(**json.loads(cached))

    user = db.query(models.User).filter(models.User.id == user_id).first()
    if user:
        redis_client.setex(f"user:{user.id}", 300, json.dumps({
            "id": user.id,
            "email": user.email,
            "role": user.role
        }))
    return user
