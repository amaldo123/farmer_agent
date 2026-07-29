# Master Integration Prompt: Farmer Agentic AI System

This document is a master specification and prompt guide for integrating an advanced, production-grade AI Agentic Workflow into an existing **Farmer Agent System**. It is structured into **modular, standalone, and sequential prompt steps** that can be fed to an AI coding assistant one step at a time.

---

## Architecture Overview

```mermaid
flowchart TD
    User([Farmer / User]) -->|Amharic / Afan Oromo / English| Frontend[Frontend UI & Multilingual Engine]
    Frontend -->|Translate to English| Trans[Translation Middleware]
    Trans -->|Query Embedding| SemCache{Semantic Vector Cache}
    
    SemCache -->|Similarity > 0.88 - Hit| CacheHit[Instant Cached Response]
    CacheHit -->|Translate to User Lang| Frontend
    
    SemCache -->|Miss| CircuitBreaker{Circuit Breaker Check}
    CircuitBreaker -->|Open / Tripped| Fallback[Graceful Degraded Response]
    CircuitBreaker -->|Closed / Healthy| Pipeline[Multi-Agent Pipeline]
    
    subgraph Multi-Agent Core
        Pipeline --> Planner[1. Planner Agent]
        Planner --> Router[2. Router Dispatch]
        Router --> ConfCheck{3. Confidence & Security Check}
        
        ConfCheck -->|Confidence < 0.75 or Modifying Action| HITL[Human-in-the-Loop Gate]
        HITL -->|Approved / Confirmed| Executor[4. Executor & MCP Tools]
        HITL -->|Rejected| Cancel[Cancel Action]
        
        ConfCheck -->|High Confidence & Read-Only| Executor
        Executor --> Validator[5. Validator]
        Executor --> Critic[6. Critic LLM & G-Eval]
    end
    
    Pipeline -->|Cacheable Output?| CacheStore[Store in Semantic Cache]
    Pipeline -->|Log Execution| Trajectory[Trajectory & Evaluation Store]
    Trajectory --> AdminDash[Admin Metrics Dashboard]
    Pipeline -->|Stream Real-Time Events| WS[WebSocket Feed & Dynamic Map]
    
    Pipeline -->|Translate Result| TransBack[Translation Middleware]
    TransBack -->|User Language| Frontend
```

---

## Standalone Sequential Implementation Prompts

Feed these prompts one at a time to your AI developer to build out the system incrementally.

---

### Module 1: Multilingual Frontend & Translation Middleware
**Goal**: Enable seamless selection of Amharic (`am`), Afan Oromo (`om`), and English (`en`), translating incoming requests to English for LLM processing and translating final answers back.

```markdown
PROMPT MODULE 1: MULTILINGUAL & TRANSLATION ENGINE

Implement a Multilingual Translation Middleware and Frontend Selector for our Farmer System.

Requirements:
1. Frontend Language Picker: Add an interactive dropdown (English, Amharic - አማርኛ, Afan Oromo - Afaan Oromoo).
2. Translation Pipeline:
   - Incoming User Text in 'am' or 'om' -> Translate to English using LLM / Translation API before entering the agent pipeline.
   - Core AI Reasoning runs strictly in English for maximum reasoning quality.
   - Outgoing Agent Response -> Translate from English back to user's selected preferred language ('am' or 'om').
3. Database Schemas:
   - Store user language preferences in the User Profile table (`preferred_language VARCHAR(10)`).
4. Edge Case Handling:
   - Preserve technical agricultural terms (e.g. fertilizer names NPK/DAP, soil pH values, crop names) without literal mistranslation.

Please write the Translation Service module, API middleware hooks, and update the frontend UI.
```

---

### Module 2: Semantic Query & Response Cache
**Goal**: Cache general FAQs and non-farmer-specific queries using vector embeddings to avoid redundant LLM/MCP calls.

```markdown
PROMPT MODULE 2: SEMANTIC QUERY & RESPONSE CACHING

Implement a Semantic Vector Cache layer using Qdrant/pgvector/FAISS for the Farmer System.

Architecture & Logic:
1. Query Input -> Generate Text Embedding (e.g., text-embedding-3-small or sentence-transformers).
2. Lookup: Search Semantic Cache vector index for cosine similarity.
   - If similarity >= 0.88 (HIT): Return cached response immediately without calling LLM or MCP tools.
3. Cache Insertion Rules (Miss & Execute):
   - After pipeline completion, evaluate if query is "Farmer-Specific" (contains specific GPS coordinates, private farmer IDs, or real-time timestamps).
   - If General (e.g., "How to treat coffee rust in damp weather?"), store `(query_vector, original_query, answer, timestamp)` in the Semantic Cache store.
4. Expiration & Invalidation:
   - Set TTL for seasonal queries (e.g. 30 days).

Please write the SemanticCache service class, vector store adapter, and integration hook inside the orchestrator.
```

