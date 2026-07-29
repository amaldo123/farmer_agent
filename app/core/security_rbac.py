import functools
from typing import List, Callable, Dict, Any, Optional

# Define Permission Scopes
SCOPE_READ_PUBLIC = "read:public"        # Weather, General FAQs
SCOPE_READ_FARMER = "read:farmer"        # Read personal farm records, orders
SCOPE_WRITE_FARMER = "write:farmer"      # Add/update farm locations, crops
SCOPE_ADMIN = "admin:full"               # Delete records, manage users


class PermissionDeniedException(Exception):
    """Raised when a user lacks required permission scope for a tool execution."""
    def __init__(self, required_scope: str, user_role: str = "Anonymous"):
        self.required_scope = required_scope
        self.user_role = user_role
        super().__init__(f"Permission Denied: Required scope '{required_scope}' for role '{user_role}'")


class UserContext:
    """Current authenticated user context."""
    def __init__(self, user_id: str, role: str = "farmer", scopes: Optional[List[str]] = None):
        self.user_id = user_id
        self.role = role
        self.scopes = scopes if scopes is not None else [SCOPE_READ_PUBLIC, SCOPE_READ_FARMER, SCOPE_WRITE_FARMER]

    def has_permission(self, required_scope: str) -> bool:
        if SCOPE_ADMIN in self.scopes or self.role == "admin":
            return True
        return required_scope in self.scopes


def require_scope(required_scope: str):
    """Decorator enforcing RBAC permission scope on tool functions."""
    def decorator(func: Callable):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            # Extract user_context from kwargs
            user_ctx: Optional[UserContext] = kwargs.get("user_context")
            if not user_ctx or not user_ctx.has_permission(required_scope):
                role_str = user_ctx.role if user_ctx else "Anonymous"
                raise PermissionDeniedException(required_scope, role_str)
            return await func(*args, **kwargs)
        return wrapper
    return decorator
