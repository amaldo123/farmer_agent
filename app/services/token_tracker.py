from datetime import datetime
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from app.models.token_usage import UserTokenUsage

# Model pricing per 1,000,000 tokens in USD
MODEL_PRICING = {
    "gpt-4o-mini": {"prompt": 0.15, "completion": 0.60},
    "gpt-4o": {"prompt": 2.50, "completion": 10.00},
    "mistral-small-latest": {"prompt": 0.10, "completion": 0.30}
}


class TokenTracker:
    """Calculates LLM financial cost and tracks per-user token consumption in DB."""

    @staticmethod
    def calculate_cost(model_name: str, prompt_tokens: int, completion_tokens: int) -> float:
        pricing = MODEL_PRICING.get(model_name, MODEL_PRICING["mistral-small-latest"])
        prompt_cost = (prompt_tokens / 1_000_000.0) * pricing["prompt"]
        completion_cost = (completion_tokens / 1_000_000.0) * pricing["completion"]
        return round(prompt_cost + completion_cost, 6)

    @classmethod
    def record_usage(
        cls,
        db: Session,
        user_id: str,
        model_name: str,
        prompt_tokens: int,
        completion_tokens: int
    ) -> Dict[str, Any]:
        total_tokens = prompt_tokens + completion_tokens
        cost = cls.calculate_cost(model_name, prompt_tokens, completion_tokens)
        today_str = datetime.now().strftime("%Y-%m-%d")

        try:
            usage = db.query(UserTokenUsage).filter(
                UserTokenUsage.user_id == str(user_id),
                UserTokenUsage.date_str == today_str
            ).first()

            if not usage:
                usage = UserTokenUsage(
                    user_id=str(user_id),
                    date_str=today_str,
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    total_tokens=total_tokens,
                    total_cost=cost,
                    request_count=1
                )
                db.add(usage)
            else:
                usage.prompt_tokens += prompt_tokens
                usage.completion_tokens += completion_tokens
                usage.total_tokens += total_tokens
                usage.total_cost = round(usage.total_cost + cost, 6)
                usage.request_count += 1

            db.commit()
            db.refresh(usage)

            return {
                "user_id": str(user_id),
                "date_str": today_str,
                "prompt_tokens": usage.prompt_tokens,
                "completion_tokens": usage.completion_tokens,
                "total_tokens": usage.total_tokens,
                "total_cost": usage.total_cost,
                "request_count": usage.request_count
            }
        except Exception as e:
            db.rollback()
            print(f"[TokenTracker] Note: Could not log token usage to DB: {e}")
            return {
                "user_id": str(user_id),
                "date_str": today_str,
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": total_tokens,
                "total_cost": cost,
                "request_count": 1
            }

    @staticmethod
    def get_user_daily_usage(db: Session, user_id: str) -> Dict[str, Any]:
        today_str = datetime.now().strftime("%Y-%m-%d")
        try:
            usage = db.query(UserTokenUsage).filter(
                UserTokenUsage.user_id == str(user_id),
                UserTokenUsage.date_str == today_str
            ).first()

            if usage:
                return {
                    "user_id": usage.user_id,
                    "date_str": usage.date_str,
                    "prompt_tokens": usage.prompt_tokens,
                    "completion_tokens": usage.completion_tokens,
                    "total_tokens": usage.total_tokens,
                    "total_cost": usage.total_cost,
                    "request_count": usage.request_count
                }
        except Exception as e:
            db.rollback()
            print(f"[TokenTracker] Note: Could not query daily usage from DB: {e}")

        return {
            "user_id": str(user_id),
            "date_str": today_str,
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
            "total_cost": 0.0,
            "request_count": 0
        }
