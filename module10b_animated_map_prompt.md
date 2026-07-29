# Module 10B Implementation Prompt: Animated SVG System Map & Rich Tool Trace Inspector

> **Context for AI Developer**: This prompt specifies how to build an **Animated SVG Interactive System Map** and a **Rich Tool Trace Inspector** for the Farmer System frontend (`index.html`). It replaces list-based system maps with compact circular graph nodes connected by animated dotted SVG line streams, and provides an expandable trace panel showing tool names, execution status, latency, and pretty-printed JSON payloads.

---

## Visual Architecture & UI Enhancements

```
[ Top Tool & AI Trace Panel ]
  +-----------------------------------------------------------------------+
  | [M] get_weather_forecast  (Success | 120ms)     [v Expand JSON]       |
  |  +-----------------------------------------------------------------+  |
  |  | { "tool": "get_weather_forecast", "city": "Addis Ababa", ... }   |  |
  |  +-----------------------------------------------------------------+  |
  | [A] Planner LLM           (Completed | 450ms)   [v Expand JSON]       |
  +-----------------------------------------------------------------------+

[ Live Animated Graph Canvas ]
     (1. User) ..... (2. Planner) ..... (3. Router) ..... (4. MCP Tools) ..... (5. Critic)
        O ------------> O ------------> O ------------> O ------------> O
             (Animated Dashed Line & Moving Particle Motion Stream)
```

---

## Detailed Prompt to Feed the AI Developer

```markdown
SYSTEM INSTRUCTION FOR AI DEVELOPER:

Implement the Animated SVG Interactive System Map and Rich Expandable Tool Trace Inspector for `index.html`.

### KEY SPECIFICATIONS:
1. **Compact Circular Node System Map**:
   - Nodes must be compact circles ($\approx 44\text{px} \times 44\text{px}$) containing crisp SVG outline icons.
   - Nodes are connected by animated dotted/dashed SVG bezier curves or lines (`stroke-dasharray="6,6"`).
   - Motion Effect: Animate `stroke-dashoffset` using standard CSS `@keyframes` to create the visual impression of real-time particle movement from step to step as the agent pipeline executes.
2. **Rich Tool & AI Trace Inspector**:
   - Lists used MCP tools and AI API calls at the top of the interface.
   - Shows badge pills for tool names, call status (`completed`, `failed`, `executing`), and execution latency in milliseconds.
   - Each item includes an inline expandable drawer to view formatted, pretty-printed JSON request/response payloads with one click.
3. **No External Libraries**: Pure Vanilla HTML5, CSS3 SVG animations, and Javascript without heavy external graph libraries.

---

### STEP 1: SVG Animation CSS System (`static/style.css` or `<style>` block)

Add CSS for circular nodes, animated dotted SVG connections, and expandable JSON drawers:

```css
/* Real-Time Flow Map Container */
.map-canvas-container {
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 1rem;
  position: relative;
  min-height: 220px;
  overflow: hidden;
}

/* SVG Flow Canvas overlay */
.flow-svg-layer {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
}

/* Dotted animated flow lines */
.flow-line {
  stroke: var(--primary);
  stroke-width: 2;
  stroke-dasharray: 6 6;
  fill: none;
  animation: flowMotion 1.5s linear infinite;
  opacity: 0.7;
}

@keyframes flowMotion {
  from { stroke-dashoffset: 24; }
  to { stroke-dashoffset: 0; }
}

/* Compact Circular Graph Nodes */
.nodes-flex-layout {
  display: flex;
  justify-content: space-around;
  align-items: center;
  position: relative;
  z-index: 2;
  height: 180px;
}

.graph-node {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.4rem;
  transition: transform 0.3s ease;
}

.node-circle {
  width: 46px;
  height: 46px;
  border-radius: 50%;
  background: var(--card);
  border: 2px solid var(--border);
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--muted);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
  transition: all 0.3s ease;
}

.graph-node.active .node-circle {
  border-color: var(--primary);
  color: var(--primary);
  background: var(--primary-light);
  box-shadow: 0 0 16px rgba(59, 130, 246, 0.4);
  transform: scale(1.1);
}

.graph-node.completed .node-circle {
  border-color: var(--success);
  color: var(--success);
  background: rgba(16, 185, 129, 0.15);
}

.node-label {
  font-size: 0.75rem;
  font-weight: 600;
  color: var(--text);
  text-align: center;
  white-space: nowrap;
}

.node-status {
  font-size: 0.68rem;
  color: var(--muted);
}

/* Expandable Tool Trace Drawer */
.trace-card {
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: 8px;
  margin-bottom: 0.5rem;
  overflow: hidden;
  transition: border-color 0.2s;
}

.trace-header {
  padding: 0.65rem 0.9rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
  cursor: pointer;
  background: var(--bg);
}

.trace-header:hover {
  background: var(--card);
}

