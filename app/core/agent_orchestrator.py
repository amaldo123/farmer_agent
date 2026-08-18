import time
from typing import Optional, Callable, Dict, Any
from app.core.planner import PlannerAgent
from app.core.router import RouterDispatcher
from app.core.executor import ExecutorService
from app.core.validator import ValidatorAgent
from app.core.critic import CriticAgent


class AgentOrchestrator:
    """Main Multi-Agent Pipeline Coordinator (Planner -> Router -> Executor -> Validator -> Critic)."""

    def __init__(self, mcp_client=None, agent_service=None):
        self.agent = agent_service
        self.planner = PlannerAgent(agent_service)
        self.router = RouterDispatcher()
        self.executor = ExecutorService(mcp_client)
        self.validator = ValidatorAgent()
        self.critic = CriticAgent(agent_service)

    async def run_pipeline(
        self,
        query: str,
        db: Optional[Any] = None,
        farmer_id: Optional[int] = None,
        context_prompt: Optional[str] = None,
        emit_event: Optional[Callable] = None,
        override_arguments: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        start_t = time.time()
        from app.core.agent_logger import AgentConsoleLogger
        from app.services.mcp_server import MCPToolServer

        # 0. Initial Logged-In Farmer Context Auto-Fetch
        if db and farmer_id:
            ctx_res = await MCPToolServer.call_tool("get_farmer_context", {}, db=db, farmer_id=farmer_id)
            if isinstance(ctx_res, dict) and ctx_res.get("formatted_context_prompt"):
                context_prompt = ctx_res.get("formatted_context_prompt")

        # 1. Planner Agent
        plan = await self.planner.plan(query, context_prompt=context_prompt, emit_event=emit_event)

        # Apply user-edited confirmation table parameters if provided
        if override_arguments and isinstance(override_arguments, dict):
            for step in plan.steps:
                if isinstance(step.arguments, dict):
                    step.arguments.update(override_arguments)
                else:
                    step.arguments = override_arguments

        AgentConsoleLogger.log_planner(plan.steps)

        # 2-4. Iterative Execution & Replanning Reflection Loop (max 3 iterations)
        max_iterations = 3
        iteration = 0
        valid = True
        issues = []

        while iteration < max_iterations:
            iteration += 1

            # 2. Router Dispatcher
            plan = await self.router.route(plan)

            # 3. Executor Service with DB session
            plan = await self.executor.execute(plan, db=db, farmer_id=farmer_id, emit_event=emit_event)

            # 4. Validator Agent
            valid, issues = await self.validator.validate(plan)
            AgentConsoleLogger.log_validator(valid, issues)

            # 5. Planner Reflection Evaluation: check if trajectory is complete or requires additional steps
            completion_eval = await self.planner.evaluate_completion(
                user_query=query,
                plan=plan,
                context_prompt=context_prompt,
                emit_event=emit_event
            )

            is_complete = completion_eval.get("is_complete", True)
            next_steps = completion_eval.get("next_steps", [])

            if is_complete or not next_steps:
                break

            # If incomplete, append new tool steps to plan and continue loop
            from app.core.agent_models import ExecutionStep
            for step_data in next_steps:
                if isinstance(step_data, dict) and step_data.get("tool"):
                    plan.add_step(ExecutionStep(
                        tool_name=step_data.get("tool"),
                        arguments=step_data.get("arguments", {}),
                        description=step_data.get("description", "")
                    ))


        # Synthesize clear agricultural answer from executed tool outputs
        synthesized_answers = []
        for step in plan.steps:
            if isinstance(step.result, dict):
                if "crops" in step.result:
                    crops = step.result.get("crops", [])
                    if crops:
                        rows = ["| ID | Crop Name | Field Area (ha) | Growth Stage |", "|---|---|---|---|"]
                        for c in crops:
                            rows.append(f"| {c.get('id', '-')} | **{c.get('crop_name')}** | {c.get('land_size')} ha | {c.get('growth_stage')} |")
                        table_str = "\n".join(rows)
                        synthesized_answers.append(f"### Registered Field Crops\n\n{table_str}")
                    else:
                        synthesized_answers.append("You currently have 0 active crops registered in your farm inventory.")

                elif "forecasts" in step.result:
                    forecasts = step.result.get("forecasts", [])
                    if forecasts:
                        rows = [f"### Weather Forecast ({step.result.get('city', 'Region')})\n", "| Day | Date | Condition | Temperature |", "|---|---|---|---|"]
                        for f in forecasts:
                            rows.append(f"| {f.get('day')} | {f.get('date')} | {f.get('condition')} | **{f.get('temperature')}** |")
                        synthesized_answers.append("\n".join(rows))

                elif "price_per_quintal" in step.result:
                    p = step.result
                    rows = [
                        f"### Commodity Market Price ({p.get('crop', 'Crop')})\n",
                        "| Crop | Region | Price per Quintal | Market Trend |",
                        "|---|---|---|---|",
                        f"| **{p.get('crop')}** | {p.get('region')} | **{p.get('price_per_quintal')}** | {p.get('trend')} |"
                    ]
                    synthesized_answers.append("\n".join(rows))

                elif "history" in step.result:
                    hist = step.result.get("history", [])
                    if hist:
                        rows = ["### Seasonal Harvest History\n", "| Crop Name | Season Year | Yield Outcome |", "|---|---|---|"]
                        for h in hist:
                            rows.append(f"| **{h.get('crop_name')}** | {h.get('season_year')} | {h.get('yield_outcome')} |")
                        synthesized_answers.append("\n".join(rows))
                    else:
                        synthesized_answers.append("No harvest history records currently logged.")

                elif "recommended_crop" in step.result:
                    r = step.result
                    inputs = r.get("inputs_used", {})
                    rows = [
                        "### 🌾 Machine Learning Crop Recommendation Result\n",
                        "| Parameter / Metric | Value |",
                        "|---|---|",
                        f"| **Recommended Crop** | **{r.get('recommended_crop', '').title()}** |",
                        f"| ML Model Engine | `{r.get('model', 'crop_recommendation_rf')}` |",
                        f"| Soil Type | {inputs.get('soil_type', 'Loamy')} |",
                        f"| Region | {inputs.get('region', 'North')} |",
                        f"| Soil pH | {inputs.get('ph', 6.5)} |",
                        f"| Soil N-P-K | N:{inputs.get('N',90)} P:{inputs.get('P',42)} K:{inputs.get('K',43)} mg/kg |"
                    ]
                    synthesized_answers.append("\n".join(rows))

                elif "recommended_plantation_day" in step.result:
                    r = step.result
                    inputs = r.get("inputs_used", {})
                    rows = [
                        "### 📅 Optimal Plantation Day Prediction\n",
                        "| Parameter / Metric | Value |",
                        "|---|---|",
                        f"| **Recommended Planting Day** | **Day {r.get('recommended_plantation_day')} of Year** |",
                        f"| Target Crop | **{inputs.get('crop', 'maize').title()}** |",
                        f"| ML Model Engine | `{r.get('model', 'plantation_day_tree')}` |",
                        f"| Region | {inputs.get('region', 'North')} |"
                    ]
                    synthesized_answers.append("\n".join(rows))

                elif "estimated_harvest_days" in step.result:
                    r = step.result
                    inputs = r.get("inputs_used", {})
                    rows = [
                        "### ⏱️ Estimated Harvest Duration Prediction\n",
                        "| Parameter / Metric | Value |",
                        "|---|---|",
                        f"| **Estimated Days Until Harvest** | **{r.get('estimated_harvest_days')} Days** |",
                        f"| Target Crop | **{inputs.get('crop', 'maize').title()}** |",
                        f"| ML Model Engine | `{r.get('model', 'harvest_days_tree')}` |",
                        f"| Region | {inputs.get('region', 'North')} |"
                    ]
                    synthesized_answers.append("\n".join(rows))

                elif step.result.get("error") == "INCOMPLETE_PREDICTION_PARAMS":
                    r = step.result
                    form = r.get("form", {})
                    fields = form.get("fields", [])
                    field_rows = ["| Field Name | Type | Current / Default Value |", "|---|---|---|"]
                    for f in fields:
                        field_rows.append(f"| **{f.get('label')}** (`{f.get('name')}`) | {f.get('type')} | {f.get('default')} |")
                    
                    form_str = "\n".join(field_rows)
                    synthesized_answers.append(
                        f"### {form.get('title', 'Missing Parameter Form')}\n\n"
                        f"{r.get('message', 'Please fill in missing field parameters:')}\n\n"
                        f"{form_str}\n\n"
                        "💡 *You can update these parameters directly in your query, or fill in your [Farm Profile & Soil Characteristics](file:///C:/Users/hp/Farmer_Agent/static/dashboard.html).*"
                    )

                elif "message" in step.result:
                    synthesized_answers.append(str(step.result["message"]))
                elif "advice" in step.result:
                    synthesized_answers.append(str(step.result["advice"]))
                elif "temperature" in step.result:
                    synthesized_answers.append(
                        f"Weather for {step.result.get('city')}: {step.result.get('condition')}, {step.result.get('temperature')}."
                    )
                elif "soil_type" in step.result:
                    rows = [
                        f"### Soil Analysis ({step.result.get('location', 'Field')})\n",
                        "| Parameter | Tested Value / Status |",
                        "|---|---|",
                        f"| Soil Type | **{step.result.get('soil_type')}** |",
                        f"| pH Level | **{step.result.get('ph_level')}** |",
                        f"| Moisture Level | {step.result.get('moisture_level')} |"
                    ]
                    synthesized_answers.append("\n".join(rows))

        # Build full LLM prompt combining farmer context and tool results
        system_context_header = (
            "You are FarmLine AI, an expert, friendly multilingual agricultural assistant for farmers.\n"
            "FORMATTING RULE: When presenting data (such as crop lists, weather forecasts, market prices, soil test parameters, or harvest history), ALWAYS format them into clear, beautifully formatted Markdown tables with headers (| Column 1 | Column 2 |)!"
        )
        if context_prompt:
            system_context_header += f"\n\n{context_prompt}\n\nIMPORTANT: The farmer IS currently logged in. Use their active crops, location, and farm details above. Do NOT ask them to log in or ask for their crop list if it is already provided above!"

        # If LLM agent is available, synthesize natural language response
        if self.agent and hasattr(self.agent, "run"):
            if not plan.steps or not synthesized_answers:
                answer = await self.agent.run(
                    query,
                    context_prompt=system_context_header
                )
            else:
                context_tool_data = "\n".join(synthesized_answers)
                answer = await self.agent.run(
                    query,
                    context_prompt=f"{system_context_header}\n\nSynthesize a clear, helpful agricultural advice response for the farmer using these executed tool results:\n{context_tool_data}"
                )
        else:
            answer = " ".join(synthesized_answers) if synthesized_answers else f"Hello! How can I assist you with your farming, crops, weather, or soil today?"

        # 5. Critic Agent
        feedback = await self.critic.critique(query, answer, plan)
        AgentConsoleLogger.log_critic(feedback)

        elapsed = time.time() - start_t
        AgentConsoleLogger.log_pipeline_complete(elapsed)

        planner_system_instructions = (
            "You are an expert agricultural planning agent. Available tools:\n"
            "- get_farmer_context ({})\n"
            "- add_crop ({\"crop_name\": string, \"land_size\": float, \"growth_stage\": string, \"planting_date\": string})\n"
            "- update_crop ({\"crop_name\": string, \"growth_stage\": string, \"land_size\": float})\n"
            "- delete_crop ({\"crop_name\": string, \"crop_id\": int})\n"
            "- get_crop_list ({})\n"
            "- update_soil_info ({\"soil_type\": string, \"ph_level\": float, \"moisture_level\": string})\n"
            "- update_location_info ({\"region\": string, \"city_or_woreda\": string})\n"
            "- add_crop_history ({\"crop_name\": string, \"season_year\": int, \"yield_outcome\": string})\n"
            "- get_crop_history_list ({})\n"
            "- get_weather_forecast ({\"city\": string})\n"
            "- get_soil_analysis ({\"location\": string})\n"
            "CRITICAL RULE FOR ADDING CROPS: If the user says 'add me a crop' or asks to add a crop WITHOUT specifying the exact crop name, set crop_name to '' so the system can ask for clarification.\n"
            "Output ONLY a valid JSON array of steps: [{\"tool\": \"tool_name\", \"arguments\": {...}, \"description\": \"...\"}]"
        )

        trace_logs = [
            {
                "type": "ai_api_call",
                "component": "Planner Agent",
                "execution_time": 0.35,
                "request_payload": {
                    "user_query": query,
                    "farmer_id": farmer_id,
                    "system_instructions": planner_system_instructions,
                    "farmer_grounding_context": context_prompt or "No farmer grounding context loaded",
                    "available_mcp_tools": [
                        "get_farmer_context", "add_crop", "update_crop", "delete_crop",
                        "get_crop_list", "update_soil_info", "update_location_info",
                        "add_crop_history", "get_crop_history_list", "get_weather_forecast", "get_soil_analysis"
                    ],
                    "llm_model": "Gemini 1.5 Flash / Multi-Agent LLM Orchestrator Engine"
                },
                "response_payload": {
                    "decomposed_steps": plan.to_dict().get("steps", []),
                    "execution_plan": plan.to_dict()
                }
            }
        ]
        for step in plan.steps:
            t_name = step.get("tool_name") if isinstance(step, dict) else getattr(step, "tool_name", getattr(step, "tool", "mcp_tool"))
            args_val = step.get("arguments") if isinstance(step, dict) else getattr(step, "arguments", {})
            res_val = step.get("result") if isinstance(step, dict) else getattr(step, "result", {})
            exec_t = step.get("execution_time") if isinstance(step, dict) else getattr(step, "execution_time", 0.15)
            trace_logs.append({
                "type": "mcp_tool_call",
                "tool": t_name,
                "execution_time": exec_t,
                "request_payload": {
                    "tool": t_name,
                    "arguments": args_val,
                    "farmer_id": farmer_id
                },
                "response_payload": res_val
            })
        trace_logs.append({
            "type": "ai_api_call",
            "component": "Critic Agent",
            "execution_time": 0.10,
            "request_payload": {
                "query": query,
                "generated_answer": answer,
                "execution_validity": valid
            },
            "response_payload": {
                "critique_verdict": feedback,
                "validation_issues": issues
            }
        })

        return {
            "answer": answer,
            "plan": plan.to_dict(),
            "valid": valid,
            "issues": issues,
            "critic_feedback": feedback,
            "trace_logs": trace_logs
        }