---

### Module 3: Circuit Breaker Infrastructure
**Goal**: Prevent cascading failures when external LLMs, weather APIs, or vector databases experience latency spikes or downtime.

```markdown
PROMPT MODULE 3: RESILIENCE CIRCUIT BREAKERS

Implement Circuit Breaker patterns for external service calls.

Requirements:
1. Circuit Breaker Class (`CircuitBreaker`):
   - States: `CLOSED` (normal), `OPEN` (failing, fast-fail requests), `HALF_OPEN` (testing recovery).
   - Configurable thresholds: `failure_threshold=3`, `recovery_time=30s`, `timeout=5s`.
2. Target Integrations (Specify location of each circuit breaker):
   - `LLMCircuitBreaker`: Protects OpenAI/Mistral API endpoints.
   - `MCPToolCircuitBreaker`: Protects MCP server subprocesses & external weather/market APIs.
   - `SemanticCacheCircuitBreaker`: Protects Vector DB connection.
3. Fallback Mechanism:
   - When `LLMCircuitBreaker` is OPEN -> Fallback to local rule-based agricultural offline knowledge base.
   - When `MCPToolCircuitBreaker` is OPEN -> Fallback to cached historical weather/market averages and notify user of stale data.

Please write the CircuitBreaker utility class and decorate all external service integrations.
```

---

### Module 4: Dynamic Confidence Scoring & Human-in-the-Loop (HITL) Gate
**Goal**: Route low-confidence queries or high-risk modifying actions to human approval before execution.

```markdown
PROMPT MODULE 4: DYNAMIC CONFIDENCE SCORING & HITL GATE

Implement Dynamic Confidence Scoring and Human-in-the-Loop Gate routing.

Requirements:
1. Confidence Calculation (`ConfidenceEvaluator`):
   - Calculate confidence score C in range [0.0, 1.0] based on:
     - LLM logprobs / certainty token probability.
     - Entity extraction completeness (are all required parameters present?).
     - Grounding check against tools.
2. Routing Rules:
   - If Modifying CRUD Operation (Create, Update, Delete farm records, orders) -> ALWAYS trigger HITL Gate (`requires_human_confirmation = True`).
   - If Confidence C < 0.75 -> Trigger HITL Gate for Human Review.
   - If Prompt is Underspecified -> Trigger Clarification Gate (`requires_user_input = True`).
3. Human-in-the-Loop UI & Workflow:
   - Pause pipeline execution at HITL state.
   - Present Action Payload / Reason for Review on the System Map overlay.
   - User buttons: "Approve & Execute" or "Reject & Cancel".

Please write the ConfidenceEvaluator, update the Orchestrator HITL gate, and create the approval REST & WebSocket handlers.
```

---

### Module 5: Multi-Agent Pipeline (Planner, Router, Executor, Validator, Critic)
**Goal**: Build the core multi-agent orchestration architecture.

```markdown
PROMPT MODULE 5: MULTI-AGENT ORCHESTRATION PIPELINE

Implement the complete Multi-Agent Architecture for the Farmer System.

Components to implement:
1. **Planner Agent**: Deconstructs complex agricultural requests into discrete sub-tasks.
2. **Router Dispatcher**: Maps sub-tasks to appropriate tools/APIs (Soil Analysis, Weather Forecast, Market Prices, Location Store).
3. **Executor Service**: Executes tool calls asynchronously with parameter verification.
4. **Validator Agent**: Verifies output schema integrity and ensures no empty/malformed results.
5. **Critic LLM Agent**: Evaluates answer quality, grounding, and agricultural accuracy before final response generation.

Please write the python orchestration modules (`orchestrator.py`, `planner.py`, `router.py`, `executor.py`, `validator.py`, `critic.py`).
```

---

### Module 6: Agent Trajectory Evaluation & Admin Metrics Dashboard
**Goal**: Store execution trajectories and display performance metrics in an Admin Dashboard.

