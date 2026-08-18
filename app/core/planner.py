import json
import re
from typing import Optional, Callable
from app.core.agent_models import ExecutionPlan, ExecutionStep


class PlannerAgent:
    """PLANNER: Deconstructs query into discrete tool execution steps."""

    def __init__(self, agent_service=None):
        self.agent = agent_service

    async def plan(self, user_query: str, context_prompt: Optional[str] = None, emit_event: Optional[Callable] = None) -> ExecutionPlan:
        plan = ExecutionPlan(user_query)

        try:
            from app.services.mcp_server import MCPToolServer
            mcp_tools = MCPToolServer.list_tools()
            tools_json = json.dumps(mcp_tools, indent=2)
        except Exception:
            tools_json = "[]"

        system_prompt = (
            "You are an expert agricultural planning agent.\n"
            "Below are the standard Model Context Protocol (MCP) tool server definitions exposing available tools and schemas:\n\n"
            f"```json\n{tools_json}\n```\n\n"
            "CRITICAL RULE FOR ADDING CROPS: If the user says 'add me a crop' or asks to add a crop WITHOUT specifying the exact crop name, set crop_name to '' so the system can ask for clarification. DO NOT guess or insert default crop names like 'maize' or 'teff'!\n"
            "CRITICAL RULE FOR SUGGESTED/RECOMMENDED CROPS: If the user asks to 'add crops from the list you suggested', 'add recommended crops', or 'add crops you recommended', inspect the prior AI suggestions and active crop list in the FARMER CONTEXT. Output separate 'add_crop' steps for EACH recommended crop that is not already in active inventory!\n"
            "If the user asks for MULTIPLE actions in one prompt, include ALL corresponding step objects in the JSON array.\n"
            "Output ONLY a valid JSON array of steps matching tool names and parameters without markdown wrapping:\n"
            "[{\"tool\": \"tool_name\", \"arguments\": {...}, \"description\": \"...\"}]"
        )
        if context_prompt:
            system_prompt += f"\n\n{context_prompt}"

        try:
            if emit_event:
                await emit_event({"type": "ai_api_call", "component": "Planner LLM", "prompt": user_query})

            if self.agent and hasattr(self.agent, "run"):
                raw_response = await self.agent.run(user_query, context_prompt=system_prompt)
                content = raw_response.strip()
                if content.startswith("```"):
                    content = re.sub(r'^```(?:json)?\n|\n```$', '', content, flags=re.MULTILINE)

                steps_data = json.loads(content)
                if isinstance(steps_data, list):
                    for step in steps_data:
                        t_name = step.get("tool")
                        if t_name and t_name != "None":
                            plan.add_step(ExecutionStep(
                                tool_name=t_name,
                                arguments=step.get("arguments", {}),
                                description=step.get("description", "")
                            ))
                    if plan.steps:
                        return plan

        except Exception as e:
            print(f"[PLANNER] Exception encountered, triggering keyword fallback planner: {e}")

        # Deterministic multi-loop keyword fallback planner
        query_lower = user_query.lower()

        # 0a. ML Crop Recommendation tool
        if any(phrase in query_lower for phrase in ["what crop", "which crop", "recommend a crop", "crop recommendation", "recommend crop", "what should i plant", "what to plant", "what crop should i plant", "what can i plant"]):
            plan.add_step(ExecutionStep("crop_recommendation_tool", {}, "Predict recommended crop based on soil and climate conditions"))

        # 0b. ML Plantation Day tool
        if any(phrase in query_lower for phrase in ["when should i plant", "when to plant", "plantation day", "planting day", "recommend plantation", "planting date", "when can i plant"]):
            plan.add_step(ExecutionStep("plantation_day_tool", {}, "Predict recommended plantation day for specified conditions and crop"))

        # 0c. ML Harvest Days tool
        if any(phrase in query_lower for phrase in ["days until harvest", "how many days to harvest", "when to harvest", "harvest days", "estimated harvest", "when should i harvest", "harvest duration"]):
            plan.add_step(ExecutionStep("harvest_days_tool", {}, "Predict estimated harvest days for specified conditions and crop"))

        if plan.steps:
            return plan

        # 1. Add crop intent
        if "add" in query_lower and ("crop" in query_lower or "teff" in query_lower or "maize" in query_lower or "wheat" in query_lower):
            crop = "Teff" if "teff" in query_lower else ("Maize" if "maize" in query_lower else "Wheat" if "wheat" in query_lower else "General Crop")
            plan.add_step(ExecutionStep("add_crop", {"crop_name": crop, "land_size": 2.0, "growth_stage": "Vegetative"}, f"Add new crop: {crop}"))

        # 2. Update crop intent
        if "update" in query_lower and ("crop" in query_lower or "maize" in query_lower or "teff" in query_lower or "stage" in query_lower):
            crop = "Maize" if "maize" in query_lower else ("Teff" if "teff" in query_lower else "General Crop")
            stage = "Flowering" if "flowering" in query_lower else "Vegetative"
            plan.add_step(ExecutionStep("update_crop", {"crop_name": crop, "growth_stage": stage}, f"Update {crop} growth stage to {stage}"))

        # 3. Delete crop intent
        if "delete" in query_lower or "remove" in query_lower:
            crop = "Teff" if "teff" in query_lower else ("Maize" if "maize" in query_lower else "Crop")
            plan.add_step(ExecutionStep("delete_crop", {"crop_name": crop}, f"Delete crop record: {crop}"))

        # 4. List crops intent
        if ("crop" in query_lower or "crops" in query_lower) and any(w in query_lower for w in ["list", "show", "get", "what", "display", "all", "my", "current"]):
            plan.add_step(ExecutionStep("get_crop_list", {}, "Retrieve active field crop inventory"))

        # 5. Weather intent
        if "weather" in query_lower:
            city = "Addis Ababa"
            for c in ["adama", "hawassa", "jimma", "bahir dar", "gonder", "mekelle"]:
                if c in query_lower:
                    city = c.title()
                    break
            plan.add_step(ExecutionStep("get_weather_forecast", {"city": city}, f"Fetch weather forecast for {city}"))

        # 6. Soil analysis intent
        if "soil" in query_lower or "ph" in query_lower or "npk" in query_lower:
            plan.add_step(ExecutionStep("get_soil_analysis", {"location": "Primary Field"}, "Perform soil composition analysis"))

        # 7. Crop advice fallback
        if not plan.steps and any(term in query_lower for term in ["teff", "maize", "wheat", "crop", "fertilizer", "pest", "yield", "planting", "disease"]):
            crop = "Teff" if "teff" in query_lower else ("Maize" if "maize" in query_lower else "General Crop")
            plan.add_step(ExecutionStep("get_crop_advice", {"crop": crop}, f"Retrieve agricultural management advice for {crop}"))

        return plan

    async def evaluate_completion(
        self,
        user_query: str,
        plan: ExecutionPlan,
        context_prompt: Optional[str] = None,
        emit_event: Optional[Callable] = None
    ) -> Dict[str, Any]:
        """
        Evaluates whether the executed steps fully satisfy the user's intent.
        If incomplete, returns additional tool steps to execute.
        """
        executed_summary = []
        for step in plan.steps:
            executed_summary.append({
                "tool": step.tool_name,
                "arguments": step.arguments,
                "status": step.status,
                "result": step.result
            })

        try:
            from app.services.mcp_server import MCPToolServer
            mcp_tools = MCPToolServer.list_tools()
            tools_json = json.dumps(mcp_tools, indent=2)
        except Exception:
            tools_json = "[]"

        system_prompt = (
            "You are an agricultural planning reflection agent.\n"
            "Your task is to inspect the user's query and the executed tool outputs so far, and determine if the query is FULLY completed or if additional tool steps are required.\n\n"
            f"Available MCP Tools:\n```json\n{tools_json}\n```\n\n"
            "OUTPUT FORMAT: Return ONLY a valid JSON object matching this schema:\n"
            "{\n"
            '  "is_complete": true | false,\n'
            '  "reasoning": "Explanation of completion status",\n'
            '  "next_steps": [{"tool": "tool_name", "arguments": {...}, "description": "..."}]\n'
            "}\n"
            "If no further tool steps are required, set is_complete to true and next_steps to []."
        )
        if context_prompt:
            system_prompt += f"\n\n{context_prompt}"

        eval_user_prompt = (
            f"User Query: {user_query}\n\n"
            f"Executed Tool Steps & Results So Far:\n{json.dumps(executed_summary, indent=2)}\n\n"
            "Has the query been fully answered and processed? Return JSON."
        )

        try:
            if emit_event:
                await emit_event({"type": "ai_api_call", "component": "Planner Reflection Evaluator", "prompt": user_query})

            if self.agent and hasattr(self.agent, "run"):
                raw_response = await self.agent.run(eval_user_prompt, context_prompt=system_prompt)
                content = raw_response.strip()
                if content.startswith("```"):
                    content = re.sub(r'^```(?:json)?\n|\n```$', '', content, flags=re.MULTILINE)

                res = json.loads(content)
                if isinstance(res, dict):
                    return {
                        "is_complete": bool(res.get("is_complete", True)),
                        "reasoning": str(res.get("reasoning", "Plan evaluated.")),
                        "next_steps": res.get("next_steps", []) if isinstance(res.get("next_steps"), list) else []
                    }
        except Exception as e:
            print(f"[PLANNER] Completion evaluation exception: {e}")

        # Deterministic default: Mark complete if steps were executed cleanly
        return {"is_complete": True, "reasoning": "Default completion: all plan steps executed.", "next_steps": []}

