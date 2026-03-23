"""LangGraph workflow for competitive intelligence analysis"""

from typing import Dict, Any, Literal
from langgraph.graph import StateGraph, END
from src.state import CompetitiveState, create_initial_state
from src.agents.research import research_agent
from src.agents.feature_extraction import feature_extraction_agent
from src.agents.comparison import comparison_agent
from src.agents.visualization import visualization_agent
from src.agents.strategy import strategy_agent
from src.observability import logger
from datetime import datetime
import time


# Conditional routing functions

def should_retry_research(state: CompetitiveState) -> Literal["extract", "research", "end"]:
    """Decide if research succeeded or should retry

    Routes:
    - "extract": Research succeeded, move to feature extraction
    - "research": Research failed, retry (max 3 attempts)
    - "end": Research failed after max attempts, terminate
    """
    # Debug logging
    logger.info(f"[DEBUG] should_retry_research called. research_data exists: {bool(state.get('research_data'))}, attempts: {state.get('research_attempts', 0)}, error: {state.get('error', 'None')}")

    if state.get("research_data"):
        # Success - move to feature extraction
        logger.info("[OK] Research successful, proceeding to feature extraction")
        return "extract"

    attempts = state.get("research_attempts", 0)
    if attempts < 3:
        # Retry research
        logger.warning(f"[RETRY] Research attempt {attempts} failed, retrying... Error: {state.get('error', 'Unknown')}")
        return "research"

    # Failed after max attempts
    logger.error(f"[ERROR] Research failed after 3 attempts, ending workflow. Final error: {state.get('error', 'Unknown')}")
    state["status"] = "failed"
    return "end"


def should_retry_comparison(state: CompetitiveState) -> Literal["visualize", "comparison", "strategy"]:
    """Decide if comparison succeeded or should retry

    Routes:
    - "visualize": Comparison succeeded, generate visualizations
    - "comparison": Comparison failed, retry (max 2 attempts)
    - "strategy": Comparison failed after retries, skip visualization
    """
    if state.get("comparison_matrix"):
        # Success - proceed to visualization if enabled
        if state.get("include_visualizations", True):
            logger.info("[OK] Comparison successful, proceeding to visualization")
            return "visualize"
        else:
            logger.info("[OK] Comparison successful, skipping visualization (disabled)")
            return "strategy"

    attempts = state.get("comparison_attempts", 0)
    if attempts < 2:
        # Retry comparison
        logger.warning(f"[RETRY] Comparison attempt {attempts} failed, retrying...")
        return "comparison"

    # Failed after max attempts - skip visualization, go to strategy
    logger.warning("[ERROR] Comparison failed after 2 attempts, skipping to strategy")
    return "strategy"


# Build the LangGraph workflow

def create_workflow() -> StateGraph:
    """Create the competitive intelligence analysis workflow

    Workflow:
    1. Research (with retry up to 3x)
    2. Feature Extraction
    3. Comparison (with retry up to 2x)
    4. Visualization (conditional on comparison success)
    5. Strategy (always runs)
    """
    logger.info("Building LangGraph workflow...")

    workflow = StateGraph(CompetitiveState)

    # Add agent nodes
    workflow.add_node("research", research_agent)
    workflow.add_node("extract", feature_extraction_agent)
    workflow.add_node("comparison", comparison_agent)
    workflow.add_node("visualize", visualization_agent)
    workflow.add_node("strategy", strategy_agent)

    # Set entry point
    workflow.set_entry_point("research")

    # Research -> Feature Extraction (with retry logic)
    workflow.add_conditional_edges(
        "research",
        should_retry_research,
        {
            "extract": "extract",
            "research": "research",  # Retry loop
            "end": END
        }
    )

    # Feature Extraction -> Comparison (always)
    workflow.add_edge("extract", "comparison")

    # Comparison -> Visualization or Strategy (with retry logic)
    workflow.add_conditional_edges(
        "comparison",
        should_retry_comparison,
        {
            "visualize": "visualize",
            "comparison": "comparison",  # Retry loop
            "strategy": "strategy"  # Skip visualization
        }
    )

    # Visualization -> Strategy (always)
    workflow.add_edge("visualize", "strategy")

    # Strategy -> END (workflow complete)
    workflow.add_edge("strategy", END)

    logger.info("[OK] LangGraph workflow built successfully")
    return workflow


# Compile the workflow
workflow = create_workflow()
app = workflow.compile()


def analyze_company(
    company_name: str,
    include_visualizations: bool = True
) -> Dict[str, Any]:
    """Analyze a company and generate competitive intelligence report

    Args:
        company_name: Name of company to analyze
        include_visualizations: Whether to generate charts

    Returns:
        Final state dictionary with all analysis results
    """
    logger.info("="*60)
    logger.info(f"Starting competitive intelligence analysis: {company_name}")
    logger.info("="*60)

    workflow_start = time.time()

    # Create initial state
    initial_state = create_initial_state(
        company_name=company_name,
        include_visualizations=include_visualizations
    )
    initial_state["status"] = "running"

    try:
        # Run the LangGraph workflow
        final_state = app.invoke(initial_state)

        # Calculate total workflow time
        workflow_duration = (time.time() - workflow_start) * 1000
        final_state["end_time"] = datetime.now().isoformat()

        # Determine final status
        if final_state.get("error"):
            final_state["status"] = "failed"
        elif final_state.get("strategic_insights"):
            final_state["status"] = "completed"
        else:
            final_state["status"] = "partial"

        # Log summary
        logger.info("="*60)
        logger.info(f"Analysis completed: {final_state['status'].upper()}")
        logger.info(f"Total time: {workflow_duration:.0f}ms ({workflow_duration/1000:.1f}s)")
        logger.info(f"Agents executed: {len(final_state.get('agent_trace', []))}")
        logger.info(f"Total tokens: {final_state.get('total_tokens', 0)}")
        logger.info(f"Total cost: ${final_state.get('total_cost', 0.0):.4f}")

        if final_state.get("visualizations"):
            logger.info(f"Visualizations: {len(final_state['visualizations'])}")

        # Per-agent breakdown
        logger.info("\nAgent Breakdown:")
        for trace in final_state.get("agent_trace", []):
            agent_name = trace.get("agent", "unknown")
            tokens = trace.get("tokens", 0)
            cost = trace.get("cost_usd", 0.0)
            duration = trace.get("duration_ms", 0)
            logger.info(f"  {agent_name:20s}: {tokens:5d} tokens, ${cost:.4f}, {duration:.0f}ms")

        logger.info("="*60)

        return final_state

    except Exception as e:
        logger.error(f"[ERROR] Workflow failed with exception: {e}")

        # Return partial state with error
        initial_state["status"] = "failed"
        initial_state["error"] = str(e)
        initial_state["end_time"] = datetime.now().isoformat()

        return initial_state


