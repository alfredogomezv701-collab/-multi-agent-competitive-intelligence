"""State schema for LangGraph competitive intelligence workflow"""

from typing import TypedDict, Optional, List, Dict, Any
from datetime import datetime


class CompetitiveState(TypedDict, total=False):
    """State for competitive intelligence workflow

    This state is passed between all agents in the LangGraph workflow.
    Each agent reads from and writes to this shared state.
    """

    # Input parameters
    company_name: str
    include_visualizations: bool

    # Agent outputs
    research_data: Optional[Dict[str, Any]]
    features: Optional[Dict[str, Any]]
    competitors: Optional[List[str]]
    comparison_matrix: Optional[Dict[str, Any]]
    visualizations: Optional[List[str]]
    strategic_insights: Optional[str]

    # Execution metadata
    agent_trace: List[Dict[str, Any]]
    total_tokens: int
    total_cost: float
    start_time: str
    end_time: Optional[str]
    status: str  # "pending", "running", "completed", "failed"
    error: Optional[str]

    # Retry tracking
    research_attempts: int
    comparison_attempts: int


def create_initial_state(
    company_name: str,
    include_visualizations: bool = True
) -> CompetitiveState:
    """Create initial state for a new analysis"""
    return CompetitiveState(
        company_name=company_name,
        include_visualizations=include_visualizations,
        agent_trace=[],
        total_tokens=0,
        total_cost=0.0,
        start_time=datetime.now().isoformat(),
        end_time=None,
        status="pending",
        error=None,
        research_attempts=0,
        comparison_attempts=0,
        research_data=None,
        features=None,
        competitors=None,
        comparison_matrix=None,
        visualizations=None,
        strategic_insights=None
    )
