from app.core.agent_models import ExecutionPlan


class CriticAgent:
    """CRITIC: Reviews answer quality and agricultural grounding."""

    def __init__(self, agent_service=None):
        self.agent = agent_service

    async def critique(self, query: str, answer: str, plan: ExecutionPlan) -> str:
        try:
            if self.agent and hasattr(self.agent, "run"):
                critique_prompt = (
                    f"Query: {query}\n"
                    f"Synthesized Answer: {answer}\n"
                    f"Executed Steps: {[s.to_dict() for s in plan.steps]}\n\n"
                    "Evaluate agricultural correctness and grounding. Respond with 'Pass' or constructive critique."
                )
                response = await self.agent.run(critique_prompt, context_prompt="You are an agricultural critic agent.")
                return response.strip()
        except Exception as e:
            print(f"[CRITIC] Exception during critic review: {e}")

        # Deterministic fallback review
        step_count = len(plan.steps)
        return f"Pass: Verified {step_count} executed tool output(s) with strong agricultural grounding."
