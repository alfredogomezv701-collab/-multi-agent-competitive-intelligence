"""Visualization Agent - Generates charts based on available data"""

from typing import Dict, Any, List
from pathlib import Path
from datetime import datetime
from src.tools.chart_generator import chart_generator
from src.config import config
from src.observability import logger
import time


def visualization_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """Visualization agent - generates appropriate charts

    Analyzes available data and creates visualizations:
    - Radar chart for feature comparisons (always if comparison_matrix exists)
    - Bar chart for pricing data (if available)
    - Scatter plot for market positioning (if appropriate)

    Args:
        state: Current workflow state

    Returns:
        Updated state with visualizations list
    """
    logger.info("[VIZ] Visualization Agent starting")
    start_time = time.time()

    visualizations = []
    company_name = state["company_name"]

    try:
        comparison_matrix = state.get("comparison_matrix")
        research_data = state.get("research_data")

        if not comparison_matrix:
            logger.warning("No comparison data available, skipping visualization")
            state["visualizations"] = []
            return state

        # Create output directory for this analysis
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_company_name = company_name.lower().replace(" ", "_").replace(".", "")
        output_subdir = f"{safe_company_name}_{timestamp}"
        output_path = Path(config.OUTPUT_DIR) / output_subdir
        output_path.mkdir(parents=True, exist_ok=True)

        logger.info(f"Creating visualizations in: {output_path}")

        # 1. Radar Chart - Feature Comparison (PRIMARY VISUALIZATION)
        logger.info("Generating radar chart for feature comparison...")
        radar_data = {}

        # Build radar data from comparison matrix
        for dimension, scores in comparison_matrix.items():
            for company, score in scores.items():
                if company not in radar_data:
                    radar_data[company] = {}
                radar_data[company][dimension] = score

        if radar_data:
            radar_file = chart_generator.generate_radar_chart(
                data=radar_data,
                title=f"Feature Comparison: {company_name} vs Competitors",
                filename=f"{output_subdir}/feature_radar.png",
                max_value=10.0
            )

            if radar_file:
                visualizations.append(radar_file)
                logger.info(f"[OK] Radar chart created: {radar_file}")

        # 2. Bar Chart - Average Scores by Company
        logger.info("Generating bar chart for overall scores...")
        avg_scores = {}
        for company in radar_data.keys():
            scores = list(radar_data[company].values())
            avg_scores[company] = sum(scores) / len(scores) if scores else 0

        if avg_scores:
            bar_file = chart_generator.generate_bar_chart(
                data=avg_scores,
                title=f"Overall Capability Scores: {company_name} vs Competitors",
                ylabel="Average Score (0-10)",
                filename=f"{output_subdir}/overall_scores.png"
            )

            if bar_file:
                visualizations.append(bar_file)
                logger.info(f"[OK] Bar chart created: {bar_file}")

        # 3. Pricing Bar Chart (if pricing data available)
        if research_data and research_data.get("pricing_tiers"):
            logger.info("Generating pricing comparison chart...")
            pricing_data = {}

            # Extract pricing from research data
            for tier in research_data["pricing_tiers"]:
                tier_name = tier.get("name", "Unknown")
                price_str = tier.get("price", "0")

                # Try to extract numeric price
                try:
                    # Remove common currency symbols and text
                    numeric_str = price_str.replace("$", "").replace("€", "").replace(",", "")
                    numeric_str = "".join(c for c in numeric_str if c.isdigit() or c == ".")

                    if numeric_str:
                        price = float(numeric_str)
                        # If the price looks like a monthly price, use it
                        if price < 10000:  # Reasonable monthly price threshold
                            pricing_data[f"{company_name} - {tier_name}"] = price
                except:
                    pass

            if pricing_data and len(pricing_data) > 1:
                pricing_file = chart_generator.generate_bar_chart(
                    data=pricing_data,
                    title=f"Pricing Tiers: {company_name}",
                    ylabel="Price ($/month)",
                    filename=f"{output_subdir}/pricing_tiers.png"
                )

                if pricing_file:
                    visualizations.append(pricing_file)
                    logger.info(f"[OK] Pricing chart created: {pricing_file}")

        # Calculate duration and update state
        duration_ms = (time.time() - start_time) * 1000

        state["visualizations"] = visualizations

        # Add to agent trace
        state.setdefault("agent_trace", []).append({
            "agent": "visualization",
            "status": "success",
            "duration_ms": duration_ms,
            "charts_generated": len(visualizations),
            "output_dir": str(output_path)
        })

        logger.info(f"[OK] Visualization completed: {len(visualizations)} charts, {duration_ms:.0f}ms")
        return state

    except Exception as e:
        logger.error(f"[ERROR] Visualization failed: {e}")
        # Partial success is OK - return what we have
        state["visualizations"] = visualizations
        state.setdefault("agent_trace", []).append({
            "agent": "visualization",
            "status": "partial",
            "error": str(e),
            "charts_generated": len(visualizations)
        })
        return state


if __name__ == "__main__":
    # Test the visualization agent
    from src.state import create_initial_state

    print("Testing Visualization Agent...\n")

    # Mock state with comparison data
    test_state = create_initial_state("LangChain")
    test_state["comparison_matrix"] = {
        "agent_framework": {"LangChain": 9, "LlamaIndex": 7, "Haystack": 6},
        "observability": {"LangChain": 9, "LlamaIndex": 6, "Haystack": 5},
        "deployment": {"LangChain": 7, "LlamaIndex": 6, "Haystack": 7},
        "integrations": {"LangChain": 9, "LlamaIndex": 7, "Haystack": 6},
        "documentation": {"LangChain": 8, "LlamaIndex": 7, "Haystack": 6}
    }
    test_state["research_data"] = {
        "pricing_tiers": [
            {"name": "Free", "price": "$0"},
            {"name": "Plus", "price": "$39/mo"},
            {"name": "Enterprise", "price": "Custom"}
        ]
    }

    result_state = visualization_agent(test_state)

    if result_state.get("visualizations"):
        print(f"[OK] Visualization successful!")
        print(f"Generated {len(result_state['visualizations'])} charts:")
        for viz in result_state["visualizations"]:
            print(f"  - {viz}")
    else:
        print("[ERROR] No visualizations generated")
