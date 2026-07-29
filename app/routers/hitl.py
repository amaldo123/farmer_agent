from fastapi import APIRouter, HTTPException, status
from app.schemas.hitl import ConfirmRequest, ConfirmResponse, ClarifyRequest, ClarifyResponse
from app.core.hitl_gate import HITLGate

router = APIRouter(tags=["hitl"])
hitl_gate = HITLGate(confidence_threshold=0.75)


@router.post("/api/hitl/confirm", response_model=ConfirmResponse, status_code=status.HTTP_200_OK)
async def confirm_hitl_action(req: ConfirmRequest):
    """Approve or reject a pending modifying action at the HITL Gate."""
    result = hitl_gate.confirm_action(req.action_id, req.approved, req.updated_arguments)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pending action ID not found or expired."
        )

    if req.approved:
        return ConfirmResponse(
            status="success",
            message=f"Action '{result['tool']}' approved and executing.",
            action=result
        )
    else:
        return ConfirmResponse(
            status="cancelled",
            message=f"Action '{result['tool']}' rejected by user.",
            action=result
        )


@router.post("/api/hitl/clarify", response_model=ClarifyResponse, status_code=status.HTTP_200_OK)
async def clarify_hitl_param(req: ClarifyRequest):
    """Provides a missing parameter value to resolve a clarification gate."""
    result = hitl_gate.provide_clarification(req.clarify_id, req.provided_value)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pending clarification ID not found or expired."
        )

    return ClarifyResponse(
        status="resolved",
        message=f"Provided value '{req.provided_value}' for parameter '{result['missing_param']}'.",
        clarification=result
    )


@router.get("/api/hitl/pending", status_code=status.HTTP_200_OK)
async def get_pending_hitl():
    """Retrieves all pending HITL approval actions and clarifications."""
    return {
        "pending_actions": hitl_gate.pending_actions,
        "pending_clarifications": hitl_gate.pending_clarifications
    }