def save_report(state: Dict[str, Any], output_file: str = None) -> str:
    """Save analysis report to markdown file

    Args:
        state: Final state from analysis
        output_file: Optional output file path

    Returns:
        Path to saved report
    """
    from pathlib import Path

    # Determine output directory - use same directory as visualizations if they exist
    if not output_file:
        visualizations = state.get("visualizations", [])

        if visualizations:
            # Use the same directory as the visualizations
            viz_path = Path(visualizations[0])
            output_dir = viz_path.parent
            output_file = output_dir / "report.md"
        else:
            # Create new directory if no visualizations
            company_name = state["company_name"].lower().replace(" ", "_")
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = f"outputs/{company_name}_{timestamp}/report.md"

    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Build report content
    report = f"""# Competitive Intelligence Report: {state['company_name']}

**Generated:** {state.get('end_time', 'Unknown')}
**Status:** {state.get('status', 'Unknown')}

---

## Research Summary

"""

    # Add research data
    research_data = state.get("research_data", {})
    if research_data:
        report += f"""**Website:** {research_data.get('website', 'N/A')}
**Products:** {', '.join(research_data.get('products', ['N/A']))}
**Target Market:** {research_data.get('target_market', 'N/A')}

**Key Features:**
"""
        for feature in research_data.get('key_features', []):
            report += f"- {feature}\n"

    # Add feature scores
    features = state.get("features", {})
    if features:
        report += "\n## Feature Scores (0-10)\n\n"
        for dimension, data in features.get("features", {}).items():
            report += f"- **{dimension.replace('_', ' ').title()}:** {data['score']}/10 - {data['reason']}\n"

    # Add competitors
    competitors = state.get("competitors", [])
    if competitors:
        report += f"\n## Competitors\n\n"
        report += f"{', '.join(competitors)}\n"

    # Add strategic insights
    insights = state.get("strategic_insights")
    if insights:
        report += f"\n{insights}\n"

    # Add visualizations
    visualizations = state.get("visualizations", [])
    if visualizations:
        report += "\n## Visualizations\n\n"
        for viz_path in visualizations:
            viz_name = Path(viz_path).name
            # Use explicit relative path without bullets for better markdown viewer compatibility
            viz_title = viz_name.replace('_', ' ').replace('.png', '').title()
            report += f"![{viz_title}](./{viz_name})\n\n"

    # Add execution trace
    report += "\n---\n\n## Execution Trace\n\n"
    report += f"**Total Tokens:** {state.get('total_tokens', 0):,}\n"
    report += f"**Total Cost:** ${state.get('total_cost', 0.0):.4f}\n"

    # Calculate total execution time
    total_duration = sum(t.get("duration_ms", 0) for t in state.get("agent_trace", []))
    report += f"**Total Time:** {total_duration/1000:.1f}s\n\n"

    # Add table header
    report += "| Agent | Status | Tokens | Cost | Time |\n"
    report += "|-------|--------|--------|------|------|\n"

    for trace in state.get("agent_trace", []):
        agent = trace.get("agent", "unknown").replace("_", " ").title()
        status = "[OK]" if trace.get("status") == "success" else "[ERROR]"
        duration = trace.get("duration_ms", 0)
        tokens = trace.get("tokens", 0)
        cost = trace.get("cost_usd", 0.0)

        # Format tokens - show dash for computational agents
        token_display = f"{tokens:,}" if tokens > 0 else "—"
        cost_display = f"${cost:.4f}" if cost > 0 else "—"

        report += f"| {agent} | {status} | {token_display} | {cost_display} | {duration:.0f}ms |\n"

    report += "\n*Note: Visualization agent uses computational methods (matplotlib/plotly) without LLM calls.*\n"

    # Write report
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(report)

    logger.info(f"Report saved: {output_path}")
    return str(output_path)


if __name__ == "__main__":
    # Test the full workflow
    print("Testing LangGraph Workflow...\n")

    result = analyze_company("LangChain", include_visualizations=True)

    print("\n" + "="*60)
    print(f"Status: {result['status']}")
    print(f"Agents executed: {len(result.get('agent_trace', []))}")

    if result.get("strategic_insights"):
        print("\nStrategic Insights:")
        print("-"*60)
        print(result["strategic_insights"])

    if result.get("visualizations"):
        print(f"\nVisualizations: {len(result['visualizations'])}")
        for viz in result["visualizations"]:
            print(f"  - {viz}")

    # Save report
    report_path = save_report(result)
    print(f"\nReport saved: {report_path}")
