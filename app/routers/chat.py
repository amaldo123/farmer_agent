from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Header
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.chat import QueryRequest, QueryResponse
from app.core.security import decode_access_token
from app.core.base_agent import BaseAgent
from app.services.translation_service import TranslationService
from app.services.farmer_context_manager import FarmerContextManager
from app.services.suggestion_history_store import SuggestionHistoryStore
from app.services.semantic_cache import SemanticCache
from app.core.resilient_orchestrator import ResilientOrchestrator
from app.core.agent_orchestrator import AgentOrchestrator
from app.models.farmer import Farmer

import time
from app.services.trajectory_store import TrajectoryStore
from app.services.evaluator_engine import TrajectoryEvaluator
from app.core.confidence_evaluator import ConfidenceEvaluator
from app.routers.hitl import hitl_gate
from app.services.token_tracker import TokenTracker
from app.core.quota_enforcer import QuotaEnforcer, QuotaExceededException

router = APIRouter(tags=["chat"])

agent = BaseAgent()
translator = TranslationService(agent)
semantic_cache = SemanticCache(similarity_threshold=0.88)
orchestrator = ResilientOrchestrator(agent_service=agent, cache_service=semantic_cache)
multi_agent_pipeline = AgentOrchestrator(agent_service=agent)
trajectory_evaluator = TrajectoryEvaluator(agent_service=agent)


