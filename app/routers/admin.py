import os
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import HTMLResponse, FileResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app.services.trajectory_store import TrajectoryStore

router = APIRouter(tags=["admin"])


from app.models.token_usage import UserTokenUsage

@router.get("/api/admin/metrics", status_code=status.HTTP_200_OK)
def get_admin_metrics(db: Session = Depends(get_db)):
    """Returns aggregated execution metrics, trajectory evaluations, and token analytics for Admin Dashboard."""
    metrics = TrajectoryStore.get_all_metrics(db)

    total = len(metrics)
    avg_accuracy = sum(m["task_accuracy"] or 0.0 for m in metrics) / total if total > 0 else 5.0
    avg_hallucination = sum(m["hallucination_rate"] or 0.0 for m in metrics) / total if total > 0 else 0.0
    avg_tool_acc = sum(m["tool_accuracy"] or 0.0 for m in metrics) / total if total > 0 else 1.0
    avg_efficiency = sum(m["efficiency_score"] or 0.0 for m in metrics) / total if total > 0 else 1.0

    # Aggregate token & cost metrics
    token_records = db.query(UserTokenUsage).all()
    total_tokens = sum(r.total_tokens for r in token_records)
    total_cost_usd = sum(r.total_cost for r in token_records)

    return {
        "total_executions": total,
        "token_analytics": {
            "total_tokens_consumed": total_tokens,
            "total_cost_usd": round(total_cost_usd, 6)
        },
        "averages": {
            "task_accuracy": round(avg_accuracy, 2),
            "hallucination_rate": f"{round(avg_hallucination * 100, 1)}%",
            "tool_selection_accuracy": f"{round(avg_tool_acc * 100, 1)}%",
            "efficiency_score": round(avg_efficiency, 2)
        },
        "trajectories": metrics
    }


@router.get("/admin/dashboard", response_class=HTMLResponse, include_in_schema=False)
def admin_dashboard_page():
    """Renders HTML Admin Metrics Dashboard UI."""
    static_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "static")
    dash_path = os.path.join(static_dir, "admin_dashboard.html")
    if os.path.exists(dash_path):
        return FileResponse(dash_path, media_type="text/html")
    return HTMLResponse("<h1>Admin Dashboard template not found</h1>")
