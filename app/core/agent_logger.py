import sys
import time
import json
from typing import Dict, Any, List, Optional


class AgentConsoleLogger:
    """Beautiful Terminal Logger for AI Agent Pipeline & MCP Tools execution."""

    # ANSI Color Codes
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"

    CYAN = "\033[36m"
    BLUE = "\033[34m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    MAGENTA = "\033[35m"
    RED = "\033[31m"
    WHITE = "\033[37m"

    BG_BLUE = "\033[44m"
    BG_GREEN = "\033[42m"
    BG_MAGENTA = "\033[45m"
    BG_YELLOW = "\033[43m"

    @classmethod
    def banner(cls, title: str, subtitle: str = ""):
        """Prints a styled header banner."""
        width = 64
        border = "═" * width
        print(f"\n{cls.CYAN}{cls.BOLD}╔{border}╗{cls.RESET}")
        print(f"{cls.CYAN}{cls.BOLD}║  {title:<60}  ║{cls.RESET}")
        if subtitle:
            print(f"{cls.CYAN}{cls.DIM}║  {subtitle:<60}  ║{cls.RESET}")
        print(f"{cls.CYAN}{cls.BOLD}╚{border}╝{cls.RESET}")

    @classmethod
    def log_query_start(cls, query: str, language: str = "en", farmer_id: Optional[Any] = None):
        """Prints query initialization card."""
        cls.banner("🤖 FARMER AI AGENT PIPELINE INITIATED", f"Language: {language.upper()} | Farmer ID: {farmer_id or 'Anonymous'}")
        print(f"{cls.BOLD}{cls.BLUE} 💬 User Query:{cls.RESET} \"{query}\"")

    @classmethod
    def log_planner(cls, plan_steps: List[Any]):
        """Prints Planner Agent step decomposition."""
        print(f"\n{cls.MAGENTA}{cls.BOLD} 📋 [PLANNER AGENT]{cls.RESET} Decomposed {len(plan_steps)} execution step(s):")
        if not plan_steps:
            print(f"   {cls.DIM}└── No tool calls needed (Direct Conversational Reasoning){cls.RESET}")
        else:
            for idx, step in enumerate(plan_steps, 1):
                if isinstance(step, dict):
                    t_name = step.get("tool_name") or step.get("tool") or "unknown"
                    args = step.get("arguments") or {}
                    desc = step.get("description", "")
                else:
                    t_name = getattr(step, "tool_name", "unknown")
                    args = getattr(step, "arguments", {})
                    desc = getattr(step, "description", "")

                args_str = json.dumps(args) if args else "{}"
                print(f"   {cls.BOLD}{idx}. {t_name}{cls.RESET} ── args: {cls.CYAN}{args_str}{cls.RESET}")
                if desc:
                    print(f"      {cls.DIM}└─ Description: {desc}{cls.RESET}")

    @classmethod
    def log_router(cls, tool_name: str, target_service: str = "MCP Tool Server"):
        """Prints Router Dispatcher info."""
        print(f"{cls.BLUE} 🔀 [ROUTER DISPATCHER]{cls.RESET} Routing '{cls.BOLD}{tool_name}{cls.RESET}' -> {cls.GREEN}{target_service}{cls.RESET}")

    @classmethod
    def log_hitl(cls, decision: str, reason: str, payload: Optional[Dict[str, Any]] = None):
        """Prints Human-in-the-Loop Gate decision."""
        if decision == "HITL_APPROVAL":
            print(f"\n{cls.YELLOW}{cls.BOLD} ⚠️  [HITL GATE INTERCEPTION - CONFIRMATION REQUIRED]{cls.RESET}")
            print(f"   {cls.YELLOW}Reason: {reason}{cls.RESET}")
            if payload:
                print(f"   {cls.DIM}Payload: {json.dumps(payload)}{cls.RESET}")
        elif decision == "CLARIFICATION":
            print(f"\n{cls.CYAN}{cls.BOLD} ❓ [HITL GATE INTERCEPTION - EXTRA INFORMATION MODAL]{cls.RESET}")
            print(f"   {cls.CYAN}Prompt: {reason}{cls.RESET}")
        else:
            print(f"{cls.GREEN} 🛡️  [HITL GATE]{cls.RESET} Execution Approved (Autonomous Flow)")

    @classmethod
    def log_mcp_exec(cls, tool_name: str, arguments: Dict[str, Any]):
        """Prints tool execution start."""
        args_json = json.dumps(arguments, indent=2) if arguments else "{}"
        args_single = json.dumps(arguments) if arguments else "{}"
        print(f"\n{cls.CYAN}{cls.BOLD} ⚡ [MCP TOOL SERVER]{cls.RESET} Executing Tool: {cls.BOLD}{cls.GREEN}{tool_name}{cls.RESET}")
        print(f"   {cls.CYAN}├── Arguments:{cls.RESET} {args_single}")

    @classmethod
    def log_mcp_result(cls, tool_name: str, result: Dict[str, Any], elapsed_ms: float = 0.0):
        """Prints tool execution output."""
        status = result.get("status", "success") if isinstance(result, dict) else "success"
        color = cls.GREEN if status == "success" else cls.RED
        
        msg = ""
        if isinstance(result, dict):
            msg = result.get("message") or result.get("advice") or json.dumps(result)
        else:
            msg = str(result)
            
        print(f"   {color}└── Output ({elapsed_ms:.1f}ms):{cls.RESET} {msg[:140]}{'...' if len(str(msg)) > 140 else ''}")

    @classmethod
    def log_validator(cls, is_valid: bool, issues: List[str]):
        """Prints Validator Agent results."""
        if is_valid:
            print(f"\n{cls.GREEN}{cls.BOLD} ✅ [VALIDATOR AGENT]{cls.RESET} Execution plan output validated cleanly. (Status: PASS)")
        else:
            print(f"\n{cls.RED}{cls.BOLD} ❌ [VALIDATOR AGENT]{cls.RESET} Issues detected: {', '.join(issues)}")

    @classmethod
    def log_critic(cls, feedback: str):
        """Prints Critic Agent evaluation."""
        print(f"{cls.MAGENTA} 🔍 [CRITIC AGENT]{cls.RESET} Critique: {cls.DIM}{feedback}{cls.RESET}")

    @classmethod
    def log_pipeline_complete(cls, elapsed_sec: float, cached: bool = False):
        """Prints pipeline summary card."""
        cache_str = f" {cls.BG_GREEN}{cls.WHITE} VECTOR CACHE HIT {cls.RESET}" if cached else ""
        print(f"\n{cls.GREEN}{cls.BOLD} 🚀 PIPELINE COMPLETE{cls.RESET}{cache_str} in {cls.BOLD}{elapsed_sec:.3f}s{cls.RESET}\n")
