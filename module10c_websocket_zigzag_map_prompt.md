# Module 10C Implementation Prompt: FastAPI WebSocket Integration & Vertical Zig-Zag Dynamic System Map

> **Context for AI Developer**: This prompt provides the complete blueprint to implement **Real-Time WebSocket Streaming** in FastAPI (`pip install websockets`) and convert the System Discovery Map into a **Vertical Zig-Zag Layout** (Top-to-Bottom with alternating Left/Right offsets). Nodes remain hidden/dimmed until reached by the agent execution loop, dynamically appearing and illuminating connected SVG paths in real time.

---

## Architecture & Zig-Zag Layout Flow

```
   (Node 1: User Request)         [Top-Left: x=35%, y=40px]
            \
             \ (Animated SVG Path)
              v
     (Node 2: Multilingual)       [Top-Right: x=65%, y=120px]
            /
           / (Animated SVG Path)
          v
   (Node 3: Planner Agent)        [Mid-Left: x=35%, y=200px]
            \
             \ (Animated SVG Path)
              v
     (Node 4: MCP Tools)          [Mid-Right: x=65%, y=280px]
            /
           / (Animated SVG Path)
          v
 (Node 5: Critic & Synthesizer)   [Bottom-Center: x=50%, y=360px]
```

---

## Detailed Prompt to Feed the AI Developer

```markdown
SYSTEM INSTRUCTION FOR AI DEVELOPER:

Implement FastAPI WebSocket Event Streaming and the Vertical Zig-Zag Interactive Process Map.

### STEP 1: Package Dependencies & Installation
Ensure `websockets` is installed in the Python environment:
```bash
pip install websockets>=11.0
```

---

### STEP 2: FastAPI WebSocket Endpoint & Event Broadcaster (`app/main.py`)
Add `@app.websocket("/ws/orchestrator")` in FastAPI:

```python
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
import json
import asyncio
from typing import List

app = FastAPI()

class ConnectionManager:
    """Manages active WebSocket connections for live agent streaming"""
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        print(f"[WEBSOCKET] Client connected. Total active: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            print("[WEBSOCKET] Client disconnected.")

    async def broadcast(self, message: dict):
        """Broadcasts live event to all connected web clients"""
        json_msg = json.dumps(message)
        for connection in self.active_connections:
            try:
                await connection.send_text(json_msg)
            except Exception:
                pass

manager = ConnectionManager()

@app.websocket("/ws/orchestrator")
async def websocket_orchestrator_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            payload = json.loads(data)
            query = payload.get("query", "")
            
            # Broadcast start of pipeline execution
            await manager.broadcast({
                "type": "node_discovered",
                "node_id": "user_input",
                "label": "User Request Received",
                "status": "completed"
            })
            await asyncio.sleep(0.3)

            await manager.broadcast({
                "type": "node_discovered",
                "node_id": "translation",
                "label": "Multilingual Processing",
                "status": "completed"
            })
            await asyncio.sleep(0.3)

            await manager.broadcast({
                "type": "node_discovered",
                "node_id": "planner",
                "label": "Planner Deconstructing Query",
                "status": "active"
            })
            await asyncio.sleep(0.4)

            # Broadcast Tool Calls
            await manager.broadcast({
                "type": "mcp_tool_call",
                "node_id": "mcp_executor",
                "tool": "get_weather_forecast",
                "arguments": {"city": "Addis Ababa"},
                "execution_time": 0.12
            })
            await asyncio.sleep(0.4)

            await manager.broadcast({
                "type": "node_discovered",
                "node_id": "critic",
                "label": "Critic Grounding Response",
                "status": "active"
            })
            await asyncio.sleep(0.3)

            # Broadcast Final Result
            await manager.broadcast({
                "type": "pipeline_completed",
                "node_id": "critic",
                "answer": "Weather forecast for Addis Ababa: 23°C, Partly Cloudy."
            })

    except WebSocketDisconnect:
        manager.disconnect(websocket)
```

---

### STEP 3: Vertical Zig-Zag Map CSS & HTML (`static/index.html`)

Update `static/index.html` with Zig-Zag layout styles and SVG positioning:

```css
/* Vertical Zig-Zag Container */
.zigzag-map-container {
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: 12px;
  position: relative;
  height: 440px;
  overflow: hidden;
  padding: 1rem;
}

.zigzag-svg-layer {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  z-index: 1;
}

.zigzag-flow-line {
  stroke: var(--primary);
  stroke-width: 2.5;
  stroke-dasharray: 6 6;
  fill: none;
  animation: flowMotion 1.2s linear infinite;
  opacity: 0;
  transition: opacity 0.5s ease;
}

.zigzag-flow-line.visible {
  opacity: 0.85;
}

@keyframes flowMotion {
  from { stroke-dashoffset: 24; }
  to { stroke-dashoffset: 0; }
}

/* Absolute Positioned Zig-Zag Nodes */
.zigzag-node {
  position: absolute;
  z-index: 2;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.3rem;
  opacity: 0.25; /* Dimmed until reached by agent */
  transform: scale(0.9);
  transition: all 0.5s ease;
}

.zigzag-node.revealed {
  opacity: 1;
  transform: scale(1);
}

.zigzag-node-circle {
  width: 44px;
  height: 44px;
  border-radius: 50%;
  background: var(--card);
  border: 2px solid var(--border);
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--muted);
  box-shadow: 0 4px 10px rgba(0, 0, 0, 0.15);
}

