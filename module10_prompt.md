# Module 10 Detailed Implementation Prompt: Dynamic WebSocket System Map & Frontend Design System

> **Context for AI Developer**: This prompt provides the complete specification and HTML/CSS/JS code blueprint to build the **Frontend Design System**, **Real-Time WebSocket Visualizer**, **Dynamic On-The-Fly System Map**, and **Top AI/Tool Interaction Trace Inspector**.

---

## Design System Principles
1. **No Emojis**: Replace all emojis across frontend and backend text responses with crisp, scalable SVG outline vector icons (`stroke="currentColor" stroke-width="2"`).
2. **Light & Dark Mode Switcher**: Built-in CSS custom properties (`:root` tokens) supporting seamless switching between Light Mode (`#f8fafc`) and Dark Mode (`#090d16`).
3. **Dynamic Node Discovery Map**: Starts as a clean canvas; nodes are instantiated and wired on-the-fly as `node_discovered` events stream over WebSockets.
4. **Top AI & Tool Interaction Trace List**: Summarizes LLM calls and MCP tool calls in a top list with 1-click **Inspect JSON** payload inspection modals.
5. **Formatted HTML Output Parser**: Parses markdown lines into structured key-value HTML grid cards and colored status pills.

---

## Detailed Prompt to Feed the AI Developer

