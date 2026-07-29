from app.core.agent_models import ExecutionPlan


class RouterDispatcher:
    """ROUTER: Validates parameters and prepares tool routing metadata."""

    async def route(self, plan: ExecutionPlan) -> ExecutionPlan:
        for step in plan.steps:
            if not step.description:
                step.description = f"Executing tool service '{step.tool_name}'"

            # Set default parameter fallbacks if omitted by planner
            if step.tool_name == "get_weather_forecast" and not step.arguments.get("city"):
                step.arguments["city"] = "Addis Ababa"

            if step.tool_name == "get_soil_analysis" and not step.arguments.get("location"):
                step.arguments["location"] = "Primary Field"

            if step.tool_name == "get_crop_advice" and not step.arguments.get("crop"):
                step.arguments["crop"] = "Teff"

        return plan