```markdown
PROMPT MODULE 6: TRAJECTORY EVALUATION & ADMIN METRICS DASHBOARD

Implement Agent Trajectory Evaluation and Admin Metrics Dashboard.

Metrics to Track & Evaluate:
1. **Task Accuracy**: Did the agent fulfill the user's intent? (Automated LLM G-Eval rating 1-5).
2. **Hallucination Rate**: Percentage of statements unsupported by tool results.
3. **Tool Selection Accuracy**: Ratio of valid tool selections vs erroneous choices.
4. **Trajectory Length & Latency**: Steps taken vs optimal path length.

Database & UI Features:
- Create `agent_trajectories` and `agent_evaluations` database tables.
- Admin Dashboard page `/admin/trajectories`:
  - Visual filterable table by Execution Status, Accuracy, Tool Count, Latency.
  - Expandable Trajectory Tree showing exact step-by-step path taken.

Please write the Trajectory Logger, Evaluation Engine, DB schemas, and Admin Dashboard UI.
```

---

### Module 7: Authorization, Function Security & Exception Matrix
**Goal**: Secure tool execution with role-based access control and implement an exhaustive exception handler matrix.

```markdown
PROMPT MODULE 7: FUNCTION AUTHORIZATION & EXCEPTION MATRIX

Implement Tool Authorization and Exhaustive Exception Handling.

Requirements:
1. Function Authorization (RBAC):
   - Decorate MCP tools with required permission scopes (e.g. `SCOPE_READ_FARM`, `SCOPE_WRITE_FARM`, `SCOPE_ADMIN`).
   - Check current user context before invoking any modifying tool.
2. Exception Use-Case Matrix:
   - Create a proactive Exception Handler mapping over 50 potential edge cases:
     - `ToolTimeoutException` -> Retry with exponential backoff -> Fallback to cache.
     - `PermissionDeniedException` -> Prompt user for elevated authorization.
     - `AmbiguousLocationException` -> Trigger Clarification Gate.
     - `RateLimitException` -> Queue request or serve degraded response.

Please write the Authorization Decorator, Security Context Middleware, and Exception Matrix Manager.
```

---

### Module 8: Per-User Token Usage & Cost Analytics
**Goal**: Track token consumption, cost per user, and enforce rate limits.

```markdown
PROMPT MODULE 8: PER-USER TOKEN TRACKING & COST ANALYTICS

Implement Token Consumption & Cost Analytics per Farmer/User.

Requirements:
1. Token Accounting:
   - Intercept all LLM calls (Prompt Tokens, Completion Tokens, Total Tokens).
   - Calculate estimated cost based on model pricing matrix (e.g., GPT-4o, Mistral).
2. Database Schema:
   - `user_token_usage`: `(user_id, date, prompt_tokens, completion_tokens, total_cost, request_count)`.
3. Limits & Quotas:
   - Enforce daily/monthly token quotas per user tier (e.g. Standard Farmer: 50,000 tokens/day).
   - Return friendly HTTP 429 / Agent response when quota is exceeded.

Please write the Token Tracker middleware, DB repository, and quota enforcer.
```

---

### Module 9: Containerized Sandbox Environment
**Goal**: Isolate custom code or python tool execution within a secure Docker/gVisor sandbox.

```markdown
PROMPT MODULE 9: CONTAINERIZED EXECUTION SANDBOX

Implement a Containerized Execution Sandbox for safe code & script evaluation.

Requirements:
1. Docker / Wasm Sandbox Adapter:
   - Run dynamic code or complex calculation tools inside ephemeral Docker containers (`docker-py` or `wasmtime`).
   - Memory Limit: 256MB, CPU Limit: 0.5 vCPU, Timeout: 5.0 seconds.
   - Disable network access for unsafe code execution.
2. Environment Verification:
   - Add a `/health/sandbox` status endpoint verifying sandbox availability.

Please write the SandboxManager service and integration wrapper.
```

---

### Module 10: Real-Time Dynamic Map & Frontend Design System
**Goal**: Build a stunning Web Dashboard with SVG outline icons, Light/Dark mode switcher, WebSocket process streaming, dynamic node discovery map, and formatted HTML output.

```markdown
PROMPT MODULE 10: DYNAMIC WEBSOCKET MAP & FRONTEND DESIGN SYSTEM

Implement the Frontend Dashboard and Real-Time WebSocket Visualization System.

UI Specifications:
1. Aesthetic: Sleek Light & Dark mode switcher, modern typography (Inter, JetBrains Mono), SVG outline line icons (NO emojis).
2. Top MCP & AI Interaction Trace List: Real-time list of LLM calls and Tool calls with 1-click **Inspect JSON** modal.
3. Dynamic System Discovery Map: Blank canvas that instantiates nodes on-the-fly as execution events arrive over WebSockets (`/ws/orchestrator`).
4. Human Clarification Banner & HITL Overlay: Interactive UI banners for parameter clarification and action approval.
5. Formatted Output Parser: Render raw markdown output into HTML cards, key-value grids, and status pills.

Please write `index.html`, CSS tokens, and JavaScript WebSocket client logic.
```
