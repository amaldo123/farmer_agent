from typing import Dict, Any, Optional
from app.core.security_rbac import (
    require_scope,
    SCOPE_READ_PUBLIC,
    SCOPE_WRITE_FARMER,
    SCOPE_ADMIN,
    UserContext,
    PermissionDeniedException
)
from app.core.exception_matrix import ExceptionMatrixManager

exception_manager = ExceptionMatrixManager()


class SecureFarmerTools:
    """Farmer tools protected with RBAC scope authorization and Exception Matrix self-healing."""

    @staticmethod
    @require_scope(SCOPE_READ_PUBLIC)
    async def get_weather_forecast(city: str, user_context: Optional[UserContext] = None) -> Dict[str, Any]:
        """Public read tool accessible to all users."""
        if not city or not city.strip():
            raise TypeError("Argument 'city' must be a non-empty string")
        return {
            "city": city,
            "temperature": "24°C",
            "condition": "Sunny",
            "humidity": "55%"
        }

    @staticmethod
    @require_scope(SCOPE_WRITE_FARMER)
    async def add_farmer_record(crop: str, field_size: str, user_context: Optional[UserContext] = None) -> Dict[str, Any]:
        """Modifying tool requiring farmer write scope."""
        user_id = user_context.user_id if user_context else "anonymous"
        return {
            "status": "success",
            "message": f"Successfully registered {field_size} of {crop} for farmer {user_id}"
        }

    @staticmethod
    async def execute_tool_safely(
        tool_func,
        kwargs: Dict[str, Any],
        user_context: Optional[UserContext] = None
    ) -> Dict[str, Any]:
        """Executes tool_func with RBAC enforcement and Exception Matrix exception recovery."""
        kwargs_copy = dict(kwargs)
        kwargs_copy["user_context"] = user_context

        tool_name = getattr(tool_func, "__name__", "unknown_tool")

        try:
            result = await tool_func(**kwargs_copy)
            return {"status": "success", "result": result}
        except Exception as exc:
            recovery = await exception_manager.handle_exception(
                exception=exc,
                context={"tool_name": tool_name, "arguments": kwargs, "user_context": user_context}
            )

            # If strategy is LLM self-healing schema retry:
            if recovery.get("action") == "RETRY_TOOL" and "repaired_arguments" in recovery:
                repaired_kwargs = recovery["repaired_arguments"]
                repaired_kwargs["user_context"] = user_context
                try:
                    repaired_result = await tool_func(**repaired_kwargs)
                    return {"status": "repaired_success", "result": repaired_result, "repaired_arguments": repaired_kwargs}
                except Exception as retry_exc:
                    return await exception_manager.handle_exception(
                        exception=retry_exc,
                        context={"tool_name": tool_name, "arguments": repaired_kwargs}
                    )

            return recovery
