"""Strategy Agent - Generates business insights and recommendations"""

from typing import Dict, Any
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_community.callbacks import get_openai_callback
from src.config import config
from src.observability import logger
import json
import time


STRATEGY_PROMPT = """You are a business strategy consultant analyzing competitive intelligence data.

Company: {company_name}

Research Summary:
{research_summary}

Feature Scores (0-10):
{feature_scores}

Competitive Comparison:
{comparison_summary}

Your task:
Generate strategic insights in clear, actionable markdown format.

Structure:
## Competitive Strengths
- List 2-3 key strengths where this company leads or excels
- Be specific with scores/evidence

## Gaps & Weaknesses
- List 2-3 areas where competitors outperform
- Quantify gaps where possible

## Market Positioning
- Describe their market position (enterprise vs indie, pricing tier, target segment)
- How do they differentiate?

## Strategic Insights
- 2-3 actionable observations
- Opportunities or threats to watch
- Recommended focus areas

Guidelines:
- Be concise (200-300 words total)
- Use bullet points
- Include specific scores/metrics
- Be analytical, not generic
- Focus on actionable insights

Write the analysis:"""


def strategy_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """Strategy agent - generates business insights

    Args:
        state: Current workflow state with all analysis data

    Returns:
        Updated state with strategic_insights
    """
    logger.info("[STRATEGY] Strategy Agent starting")
    start_time = time.time()

    try:
        company_name = state["company_name"]
        research_data = state.get("research_data", {})
        features = state.get("features", {})
        comparison_matrix = state.get("comparison_matrix", {})
        competitors = state.get("competitors", [])

        # Prepare summaries for LLM
        research_summary = f"""
- Products: {', '.join(research_data.get('products', ['Unknown']))}
- Target Market: {research_data.get('target_market', 'Unknown')}
- Key Features: {', '.join(research_data.get('key_features', [])[:3])}
"""

        feature_scores = {}
        if features.get("features"):
            feature_scores = {
                dim: data["score"]
                for dim, data in features["features"].items()
            }

        # Create comparison summary
        comparison_summary = f"Competitors analyzed: {', '.join(competitors)}\n\n"
        if comparison_matrix:
            for dimension, scores in comparison_matrix.items():
                company_score = scores.get(company_name, 0)
                avg_competitor_score = sum(
                    s for c, s in scores.items() if c != company_name
                ) / max(len(scores) - 1, 1)

                comparison_summary += f"- {dimension.replace('_', ' ').title()}: "
                comparison_summary += f"{company_name} ({company_score}) vs "
                comparison_summary += f"competitors avg ({avg_competitor_score:.1f})\n"

        # Call LLM to generate insights with cost tracking
        llm = ChatOpenAI(
            model=config.LLM_MODEL,
            temperature=0.3,  # Slightly higher temperature for creative insights
            max_tokens=config.MAX_TOKENS
        )

        prompt = ChatPromptTemplate.from_template(STRATEGY_PROMPT)
        chain = prompt | llm

        # Track tokens and cost
        with get_openai_callback() as cb:
            response = chain.invoke({
                "company_name": company_name,
                "research_summary": research_summary,
                "feature_scores": json.dumps(feature_scores, indent=2),
                "comparison_summary": comparison_summary
            })

            # Update cumulative tokens and cost
            state["total_tokens"] = state.get("total_tokens", 0) + cb.total_tokens
            state["total_cost"] = state.get("total_cost", 0.0) + cb.total_cost

            tokens_used = cb.total_tokens
            cost_usd = cb.total_cost

        strategic_insights = response.content.strip()

        # Calculate duration and update state
        duration_ms = (time.time() - start_time) * 1000

        state["strategic_insights"] = strategic_insights

        # Add to agent trace
        state.setdefault("agent_trace", []).append({
            "agent": "strategy",
            "status": "success",
            "duration_ms": duration_ms,
            "tokens": tokens_used,
            "cost_usd": cost_usd,
            "insights_length": len(strategic_insights)
        })

        logger.info(f"[OK] Strategy completed: {len(strategic_insights)} chars, {tokens_used} tokens, ${cost_usd:.4f}, {duration_ms:.0f}ms")
        return state

    except Exception as e:
        logger.error(f"[ERROR] Strategy failed: {e}")
        state["error"] = str(e)
        return state


if __name__ == "__main__":
    # Test the strategy agent
    from src.state import create_initial_state

    print("Testing Strategy Agent...\n")

    # Mock state with all data
    test_state = create_initial_state("LangChain")
    test_state["research_data"] = {
        "products": ["LangChain", "LangSmith", "LangGraph"],
        "target_market": "Developers building LLM applications",
        "key_features": ["Agent orchestration", "Observability", "Integrations"]
    }
    test_state["features"] = {
        "features": {
            "agent_framework": {"score": 9, "reason": "Strong"},
            "observability": {"score": 9, "reason": "LangSmith"},
            "deployment": {"score": 7, "reason": "Good"},
            "integrations": {"score": 9, "reason": "Extensive"},
            "documentation": {"score": 8, "reason": "Comprehensive"}
        }
    }
    test_state["competitors"] = ["LlamaIndex", "Haystack", "Semantic Kernel"]
    test_state["comparison_matrix"] = {
        "agent_framework": {"LangChain": 9, "LlamaIndex": 7, "Haystack": 6},
        "observability": {"LangChain": 9, "LlamaIndex": 6, "Haystack": 5}
    }

    result_state = strategy_agent(test_state)

    if result_state.get("strategic_insights"):
        print("[OK] Strategy successful!\n")
        print("="*60)
        print(result_state["strategic_insights"])
        print("="*60)
    else:
        print(f"[ERROR] Strategy failed: {result_state.get('error')}")
