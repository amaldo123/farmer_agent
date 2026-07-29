import pytest
from app.core.security_rbac import (
    UserContext,
    PermissionDeniedException,
    require_scope,
    SCOPE_READ_PUBLIC,
    SCOPE_READ_FARMER,
    SCOPE_WRITE_FARMER,
    SCOPE_ADMIN
)
from app.core.exception_matrix import ExceptionMatrixManager
from app.services.secure_tools import SecureFarmerTools


def test_user_context_permissions():
    farmer_ctx = UserContext(user_id="f101", role="farmer", scopes=[SCOPE_READ_PUBLIC, SCOPE_READ_FARMER, SCOPE_WRITE_FARMER])
    anon_ctx = UserContext(user_id="anon", role="anonymous", scopes=[SCOPE_READ_PUBLIC])
    admin_ctx = UserContext(user_id="a001", role="admin", scopes=[SCOPE_ADMIN])

    assert farmer_ctx.has_permission(SCOPE_READ_PUBLIC) is True
    assert farmer_ctx.has_permission(SCOPE_WRITE_FARMER) is True
    assert farmer_ctx.has_permission(SCOPE_ADMIN) is False

    assert anon_ctx.has_permission(SCOPE_READ_PUBLIC) is True
    assert anon_ctx.has_permission(SCOPE_WRITE_FARMER) is False

    assert admin_ctx.has_permission(SCOPE_WRITE_FARMER) is True
    assert admin_ctx.has_permission(SCOPE_ADMIN) is True


@pytest.mark.asyncio
async def test_require_scope_decorator():
    farmer_ctx = UserContext(user_id="f101", role="farmer", scopes=[SCOPE_READ_PUBLIC, SCOPE_WRITE_FARMER])
    anon_ctx = UserContext(user_id="anon", role="anonymous", scopes=[SCOPE_READ_PUBLIC])

    # Public tool execution
    pub_res = await SecureFarmerTools.get_weather_forecast("Hawassa", user_context=anon_ctx)
    assert pub_res["city"] == "Hawassa"

    # Modifying tool with farmer context -> Succeeds
    rec_res = await SecureFarmerTools.add_farmer_record("Teff", "2.0 Hectares", user_context=farmer_ctx)
    assert rec_res["status"] == "success"

    # Modifying tool with anonymous context -> Raises PermissionDeniedException
    with pytest.raises(PermissionDeniedException) as exc_info:
        await SecureFarmerTools.add_farmer_record("Teff", "2.0 Hectares", user_context=anon_ctx)
    assert exc_info.value.required_scope == SCOPE_WRITE_FARMER


@pytest.mark.asyncio
async def test_exception_matrix_manager_recovery():
    matrix = ExceptionMatrixManager()

    # 1. Timeout Exception
    res_timeout = await matrix.handle_exception(TimeoutError("Connection timed out"), context={})
    assert res_timeout["action"] == "DEGRADED_FALLBACK"

    # 2. Permission Denied Exception
    res_perm = await matrix.handle_exception(PermissionDeniedException("write:farmer", "Anonymous"), context={})
    assert res_perm["action"] == "ELEVATE_PERMISSIONS"

    # 3. Schema / TypeError Exception
    res_schema = await matrix.handle_exception(TypeError("missing required argument"), context={"tool_name": "get_weather_forecast", "arguments": {"location": "Adama"}})
    assert res_schema["action"] == "RETRY_TOOL"
    assert "repaired_arguments" in res_schema

    # 4. Ambiguous Target Exception
    res_ambig = await matrix.handle_exception(ValueError("Location not found or ambiguous"), context={})
    assert res_ambig["action"] == "TRIGGER_CLARIFICATION"

    # 5. Rate Limit Exception
    res_rate = await matrix.handle_exception(RuntimeError("429 Too Many Requests"), context={})
    assert res_rate["action"] == "QUEUE_REQUEST"


@pytest.mark.asyncio
async def test_secure_tools_safe_execution():
    farmer_ctx = UserContext(user_id="f101", role="farmer", scopes=[SCOPE_READ_PUBLIC, SCOPE_WRITE_FARMER])
    anon_ctx = UserContext(user_id="anon", role="anonymous", scopes=[SCOPE_READ_PUBLIC])

    # Valid execution
    res1 = await SecureFarmerTools.execute_tool_safely(
        SecureFarmerTools.get_weather_forecast,
        kwargs={"city": "Bishoftu"},
        user_context=farmer_ctx
    )
    assert res1["status"] == "success"
    assert res1["result"]["city"] == "Bishoftu"

    # Permission denied execution -> Triggers ELEVATE_PERMISSIONS recovery
    res2 = await SecureFarmerTools.execute_tool_safely(
        SecureFarmerTools.add_farmer_record,
        kwargs={"crop": "Maize", "field_size": "1.0 Hectare"},
        user_context=anon_ctx
    )
    assert res2["action"] == "ELEVATE_PERMISSIONS"
