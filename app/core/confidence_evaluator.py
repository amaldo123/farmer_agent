import re
from typing import Dict, Any, Tuple, Optional


class ConfidenceEvaluator:
    """Calculates composite confidence score C in range [0.0, 1.0] for queries and plans."""

    @staticmethod
    def evaluate_query(
        query: str,
        extracted_entities: Optional[Dict[str, Any]] = None,
        llm_logprob: float = 0.90
    ) -> Tuple[float, Dict[str, Any]]:
        """
        Calculates confidence score:
        C = 0.4 * P_llm + 0.3 * E_completeness + 0.3 * G_grounding
        """
        if extracted_entities is None:
            extracted_entities = {}

        query_lower = query.lower() if query else ""

        # 1. Entity Completeness Score (0.0 to 1.0)
        has_action = bool(extracted_entities.get("intent") or any(w in query_lower for w in ["plant", "add", "delete", "update", "get", "show", "what", "how", "when", "weather", "fertilizer"]))
        has_target = bool(extracted_entities.get("crop") or extracted_entities.get("location_name") or extracted_entities.get("city") or any(w in query_lower for w in ["teff", "maize", "corn", "wheat", "soil", "dap", "urea", "adama", "addis"]))

        completeness = 1.0 if (has_action and has_target) else (0.5 if has_action else 0.2)

        # 2. Grounding / Ambiguity Penalty
        ambiguity_markers = ["maybe", "some place", "whatever", "don't know", "stuff", "thing"]
        is_ambiguous = any(marker in query_lower for marker in ambiguity_markers)
        grounding = 0.3 if is_ambiguous else 0.95

        # 3. Composite Score Calculation
        confidence_score = (0.4 * llm_logprob) + (0.3 * completeness) + (0.3 * grounding)
        confidence_score = round(max(0.0, min(1.0, confidence_score)), 2)

        metrics = {
            "confidence_score": confidence_score,
            "llm_certitude": llm_logprob,
            "entity_completeness": completeness,
            "grounding": grounding,
            "is_low_confidence": confidence_score < 0.75
        }

        return confidence_score, metrics
