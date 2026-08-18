import uuid
import time
from typing import Dict, Any, Optional, Tuple

MODIFYING_TOOLS = {
    "add_crop", "update_crop", "delete_crop",
    "update_soil_info", "update_location_info", "add_crop_history",
    "add_user_location", "delete_user_location",
    "add_farmer_record", "update_farmer_record", "delete_farmer_record",
    "create_order", "cancel_order"
}


class HITLGate:
    """Manages Human-in-the-Loop approvals and Clarification Gates."""

    def __init__(self, confidence_threshold: float = 0.75):
        self.confidence_threshold = confidence_threshold
        self.pending_actions: Dict[str, Dict[str, Any]] = {}
        self.pending_clarifications: Dict[str, Dict[str, Any]] = {}

    def inspect_request(
        self,
        query: str,
        tool_name: Optional[str] = None,
        arguments: Optional[dict] = None,
        confidence_score: float = 0.90,
        bypass_hitl: bool = False
    ) -> Tuple[str, Optional[Dict[str, Any]]]:
        """
        Determines routing decision:
        - 'EXECUTE': High confidence read-only action or approved bypass.
        - 'HITL_APPROVAL': Modifying CRUD action (POST/PUT/DELETE) or low confidence.
        - 'CLARIFICATION': Missing vital parameters (e.g. target crop or city).
        """
        if bypass_hitl:
            return "EXECUTE", None

        if arguments is None:
            arguments = {}

        query_lower = query.lower() if query else ""

        # 1. Parameter Clarification Check (Must evaluate BEFORE modifying approval)
        crop_val = str(arguments.get("crop_name") or "").strip().lower()
        is_suggested_query = any(w in query_lower for w in ["suggested", "recommended", "recommendation", "previous", "earlier", "list you", "you suggested", "you recommended"])
        
        # Check if a specific crop name is already provided in arguments or in query parentheses
        has_crop_spec = bool(crop_val and crop_val not in ["crop", "general crop", "null", "none", "n/a", ""]) or "(" in query_lower

        if not is_suggested_query and not has_crop_spec:
            if tool_name == "add_crop" or ("add" in query_lower and "crop" in query_lower and not any(w in query_lower for w in ["list", "history", "view"])):
                clarify_id = f"clr_{uuid.uuid4().hex[:8]}"
                clarify_data = {
                    "clarify_id": clarify_id,
                    "query": query,
                    "prompt": "Which crop would you like to add to your active field inventory?",
                    "missing_param": "crop_name",
                    "timestamp": time.time()
                }
                self.pending_clarifications[clarify_id] = clarify_data
                return "CLARIFICATION", clarify_data

        if tool_name in ["get_weather_forecast", "add_user_location"] and not arguments.get("city"):
            clarify_id = f"clr_{uuid.uuid4().hex[:8]}"
            clarify_data = {
                "clarify_id": clarify_id,
                "query": query,
                "prompt": "Which city or woreda location is this field in?",
                "missing_param": "city",
                "timestamp": time.time()
            }
            self.pending_clarifications[clarify_id] = clarify_data
            return "CLARIFICATION", clarify_data

        # 1b. ML Recommendation Form Interception Check (what to plant, when to plant, when to harvest)
        is_pred_query = any(phrase in query_lower for phrase in [
            "what crop", "which crop", "what should i plant", "recommend a crop", "crop recommendation",
            "when to plant", "when should i plant", "plantation day", "planting day",
            "when to harvest", "days to harvest", "harvest day", "harvest duration"
        ])
        is_pred_tool = tool_name in ["crop_recommendation_tool", "plantation_day_tool", "harvest_days_tool"]

        if (is_pred_tool or is_pred_query) and not bypass_hitl:
            target_tool = tool_name or (
                "crop_recommendation_tool" if any(phrase in query_lower for phrase in ["what crop", "which crop", "what should i plant", "recommend a crop", "crop recommendation"])
                else ("plantation_day_tool" if any(phrase in query_lower for phrase in ["when to plant", "when should i plant", "plantation day", "planting day"])
                else "harvest_days_tool")
            )

            # Prepare complete parameters form table with default fallbacks for missing fields
            args_copy = dict(arguments)
            if "N" not in args_copy or args_copy["N"] is None: args_copy["N"] = 90.0
            if "P" not in args_copy or args_copy["P"] is None: args_copy["P"] = 42.0
            if "K" not in args_copy or args_copy["K"] is None: args_copy["K"] = 43.0
            if "temperature" not in args_copy or args_copy["temperature"] is None: args_copy["temperature"] = 20.8
            if "humidity" not in args_copy or args_copy["humidity"] is None: args_copy["humidity"] = 82.0
            if "ph" not in args_copy or args_copy["ph"] is None: args_copy["ph"] = 6.5
            if "rainfall" not in args_copy or args_copy["rainfall"] is None: args_copy["rainfall"] = 202.9
            if "soil_type" not in args_copy or args_copy["soil_type"] is None: args_copy["soil_type"] = "Loamy"
            if "region" not in args_copy or args_copy["region"] is None: args_copy["region"] = "North"

            if target_tool in ["plantation_day_tool", "harvest_days_tool"]:
                if "crop" not in args_copy or not args_copy["crop"]:
                    args_copy["crop"] = "maize"

            action_id = f"act_{uuid.uuid4().hex[:8]}"
            tool_title = target_tool.replace("_", " ").title()
            action_data = {
                "action_id": action_id,
                "tool": target_tool,
                "arguments": args_copy,
                "query": query,
                "reason": f"📋 Field Parameters Form: Please review and complete your field parameters for the {tool_title} model below:",
                "prompt": f"Please verify or adjust your field parameters before executing {tool_title}:",
                "timestamp": time.time()
            }
            self.pending_actions[action_id] = action_data
            return "HITL_APPROVAL", action_data

        # 2. Modifying Action Check (POST, PUT, DELETE actions always require confirmation)
        is_modifying_query = any(w in query_lower for w in ["add", "insert", "create", "update", "modify", "change", "delete", "remove", "cancel"])
        is_modifying_tool = tool_name in MODIFYING_TOOLS

        if is_modifying_tool or (is_modifying_query and tool_name and tool_name != "get_crop_list"):
            target_tool = tool_name or ("add_crop" if "add" in query_lower else ("delete_crop" if "delete" in query_lower else "update_location_info"))
            action_id = f"act_{uuid.uuid4().hex[:8]}"

            crop_name = arguments.get("crop_name", "Teff")
            region = arguments.get("region", "Oromia")
            woreda = arguments.get("city_or_woreda", "Adama")

            if target_tool == "add_crop":
                reason = f"Allow creating/adding new crop record '{crop_name}' ({arguments.get('land_size', 1.0)} ha) to inventory?"
            elif target_tool == "update_crop":
                reason = f"Allow updating crop record '{crop_name}' parameters in database?"
            elif target_tool == "delete_crop":
                reason = f"Allow deleting crop record '{crop_name}' from your field inventory?"
            elif target_tool == "update_location_info":
                reason = f"Allow updating farm field location to Region '{region}', Woreda '{woreda}'?"
            elif target_tool == "update_soil_info":
                reason = f"Allow updating soil profile information for your farm field?"
            else:
                reason = f"Allow executing POST/PUT action '{target_tool}' with specified parameters?"

            action_data = {
                "action_id": action_id,
                "tool": target_tool,
                "arguments": arguments,
                "query": query,
                "reason": reason,
                "prompt": reason,
                "timestamp": time.time()
            }
            self.pending_actions[action_id] = action_data
            return "HITL_APPROVAL", action_data

        # 3. Low Confidence Check
        if confidence_score < self.confidence_threshold:
            action_id = f"act_{uuid.uuid4().hex[:8]}"
            t_name = tool_name or "execute_action"

            if t_name == "add_crop":
                c_name = arguments.get("crop_name", "Crop")
                reason = f"Allow adding new crop '{c_name}' to your field inventory?"
            elif t_name == "get_crop_list":
                reason = "Allow fetching the list of your active crops from database?"
            elif t_name == "update_crop":
                c_name = arguments.get("crop_name", "Crop")
                reason = f"Allow updating growth stage and details for crop '{c_name}'?"
            elif t_name == "delete_crop":
                c_name = arguments.get("crop_name", "Crop")
                reason = f"Allow deleting crop record '{c_name}' from inventory?"
            elif t_name == "get_weather_forecast":
                city = arguments.get("city", "your region")
                reason = f"Allow getting weather forecast for '{city}'?"
            elif t_name == "get_soil_analysis":
                reason = "Allow performing soil analysis for your primary field?"
            else:
                reason = f"Allow executing tool action '{t_name}'?"

            action_data = {
                "action_id": action_id,
                "tool": t_name,
                "arguments": arguments,
                "query": query,
                "reason": reason,
                "prompt": reason,
                "timestamp": time.time()
            }
            self.pending_actions[action_id] = action_data
            return "HITL_APPROVAL", action_data

        return "EXECUTE", None

    def confirm_action(self, action_id: str, approved: bool, updated_arguments: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        """Approve or reject a pending action at HITL Gate with optional user-edited parameters."""
        if action_id not in self.pending_actions:
            return None

        action = self.pending_actions.pop(action_id)
        if approved and updated_arguments and isinstance(updated_arguments, dict):
            if isinstance(action.get("arguments"), dict):
                action["arguments"].update(updated_arguments)
            else:
                action["arguments"] = updated_arguments

        action["approved"] = approved
        action["decision_at"] = time.time()
        return action

    def provide_clarification(self, clarify_id: str, provided_value: str) -> Optional[Dict[str, Any]]:
        """Provides missing parameter value to resolve a clarification gate."""
        if clarify_id not in self.pending_clarifications:
            return None

        clarify_item = self.pending_clarifications.pop(clarify_id)
        clarify_item["provided_value"] = provided_value
        clarify_item["resolved_at"] = time.time()
        return clarify_item
