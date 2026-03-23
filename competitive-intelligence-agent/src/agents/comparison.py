"""Comparison Agent - Identifies competitors and compares capabilities"""

from typing import Dict, Any
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_community.callbacks import get_openai_callback
from src.tools.web_search import web_search
from src.config import config
from src.observability import logger
import json
import time


COMPARISON_PROMPT = """You are a competitive comparison agent.

Target Company: {company_name}
Target Company Features:
{company_features}

Competitor Search Results:
{competitor_info}

Your task:
1. Identify 3-5 direct competitors from the search results
2. Score each competitor on the same 5 dimensions (0-10 scale)
3. Create a comparison matrix

Dimensions to score:
- agent_framework: Agent orchestration capabilities
- observability: Monitoring and debugging tools
- deployment: Infrastructure support
- integrations: Ecosystem breadth
- documentation: Documentation quality

Return VALID JSON in this exact format:

{{
  "competitors": ["Competitor 1", "Competitor 2", "Competitor 3"],
  "comparison_matrix": {{
    "agent_framework": {{
      "{company_name}": 9,
      "Competitor 1": 7,
      "Competitor 2": 8,
      "Competitor 3": 6
    }},
    "observability": {{
      "{company_name}": 9,
      "Competitor 1": 6,
      "Competitor 2": 7,
      "Competitor 3": 5
    }},
    "deployment": {{...}},
    "integrations": {{...}},
    "documentation": {{...}}
  }}
}}

Rules:
- Include the target company in comparison_matrix with its original scores
- All scores must be integers 0-10
- Base competitor scores on evidence from search results
- If information is limited, make reasonable estimates based on company type
- Return ONLY valid JSON

JSON:"""


def comparison_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """Comparison agent - finds and compares competitors

    Args:
        state: Current workflow state with features

    Returns:
        Updated state with competitors and comparison_matrix
    """
    company_name = state["company_name"]
    attempts = state.get("comparison_attempts", 0)

    logger.info(f"[COMPARISON] Comparison Agent starting: {company_name} (attempt {attempts + 1})")
    start_time = time.time()

    try:
        features = state.get("features")
        if not features:
            raise ValueError("No features available")

        # Extract company scores from features
        company_scores = {
            dimension: data["score"]
            for dimension, data in features["features"].items()
        }

        # Search for competitors
        search_results = web_search.search_competitors(company_name)

        if not search_results:
            raise ValueError("No competitor information found")

        # Format competitor search results
        formatted_results = "\n\n".join([
            f"[{i+1}] {r['title']}\n    {r['content'][:300]}..."
            for i, r in enumerate(search_results[:5])
        ])

        # Call LLM to identify and score competitors with cost tracking
        llm = ChatOpenAI(
            model=config.LLM_MODEL,
            temperature=config.LLM_TEMPERATURE,
            max_tokens=config.MAX_TOKENS
        )

        prompt = ChatPromptTemplate.from_template(COMPARISON_PROMPT)
        chain = prompt | llm

        # Track tokens and cost
        with get_openai_callback() as cb:
            response = chain.invoke({
                "company_name": company_name,
                "company_features": json.dumps(company_scores, indent=2),
                "competitor_info": formatted_results
            })

            # Update cumulative tokens and cost
            state["total_tokens"] = state.get("total_tokens", 0) + cb.total_tokens
            state["total_cost"] = state.get("total_cost", 0.0) + cb.total_cost

            tokens_used = cb.total_tokens
            cost_usd = cb.total_cost

        # Parse JSON response
        content = response.content.strip()
        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]

        comparison = json.loads(content.strip())

        # Validate comparison matrix structure
        if "competitors" not in comparison or "comparison_matrix" not in comparison:
            raise ValueError("Invalid comparison structure")

        # Calculate duration and update state
        duration_ms = (time.time() - start_time) * 1000

        state["competitors"] = comparison["competitors"]
        state["comparison_matrix"] = comparison["comparison_matrix"]
        state["comparison_attempts"] = attempts + 1

        # Add to agent trace
        state.setdefault("agent_trace", []).append({
            "agent": "comparison",
            "status": "success",
            "duration_ms": duration_ms,
            "tokens": tokens_used,
            "cost_usd": cost_usd,
            "competitors_found": len(comparison["competitors"])
        })

        logger.info(f"[OK] Comparison completed: {len(comparison['competitors'])} competitors, {tokens_used} tokens, ${cost_usd:.4f}, {duration_ms:.0f}ms")
        return state

    except json.JSONDecodeError as e:
        logger.error(f"[ERROR] Failed to parse JSON from LLM: {e}")
        state["comparison_attempts"] = attempts + 1
        state["error"] = f"JSON parsing error: {str(e)}"
        return state

    except Exception as e:
        logger.error(f"[ERROR] Comparison failed: {e}")
        state["comparison_attempts"] = attempts + 1
        state["error"] = str(e)
        return state


if __name__ == "__main__":
    # Test the comparison agent
    from src.state import create_initial_state

    print("Testing Comparison Agent...\n")

    # Mock state with features
    test_state = create_initial_state("LangChain")
    test_state["features"] = {
        "features": {
            "agent_framework": {"score": 9, "reason": "Strong"},
            "observability": {"score": 9, "reason": "LangSmith"},
            "deployment": {"score": 7, "reason": "Good"},
            "integrations": {"score": 9, "reason": "Extensive"},
            "documentation": {"score": 8, "reason": "Comprehensive"}
        }
    }

    result_state = comparison_agent(test_state)

    if result_state.get("comparison_matrix"):
        print("[OK] Comparison successful!")
        print(f"Competitors: {result_state['competitors']}")
        print("\nComparison Matrix:")
        print(json.dumps(result_state["comparison_matrix"], indent=2))
    else:
        print(f"[ERROR] Comparison failed: {result_state.get('error')}")
