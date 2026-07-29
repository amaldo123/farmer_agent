from typing import Optional, Callable, Dict, Any
from app.core.agent_models import ExecutionPlan
from app.services.offline_fallbacks import OfflineFallbackProvider
from app.core.exception_matrix import ExceptionMatrixManager

exception_manager = ExceptionMatrixManager()


class ExecutorService:
    """EXECUTOR: Invokes MCP tools / external APIs / services asynchronously with Exception Matrix recovery."""

    def __init__(self, mcp_client=None):
        self.mcp = mcp_client

    async def execute(self, plan: ExecutionPlan, db: Optional[Any] = None, farmer_id: Optional[int] = None, emit_event: Optional[Callable] = None) -> ExecutionPlan:
        import time
        from app.core.agent_logger import AgentConsoleLogger

        for step in plan.steps:
            if step.status == "completed":
                continue

            step.status = "executing"
            if emit_event:
                await emit_event({"type": "mcp_tool_call", "tool": step.tool_name, "args": step.arguments})

            AgentConsoleLogger.log_mcp_exec(step.tool_name, step.arguments)
            step_start = time.time()

            try:
                if self.mcp and hasattr(self.mcp, "call_tool"):
                    result = await self.mcp.call_tool(step.tool_name, step.arguments)
                else:
                    # Built-in service dispatcher with DB persistence
                    result = await self._dispatch_local_tool(step.tool_name, step.arguments, db=db, farmer_id=farmer_id)

                step.result = result
                step.status = "completed"

                elapsed_ms = (time.time() - step_start) * 1000.0
                AgentConsoleLogger.log_mcp_result(step.tool_name, result, elapsed_ms)

                if emit_event:
                    await emit_event({"type": "mcp_tool_result", "tool": step.tool_name, "result": result})

            except Exception as e:
                recovery = await exception_manager.handle_exception(
                    exception=e,
                    context={"tool_name": step.tool_name, "arguments": step.arguments}
                )
                step.status = "handled"
                step.result = recovery
                AgentConsoleLogger.log_mcp_result(step.tool_name, recovery, 0.0)

        plan.complete = True
        return plan

    async def _dispatch_local_tool(self, tool_name: str, arguments: Dict[str, Any], db: Optional[Any] = None, farmer_id: Optional[int] = None) -> Dict[str, Any]:
        """Dynamically dispatches agricultural tools to MCP Tool Server (Zero ad-hoc if/else statement routing)."""
        from app.services.mcp_server import MCPToolServer
        return await MCPToolServer.call_tool(tool_name, arguments, db=db, farmer_id=farmer_id)
