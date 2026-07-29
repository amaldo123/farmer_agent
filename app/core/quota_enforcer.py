from sqlalchemy.orm import Session
from app.services.token_tracker import TokenTracker

# Daily Token Quotas per tier
TIER_QUOTAS = {
    "standard_farmer": 50000,    # 50,000 tokens/day
    "premium_farmer": 500000,   # 500,000 tokens/day
    "admin": 10000000           # Unlimited
}


class QuotaExceededException(Exception):
    """Raised when a user exceeds their daily token quota limit."""
    def __init__(self, user_id: str, limit: int, current: int):
        self.user_id = user_id
        self.limit = limit
        self.current = current
        super().__init__(f"Daily token quota exceeded for '{user_id}': {current}/{limit} tokens used today.")


class QuotaEnforcer:
    """Enforces daily token usage limits based on user tier."""

    @staticmethod
    def check_quota(db: Session, user_id: str, tier: str = "standard_farmer"):
        daily_limit = TIER_QUOTAS.get(tier, 50000)
        usage = TokenTracker.get_user_daily_usage(db, str(user_id))
        current_tokens = usage.get("total_tokens", 0)

        if current_tokens >= daily_limit:
            raise QuotaExceededException(str(user_id), daily_limit, current_tokens)