@router.post("/api/farmer/chat", response_model=QueryResponse, status_code=status.HTTP_200_OK)
async def farmer_chat(
    req: QueryRequest,
    authorization: Optional[str] = Header(None, alias="Authorization"),
    db: Session = Depends(get_db)
):
    """Processes farmer query with authentication, authorization, multilingual translation, confidence scoring, HITL gate inspection, caching, context injection, G-Eval trajectory evaluation, and daily token quota enforcement."""
    start_t = time.time()

    if not req.query or not req.query.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Query cannot be empty.")

    # 0. Authenticate Farmer Identity from Bearer Token or Request Payload
    farmer_id = None
    if authorization:
        try:
            parts = authorization.split()
            if len(parts) == 2 and parts[0].lower() == "bearer":
                payload = decode_access_token(parts[1])
                if payload and payload.get("sub"):
                    farmer_id = int(payload.get("sub"))
        except Exception:
            farmer_id = None

    if not farmer_id and req.farmer_id:
        existing_farmer = db.query(Farmer).filter(Farmer.id == req.farmer_id).first()
        if existing_farmer:
            farmer_id = existing_farmer.id

    user_key = str(farmer_id) if farmer_id else "anonymous"

    # Enforce Daily Token Quota before execution
    try:
        QuotaEnforcer.check_quota(db, user_key, tier="standard_farmer")
    except QuotaExceededException as e:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(e))

    # 1. Translate incoming prompt to English
    english_query = await translator.translate_to_english(req.query, req.language)

    # 2. Check if unauthenticated user is asking for personal farm context
    is_personal_query = any(phrase in english_query.lower() for phrase in [
        "my crop", "my field", "my soil", "my history", "my location", "my farm",
        "list of my crops", "what crops do i have", "my recommendations", "my advice"
    ])

    unauth_notice = ""
    if farmer_id is None and is_personal_query:
        unauth_notice = (
            "\n\n---\n📌 **Personal Context Notice**: To view and manage your specific crop records, field location, and tailored advice, please [Log In Here](file:///C:/Users/hp/Farmer_Agent/static/login.html) or visit your [Farmer Dashboard](file:///C:/Users/hp/Farmer_Agent/static/dashboard.html)."
        )

    from app.core.agent_logger import AgentConsoleLogger
    AgentConsoleLogger.log_query_start(req.query, language=req.language, farmer_id=farmer_id)

    # 3. Build full context block if farmer_id present
    context_prompt = None
    if farmer_id:
        try:
            context_prompt = FarmerContextManager.format_context_for_prompt(db, farmer_id)
        except Exception:
            db.rollback()

    # 4. Evaluate Dynamic Confidence Score (C in [0.0, 1.0])
    conf_score, conf_metrics = ConfidenceEvaluator.evaluate_query(english_query, extracted_entities={})

    # 5. Generate proposed execution plan for HITL Gate inspection
    proposed_plan = await multi_agent_pipeline.planner.plan(english_query, context_prompt=context_prompt)

    hitl_decision = "EXECUTE"
    hitl_payload = None

    if not req.bypass_hitl:
        if proposed_plan.steps:
            for step in proposed_plan.steps:
                dec, payload = hitl_gate.inspect_request(
                    query=english_query,
                    tool_name=step.tool_name,
                    arguments=step.arguments,
                    confidence_score=conf_score,
                    bypass_hitl=False
                )
                if dec in ["HITL_APPROVAL", "CLARIFICATION"]:
                    hitl_decision = dec
                    hitl_payload = payload
                    break
        else:
            dec, payload = hitl_gate.inspect_request(
                query=english_query,
                tool_name=None,
                arguments={},
                confidence_score=conf_score,
                bypass_hitl=False
            )
            if dec in ["HITL_APPROVAL", "CLARIFICATION"]:
                hitl_decision = dec
                hitl_payload = payload

    AgentConsoleLogger.log_hitl(hitl_decision, reason=hitl_payload.get("reason", "") if hitl_payload else "Autonomous execution approved", payload=hitl_payload)

    if hitl_decision in ["HITL_APPROVAL", "CLARIFICATION"]:
        reason = hitl_payload.get("reason") or hitl_payload.get("prompt") or "Human confirmation required."
        explanation = f"[HITL INTERCEPTION: {hitl_decision}] {reason}"
        final_answer = await translator.translate_from_english(explanation, req.language)

        return QueryResponse(
            original_query=req.query,
            english_query=english_query,
            english_answer=explanation,
            final_answer=final_answer,
            language=req.language,
            farmer_id=farmer_id,
            cached=False,
            similarity_score=None,
            confidence_metrics=conf_metrics,
            hitl_status=hitl_decision,
            hitl_payload=hitl_payload
        )

    # 6. Check Semantic Vector Cache
    cache_hit = semantic_cache.lookup(english_query) if semantic_cache else None
    if cache_hit:
        english_answer = cache_hit["answer"] + unauth_notice
        is_cached = True
        similarity_score = cache_hit["similarity"]
        plan_dict = {"cached": True, "steps": []}
    else:
        pipeline_res = await multi_agent_pipeline.run_pipeline(
            english_query,
            db=db,
            farmer_id=farmer_id,
            context_prompt=context_prompt,
            override_arguments=req.updated_arguments
        )
        plan_dict = pipeline_res.get("plan", {})
        english_answer = pipeline_res["answer"] + unauth_notice
        is_cached = False
        similarity_score = None
        if semantic_cache and not is_personal_query:
            semantic_cache.store(english_query, pipeline_res["answer"])

    execution_time = time.time() - start_t

    # 7. Log Trajectory & Evaluate G-Eval Metrics
    try:
        trj_id = TrajectoryStore.log_trajectory(
            db=db,
            user_id=str(farmer_id) if farmer_id else "anonymous",
            query=english_query,
            plan_dict=plan_dict,
            status="completed",
            execution_time=execution_time
        )
        await trajectory_evaluator.evaluate(
            db=db,
            trajectory_id=trj_id,
            query=english_query,
            answer=english_answer,
            plan_dict=plan_dict
        )
    except Exception as e:
        print(f"[TRAJECTORY] Exception logging/evaluating trajectory: {e}")

    # 8. Save generated advice to Suggestion History DB table if farmer_id present
    if farmer_id:
        try:
            SuggestionHistoryStore.save_suggestion(
                db=db,
                farmer_id=farmer_id,
                user_query=req.query,
                english_query=english_query,
                advice=english_answer,
                tools_used=[s.get("tool", "") for s in plan_dict.get("steps", [])]
            )
        except Exception as e:
            print(f"[SUGGESTION_HISTORY] Exception saving suggestion: {e}")
            db.rollback()

    # 9. Record per-user Token Usage & Financial Cost
    try:
        p_tokens = max(10, len(english_query.split()) * 4)
        c_tokens = max(20, len(english_answer.split()) * 4)
        TokenTracker.record_usage(
            db=db,
            user_id=user_key,
            model_name="mistral-small-latest",
            prompt_tokens=p_tokens,
            completion_tokens=c_tokens
        )
    except Exception as e:
        print(f"[TOKEN_TRACKER] Exception recording tokens: {e}")

    # 10. Translate response back to user's preferred language
    final_answer = await translator.translate_from_english(english_answer, req.language)

    return QueryResponse(
        original_query=req.query,
        english_query=english_query,
        english_answer=english_answer,
        final_answer=final_answer,
        language=req.language,
        farmer_id=farmer_id,
        cached=is_cached,
        similarity_score=similarity_score,
        confidence_metrics=conf_metrics,
        hitl_status="EXECUTE",
        hitl_payload=None,
        trace_logs=pipeline_res.get("trace_logs", []) if not is_cached else []
    )