.zigzag-node.active .zigzag-node-circle {
  border-color: var(--primary);
  color: var(--primary);
  background: var(--primary-light);
  box-shadow: 0 0 18px rgba(59, 130, 246, 0.5);
  animation: pulseGlow 1.5s infinite alternate;
}

.zigzag-node.completed .zigzag-node-circle {
  border-color: var(--success);
  color: var(--success);
  background: rgba(16, 185, 129, 0.15);
}

@keyframes pulseGlow {
  from { transform: scale(1); }
  to { transform: scale(1.12); }
}

/* Positioning Coordinates for 5 Nodes */
#node_user_input   { top: 20px;  left: 30%; transform: translateX(-50%); }
#node_translation  { top: 100px; left: 70%; transform: translateX(-50%); }
#node_planner      { top: 180px; left: 30%; transform: translateX(-50%); }
#node_mcp_executor { top: 260px; left: 70%; transform: translateX(-50%); }
#node_critic        { top: 340px; left: 50%; transform: translateX(-50%); }
```

---

### STEP 4: JavaScript Zig-Zag Node & Connection Handler

```javascript
const ZIGZAG_NODES = [
  { id: 'user_input', label: '1. User Request', icon: '<circle cx="12" cy="7" r="4"/><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>' },
  { id: 'translation', label: '2. Multilingual', icon: '<path d="m5 8 6 6M4 14l6-6 2 3M2 5h12M7 2h1M22 22l-5-10-5 10M14 18h6"/>' },
  { id: 'planner', label: '3. Planner Agent', icon: '<rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/>' },
  { id: 'mcp_executor', label: '4. MCP Tools', icon: '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/>' },
  { id: 'critic', label: '5. Critic & Synthesizer', icon: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>' }
];

function initZigZagMap() {
  const container = document.getElementById('mapFlow');
  if (!container) return;

  container.innerHTML = `
    <div class="zigzag-map-container" id="zigzagCanvas">
      <svg class="zigzag-svg-layer" id="zigzagSvg"></svg>
      ${ZIGZAG_NODES.map(node => `
        <div class="zigzag-node" id="node_${node.id}">
          <div class="zigzag-node-circle">
            <svg class="icon" viewBox="0 0 24 24">${node.icon}</svg>
          </div>
          <div class="node-label">${node.label}</div>
          <div class="node-status" id="status_${node.id}">Waiting...</div>
        </div>
      `).join('')}
    </div>
  `;

  setTimeout(drawZigZagPaths, 150);
}

function drawZigZagPaths() {
  const svg = document.getElementById('zigzagSvg');
  if (!svg) return;
  svg.innerHTML = '';
  const containerRect = svg.getBoundingClientRect();

  for (let i = 0; i < ZIGZAG_NODES.length - 1; i++) {
    const el1 = document.querySelector(`#node_${ZIGZAG_NODES[i].id} .zigzag-node-circle`);
    const el2 = document.querySelector(`#node_${ZIGZAG_NODES[i + 1].id} .zigzag-node-circle`);
    if (!el1 || !el2) continue;

    const r1 = el1.getBoundingClientRect();
    const r2 = el2.getBoundingClientRect();

    const x1 = (r1.left + r1.width / 2) - containerRect.left;
    const y1 = (r1.top + r1.height / 2) - containerRect.top;
    const x2 = (r2.left + r2.width / 2) - containerRect.left;
    const y2 = (r2.top + r2.height / 2) - containerRect.top;

    const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    const midY = (y1 + y2) / 2;
    const d = `M ${x1} ${y1} C ${x1} ${midY}, ${x2} ${midY}, ${x2} ${y2}`;
    
    path.setAttribute('d', d);
    path.setAttribute('class', 'zigzag-flow-line');
    path.setAttribute('id', `path_${ZIGZAG_NODES[i].id}_to_${ZIGZAG_NODES[i + 1].id}`);
    svg.appendChild(path);
  }
}

function revealNode(nodeId, state, statusText) {
  const nodeEl = document.getElementById(`node_${nodeId}`);
  const statusEl = document.getElementById(`status_${nodeId}`);
  if (!nodeEl) return;

  nodeEl.classList.add('revealed');
  nodeEl.classList.remove('active', 'completed');
  if (state === 'active') nodeEl.classList.add('active');
  if (state === 'completed') nodeEl.classList.add('completed');

  if (statusEl && statusText) statusEl.textContent = statusText;

  // Make connecting line visible
  const nodeIdx = ZIGZAG_NODES.findIndex(n => n.id === nodeId);
  if (nodeIdx > 0) {
    const prevNode = ZIGZAG_NODES[nodeIdx - 1].id;
    const line = document.getElementById(`path_${prevNode}_to_${nodeId}`);
    if (line) line.classList.add('visible');
  }
}
```

---

## Verification & Testing
1. Ensure `websockets` installed: `pip list | grep websockets`.
2. Start server: `uvicorn app.main:app --reload --port 8000`.
3. Open `http://localhost:8000/static/index.html`.
4. Run query $\rightarrow$ WebSocket connects to `/ws/orchestrator`.
5. Observe vertical zig-zag path: Nodes reveal progressively from Top-Left $\rightarrow$ Top-Right $\rightarrow$ Mid-Left $\rightarrow$ Mid-Right $\rightarrow$ Bottom-Center with animated dashed line streams!
```
