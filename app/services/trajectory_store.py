import json
import uuid
import time
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.models.trajectory import AgentTrajectory, TrajectoryEvaluation


class TrajectoryStore:
    """Manages trajectory logging and evaluation metric queries."""

    @staticmethod
    def log_trajectory(db: Session, user_id: str, query: str, plan_dict: Dict[str, Any], status: str = "completed", execution_time: float = 0.0) -> str:
        trajectory_id = f"trj_{uuid.uuid4().hex[:8]}"
        try:
            obj = AgentTrajectory(
                trajectory_id=trajectory_id,
                user_id=user_id,
                query=query,
                plan_json=json.dumps(plan_dict),
                status=status,
                execution_time=execution_time,
                timestamp=time.time()
            )
            db.add(obj)
            db.commit()
            db.refresh(obj)
            return trajectory_id
        except Exception as e:
            print(f"[TRAJECTORY STORE] Exception logging trajectory: {e}")
            db.rollback()
            return trajectory_id

    @staticmethod
    def log_evaluation(
        db: Session,
        trajectory_id: str,
        task_acc: float = 5.0,
        hallucination: float = 0.0,
        tool_acc: float = 1.0,
        efficiency: float = 1.0,
        feedback: str = "Automated evaluation"
    ) -> str:
        eval_id = f"eval_{uuid.uuid4().hex[:8]}"
        try:
            obj = TrajectoryEvaluation(
                eval_id=eval_id,
                trajectory_id=trajectory_id,
                task_accuracy=task_acc,
                hallucination_rate=hallucination,
                tool_accuracy=tool_acc,
                efficiency_score=efficiency,
                feedback=feedback,
                evaluated_at=time.time()
            )
            db.add(obj)
            db.commit()
            db.refresh(obj)
            return eval_id
        except Exception as e:
            print(f"[TRAJECTORY STORE] Exception logging evaluation: {e}")
            db.rollback()
            return eval_id

    @staticmethod
    def save_evaluation(
        db: Session,
        trajectory_id: str,
        task_acc: float = 5.0,
        hallucination: float = 0.0,
        tool_acc: float = 1.0,
        efficiency: float = 1.0,
        feedback: str = "Automated evaluation"
    ) -> str:
        return TrajectoryStore.log_evaluation(
            db=db,
            trajectory_id=trajectory_id,
            task_acc=task_acc,
            hallucination=hallucination,
            tool_acc=tool_acc,
            efficiency=efficiency,
            feedback=feedback
        )

    @staticmethod
    def get_all_metrics(db: Session) -> List[Dict[str, Any]]:
        try:
            trajectories = db.query(AgentTrajectory).order_by(AgentTrajectory.timestamp.desc()).all()
            result = []
            for t in trajectories:
                eval_obj = db.query(TrajectoryEvaluation).filter(TrajectoryEvaluation.trajectory_id == t.trajectory_id).first()
                result.append({
                    "trajectory_id": t.trajectory_id,
                    "user_id": t.user_id,
                    "query": t.query,
                    "status": t.status,
                    "execution_time": t.execution_time,
                    "timestamp": t.timestamp,
                    "task_accuracy": eval_obj.task_accuracy if eval_obj else 5.0,
                    "hallucination_rate": eval_obj.hallucination_rate if eval_obj else 0.0,
                    "tool_accuracy": eval_obj.tool_accuracy if eval_obj else 1.0,
                    "efficiency_score": eval_obj.efficiency_score if eval_obj else 1.0,
                    "feedback": eval_obj.feedback if eval_obj else "Automated evaluation completed."
                })
            return result
        except Exception as e:
            print(f"[TRAJECTORY STORE] Exception fetching metrics: {e}")
            db.rollback()
            return []