```markdown
SYSTEM INSTRUCTION FOR AI DEVELOPER:

Implement Module 10: Real-Time Dynamic System Map & Frontend Design System (`index.html`).

### Complete `index.html` Code Implementation:

```html
<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Farmer AI System | Dynamic Process Visualizer</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
  <style>
    :root {
      --bg: #f8fafc; --card: #ffffff; --border: #e2e8f0; --text: #0f172a; --muted: #64748b;
      --primary: #2563eb; --primary-light: #dbeafe; --success: #059669; --warning: #d97706; --danger: #dc2626;
    }
    [data-theme="dark"] {
      --bg: #090d16; --card: #111827; --border: #1f2937; --text: #f9fafb; --muted: #9ca3af;
      --primary: #3b82f6; --primary-light: rgba(59, 130, 246, 0.15); --success: #10b981; --warning: #f59e0b; --danger: #ef4444;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body { font-family: 'Inter', sans-serif; background: var(--bg); color: var(--text); padding: 1.5rem; display: flex; flex-direction: column; gap: 1.25rem; }
    .icon { width: 18px; height: 18px; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; fill: none; }
    
    header { display: flex; justify-content: space-between; align-items: center; background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 1rem 1.5rem; }
    .btn { background: var(--bg); border: 1px solid var(--border); color: var(--text); padding: 0.55rem 1rem; border-radius: 8px; font-size: 0.85rem; font-weight: 500; cursor: pointer; display: inline-flex; align-items: center; gap: 0.4rem; }
    .btn-primary { background: var(--primary); color: #fff; border: none; }

    /* Top AI & Tool Interaction List */
    .mcp-panel { background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 1.25rem; }
    .interaction-list { display: flex; flex-direction: column; gap: 0.5rem; max-height: 200px; overflow-y: auto; margin-top: 0.75rem; }
    .interaction-item { background: var(--bg); border: 1px solid var(--border); border-radius: 8px; padding: 0.6rem 1rem; display: flex; justify-content: space-between; align-items: center; font-size: 0.85rem; }

    .layout { display: grid; grid-template-columns: 1fr 420px; gap: 1.25rem; }
    .card { background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 1.25rem; display: flex; flex-direction: column; gap: 1rem; }
    
    textarea, input { width: 100%; background: var(--bg); border: 1px solid var(--border); border-radius: 8px; padding: 0.75rem; color: var(--text); font-family: inherit; }
    
    /* Dynamic System Discovery Map */
    .map-canvas { background: var(--bg); border: 1px solid var(--border); border-radius: 10px; padding: 1.25rem; min-height: 260px; display: flex; flex-direction: column; gap: 0.75rem; }
    .node-card { background: var(--card); border: 1.5px solid var(--primary); border-radius: 10px; padding: 0.85rem 1rem; display: flex; justify-content: space-between; align-items: center; animation: slideIn 0.3s; }
    @keyframes slideIn { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }

    /* Modal Overlay */
    .modal-overlay { position: fixed; top: 0; left: 0; right: 0; bottom: 0; background: rgba(15,23,42,0.6); backdrop-filter: blur(4px); display: flex; align-items: center; justify-content: center; opacity: 0; pointer-events: none; transition: opacity 0.25s; }
    .modal-overlay.open { opacity: 1; pointer-events: auto; }
    .modal-box { background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 1.5rem; max-width: 540px; width: 90%; display: flex; flex-direction: column; gap: 1rem; }
    .code-box { background: var(--bg); border: 1px solid var(--border); border-radius: 8px; padding: 0.8rem; font-family: 'JetBrains Mono', monospace; font-size: 0.8rem; color: var(--primary); white-space: pre-wrap; max-height: 240px; overflow-y: auto; }
  </style>
</head>
<body>

  <header>
    <div style="display:flex; align-items:center; gap:0.75rem;">
      <svg class="icon" viewBox="0 0 24 24"><path d="M12 2v20M2 12h20"/></svg>
      <h2>Farmer AI System | Live Process Stream</h2>
    </div>
    <button class="btn" onclick="toggleTheme()"><span id="themeLabel">Dark Mode</span></button>
  </header>

  <!-- Top Trace Inspector Panel -->
  <div class="mcp-panel">
    <div style="display:flex; justify-content:space-between; align-items:center;">
      <div style="font-weight:600;"><svg class="icon" viewBox="0 0 24 24"><path d="M4 6h16M4 12h16M4 18h16"/></svg> AI & Tool Interaction Trace List</div>
      <span id="traceCount" style="font-size:0.8rem; color:var(--muted);">0 interactions</span>
    </div>
    <div class="interaction-list" id="traceList">
      <div style="font-size:0.85rem; color:var(--muted);">No interactions logged yet. Submit a query to view traces.</div>
    </div>
  </div>

  <div class="layout">
    <div class="card">
      <div style="font-weight:600;"><svg class="icon" viewBox="0 0 24 24"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg> Farmer AI Interface</div>
      <textarea id="queryInput" rows="3" placeholder="Enter query (e.g. What is the weather for my corn field?)"></textarea>
      <button class="btn btn-primary" onclick="submitQuery()">Execute Agent Pipeline</button>
      <div id="outputBox" style="background:var(--bg); border:1px solid var(--border); border-radius:8px; padding:1rem; font-size:0.9rem; margin-top:0.5rem;">Ready...</div>
    </div>

    <!-- Dynamic Node Discovery Map -->
    <div class="card">
      <div style="font-weight:600;"><svg class="icon" viewBox="0 0 24 24"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/></svg> Dynamic System Process Map</div>
      <div class="map-canvas" id="mapFlow">
        <div style="text-align:center; color:var(--muted); font-size:0.85rem; padding:2rem 0;">System map clean. Run a query to discover process nodes live.</div>
      </div>
    </div>
  </div>

  <!-- JSON Inspector Modal -->
  <div class="modal-overlay" id="jsonModal">
    <div class="modal-box">
      <div style="font-weight:600;">Detailed Payload Inspector</div>
      <div class="code-box" id="jsonContent">Loading...</div>
      <button class="btn" onclick="closeJsonModal()">Close</button>
    </div>
  </div>

  <script>
    let ws = null;
    let traces = [];

    document.addEventListener('DOMContentLoaded', () => { initWebSocket(); });

    function toggleTheme() {
      const current = document.documentElement.getAttribute('data-theme') || 'dark';
      const next = current === 'dark' ? 'light' : 'dark';
      document.documentElement.setAttribute('data-theme', next);
      document.getElementById('themeLabel').textContent = next === 'dark' ? 'Dark Mode' : 'Light Mode';
    }

    function initWebSocket() {
      const wsUrl = `ws://${window.location.host}/ws/orchestrator`;
      try {
        ws = new WebSocket(wsUrl);
        ws.onmessage = (e) => handleEvent(JSON.parse(e.data));
      } catch (err) {}
    }

    function handleEvent(msg) {
      if (msg.type === 'node_discovered') { renderNode(msg); }
      else if (msg.type === 'mcp_tool_call' || msg.type === 'ai_api_call') { logTrace(msg); }
      else if (msg.type === 'pipeline_completed') { document.getElementById('outputBox').textContent = msg.answer; }
    }

    function renderNode(msg) {
      const map = document.getElementById('mapFlow');
      if (map.children[0]?.textContent.includes('clean')) map.innerHTML = '';
      if (!document.getElementById(`node_${msg.node_id}`)) {
        const div = document.createElement('div');
        div.id = `node_${msg.node_id}`;
        div.className = 'node-card';
        div.innerHTML = `<div><strong>${msg.label}</strong><br><small style="color:var(--muted)">Discovered Node</small></div>`;
        map.appendChild(div);
      }
    }

    function logTrace(msg) {
      traces.unshift(msg);
      document.getElementById('traceCount').textContent = `${traces.length} interactions`;
      document.getElementById('traceList').innerHTML = traces.map((t, idx) => `
        <div class="interaction-item">
          <div><strong>${t.tool || t.component || 'Process'}</strong> (${t.type})</div>
          <button class="btn" style="padding:0.2rem 0.5rem; font-size:0.75rem;" onclick="inspectJson(${idx})">Inspect JSON</button>
        </div>
      `).join('');
    }

    function inspectJson(idx) {
      document.getElementById('jsonContent').textContent = JSON.stringify(traces[idx], null, 2);
      document.getElementById('jsonModal').classList.add('open');
    }
    function closeJsonModal() { document.getElementById('jsonModal').classList.remove('open'); }

    function submitQuery() {
      const q = document.getElementById('queryInput').value;
      document.getElementById('mapFlow').innerHTML = '';
      document.getElementById('outputBox').textContent = 'Orchestrating...';
      if (ws && ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify({ action: 'ask', query: q }));
    }
  </script>
</body>
</html>
```

---

## Verification & Testing
1. Open `http://localhost:8002/ui` in browser.
2. Observe clean Light & Dark theme toggle with SVG outline icons.
3. Submit query: Nodes instantiate on the fly on the Dynamic Process Map.
4. Top Trace Inspector updates with LLM & Tool calls; click **Inspect JSON** to view raw payloads.
```
