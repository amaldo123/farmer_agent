import time
from sqlalchemy import Column, Integer, String, Float, Text, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base


class AgentTrajectory(Base):
    """Stores agent execution trajectories and plan JSON."""

    __tablename__ = "agent_trajectories"

    id = Column(Integer, primary_key=True, index=True)
    trajectory_id = Column(String, unique=True, index=True, nullable=False)
    user_id = Column(String, nullable=True)
    query = Column(Text, nullable=False)
    plan_json = Column(Text, nullable=False)
    status = Column(String, nullable=False)
    execution_time = Column(Float, nullable=False)
    timestamp = Column(Float, default=time.time, nullable=False)

    evaluations = relationship("TrajectoryEvaluation", back_populates="trajectory", cascade="all, delete-orphan")


class TrajectoryEvaluation(Base):
    """Stores G-Eval metrics (Task Accuracy, Hallucination Rate, Tool Accuracy, Efficiency Score)."""

    __tablename__ = "trajectory_evaluations"

    id = Column(Integer, primary_key=True, index=True)
    eval_id = Column(String, unique=True, index=True, nullable=False)
    trajectory_id = Column(String, ForeignKey("agent_trajectories.trajectory_id"), nullable=False)
    task_accuracy = Column(Float, nullable=False)        # 1.0 to 5.0
    hallucination_rate = Column(Float, nullable=False)   # 0.0 to 1.0 (0% - 100%)
    tool_accuracy = Column(Float, nullable=False)        # 0.0 to 1.0
    efficiency_score = Column(Float, nullable=False)     # 0.0 to 1.0
    feedback = Column(Text, nullable=True)
    evaluated_at = Column(Float, default=time.time, nullable=False)

    trajectory = relationship("AgentTrajectory", back_populates="evaluations")
