import json
import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.core.base_agent import BaseAgent
from app.services.translation_service import TranslationService
from app.core.agent_orchestrator import AgentOrchestrator

router = APIRouter(tags=["websocket"])

agent = BaseAgent()
translator = TranslationService(agent)
orchestrator = AgentOrchestrator(agent_service=agent)


@router.websocket("/ws/orchestrator")
async def websocket_orchestrator(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            data_text = await websocket.receive_text()
            try:
                msg = json.loads(data_text)
            except Exception:
                msg = {"query": data_text}

            query = msg.get("query", data_text)

            # Event emitter helper
            async def emit_event(event_dict: dict):
                try:
                    await websocket.send_text(json.dumps(event_dict))
                except Exception:
                    pass

            # 1. Discover Zig-Zag Process Nodes on the fly
            nodes = [
                {"node_id": "user_input", "label": "1. User Request", "status": "completed"},
                {"node_id": "translation", "label": "2. Multilingual", "status": "completed"},
                {"node_id": "planner", "label": "3. Planner Agent", "status": "active"},
                {"node_id": "mcp_executor", "label": "4. MCP Tools", "status": "standby"},
                {"node_id": "critic", "label": "5. Critic & Synthesizer", "status": "standby"},
            ]

            for node in nodes:
                await emit_event({
                    "type": "node_discovered",
                    "node_id": node["node_id"],
                    "label": node["label"],
                    "status": node.get("status", "active")
                })
                await asyncio.sleep(0.05)

            # 2. Run Pipeline with live event emission
            pipeline_res = await orchestrator.run_pipeline(query, emit_event=emit_event)

            # 3. Send pipeline completion message
            await emit_event({
                "type": "pipeline_completed",
                "answer": pipeline_res.get("answer", "Query processed."),
                "plan": pipeline_res.get("plan", {})
            })

    except WebSocketDisconnect:
        print("[WEBSOCKET] Client disconnected from /ws/orchestrator")