.trace-badge {
  font-size: 0.72rem;
  padding: 0.2rem 0.5rem;
  border-radius: 4px;
  font-weight: 600;
}
.badge-mcp { background: rgba(59, 130, 246, 0.15); color: var(--primary); }
.badge-ai { background: rgba(168, 85, 247, 0.15); color: #a855f7; }

.trace-json-drawer {
  display: none;
  padding: 0.8rem;
  background: #090d16;
  border-top: 1px solid var(--border);
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.78rem;
  color: #38bdf8;
  white-space: pre-wrap;
  max-height: 220px;
  overflow-y: auto;
}

.trace-json-drawer.open {
  display: block;
}
```

---

### STEP 2: SVG Pipeline Canvas & Dynamic Node Mapper (`index.html` JS)

Replace plain node appending with dynamic SVG path calculation & step node updates:

```javascript
// Dynamic System Node Registry & Render Loop
const PIPELINE_NODES = [
  { id: 'user_input', label: 'User Request', icon: '<circle cx="12" cy="7" r="4"/><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>' },
  { id: 'translation', label: 'Multilingual', icon: '<path d="m5 8 6 6M4 14l6-6 2 3M2 5h12M7 2h1M22 22l-5-10-5 10M14 18h6"/>' },
  { id: 'planner', label: 'Planner Agent', icon: '<rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/>' },
  { id: 'mcp_executor', label: 'MCP Tools', icon: '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/>' },
  { id: 'critic', label: 'Critic & Synthesizer', icon: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>' }
];

function initAnimatedMap() {
  const container = document.getElementById('mapFlow');
  container.innerHTML = `
    <div class="map-canvas-container">
      <svg class="flow-svg-layer" id="svgFlowLayer"></svg>
      <div class="nodes-flex-layout" id="nodesContainer"></div>
    </div>
  `;

  const nodesContainer = document.getElementById('nodesContainer');
  nodesContainer.innerHTML = PIPELINE_NODES.map(node => `
    <div class="graph-node" id="node_${node.id}">
      <div class="node-circle">
        <svg class="icon" viewBox="0 0 24 24">${node.icon}</svg>
      </div>
      <div class="node-label">${node.label}</div>
      <div class="node-status" id="status_${node.id}">Standby</div>
    </div>
  `).join('');

  setTimeout(drawConnectingFlowLines, 100);
}

function drawConnectingFlowLines() {
  const svg = document.getElementById('svgFlowLayer');
  if (!svg) return;
  svg.innerHTML = '';

  const circles = document.querySelectorAll('.node-circle');
  if (circles.length < 2) return;

  const containerRect = svg.getBoundingClientRect();

  for (let i = 0; i < circles.length - 1; i++) {
    const r1 = circles[i].getBoundingClientRect();
    const r2 = circles[i + 1].getBoundingClientRect();

    const x1 = (r1.left + r1.width / 2) - containerRect.left;
    const y1 = (r1.top + r1.height / 2) - containerRect.top;
    const x2 = (r2.left + r2.width / 2) - containerRect.left;
    const y2 = (r2.top + r2.height / 2) - containerRect.top;

    const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    const d = `M ${x1} ${y1} C ${x1 + 30} ${y1 - 20}, ${x2 - 30} ${y2 - 20}, ${x2} ${y2}`;
    path.setAttribute('d', d);
    path.setAttribute('class', 'flow-line');
    svg.appendChild(path);
  }
}

function updateNodeState(nodeId, state, statusText) {
  const nodeEl = document.getElementById(`node_${nodeId}`);
  const statusEl = document.getElementById(`status_${nodeId}`);
  if (!nodeEl) return;

  nodeEl.classList.remove('active', 'completed');
  if (state === 'active') nodeEl.classList.add('active');
  if (state === 'completed') nodeEl.classList.add('completed');

  if (statusEl && statusText) statusEl.textContent = statusText;
}
```

---

### STEP 3: Rich Expandable Tool Trace Renderer (`index.html` JS)

```javascript
let traceLog = [];

function logTrace(eventData) {
  traceLog.unshift(eventData);
  const countEl = document.getElementById('traceCount');
  if (countEl) countEl.textContent = `${traceLog.length} interactions logged`;

  const listEl = document.getElementById('traceList');
  listEl.innerHTML = traceLog.map((item, idx) => {
    const isMcp = item.type === 'mcp_tool_call' || item.type === 'mcp_tool_result';
    const title = item.tool || item.component || item.type;
    const latency = item.execution_time ? `${(item.execution_time * 1000).toFixed(0)}ms` : '';
    const badgeClass = isMcp ? 'badge-mcp' : 'badge-ai';
    const badgeText = isMcp ? 'MCP Tool' : 'AI API Call';

    return `
      <div class="trace-card">
        <div class="trace-header" onclick="toggleTraceDrawer(${idx})">
          <div style="display:flex; align-items:center; gap:0.5rem;">
            <span class="trace-badge ${badgeClass}">${badgeText}</span>
            <strong>${title}</strong>
          </div>
          <div style="display:flex; align-items:center; gap:0.6rem;">
            <span style="font-size:0.75rem; color:var(--muted);">${latency}</span>
            <span style="font-size:0.75rem; color:var(--primary);">▼ Details</span>
          </div>
        </div>
        <div class="trace-json-drawer" id="traceDrawer_${idx}">${escapeHtml(JSON.stringify(item, null, 2))}</div>
      </div>
    `;
  }).join('');
}

function toggleTraceDrawer(idx) {
  const drawer = document.getElementById(`traceDrawer_${idx}`);
  if (drawer) drawer.classList.toggle('open');
}

function escapeHtml(str) {
  return str.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}
```

---

## Verification & UX Test
1. Refresh `http://localhost:8000/static/index.html`.
2. See 5 compact circular graph nodes connected by animated dotted SVG lines.
3. Run query $\rightarrow$ Particles animate along SVG paths, illuminating each node as execution progresses.
4. Top Trace Panel populates with MCP tools $\rightarrow$ Click any trace item to expand inline formatted JSON details.
```
