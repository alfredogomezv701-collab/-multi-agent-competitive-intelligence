"""Feature Extraction Agent - Scores company capabilities"""

from typing import Dict, Any
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_community.callbacks import get_openai_callback
from src.config import config
from src.observability import logger
import json
import time


FEATURE_PROMPT = """You are a feature extraction and scoring agent for competitive intelligence.

Company: {company_name}

Research Data:
{research_data}

Your task:
Score this company on 5 key dimensions (0-10 scale) based on the research data.

Scoring Guidelines:
- 9-10: Industry leading, best-in-class, sets the standard
- 7-8: Strong capability, competitive, good implementation
- 5-6: Adequate/basic capability, room for improvement
- 3-4: Limited capability, significant gaps
- 1-2: Minimal capability, early stage
- 0: No capability or no evidence

Dimensions:
1. **agent_framework** - Agent orchestration and workflow capabilities
   - 9-10: Advanced multi-agent orchestration, state management, complex workflows
   - 7-8: Good agent support, basic orchestration
   - 5-6: Simple agent capabilities, limited orchestration
   - 3-4: Basic scripting only, no real agent framework

2. **observability** - Monitoring, debugging, and tracing tools
   - 9-10: Comprehensive tracing, debugging UI, performance analytics, production monitoring
   - 7-8: Good logging and basic debugging tools
   - 5-6: Basic logging, limited visibility
   - 3-4: Minimal logging, no debugging tools

3. **deployment** - Infrastructure and deployment support
   - 9-10: Fully managed, auto-scaling, multi-cloud, enterprise-ready
   - 7-8: Good deployment options, some managed features
   - 5-6: Self-hosted required, basic deployment support
   - 3-4: Manual deployment, limited infrastructure

4. **integrations** - Ecosystem breadth and integration options
   - 9-10: 50+ integrations, major platforms, extensive ecosystem
   - 7-8: 20-50 integrations, good coverage
   - 5-6: 10-20 integrations, basic coverage
   - 3-4: <10 integrations, limited ecosystem

5. **documentation** - Documentation quality and completeness
   - 9-10: Comprehensive docs, tutorials, examples, API reference, community guides
   - 7-8: Good docs, some examples, clear getting started
   - 5-6: Basic docs, minimal examples
   - 3-4: Sparse docs, unclear guidance

For each dimension:
- Provide brief reason (1 sentence) citing specific evidence
- If information is insufficient, estimate conservatively and mention uncertainty

Return VALID JSON in this exact format:

{{
  "features": {{
    "agent_framework": {{"score": 8, "reason": "Strong multi-agent orchestration with LangGraph"}},
    "observability": {{"score": 9, "reason": "LangSmith provides comprehensive tracing and debugging"}},
    "deployment": {{"score": 7, "reason": "Good cloud deployment support but requires setup"}},
    "integrations": {{"score": 9, "reason": "Extensive integrations with LLM providers and tools"}},
    "documentation": {{"score": 8, "reason": "Comprehensive docs with tutorials and examples"}}
  }}
}}

Rules:
- Return ONLY valid JSON
- All scores must be integers 0-10
- Reasons must be evidence-based, not generic
- If information is insufficient for a dimension, estimate conservatively

JSON:"""


def feature_extraction_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """Feature extraction agent - scores company capabilities

    Args:
        state: Current workflow state with research_data

    Returns:
        Updated state with features
    """
    logger.info("[COMPARISON] Feature Extraction Agent starting")
    start_time = time.time()

    try:
        research_data = state.get("research_data")
        if not research_data:
            raise ValueError("No research data available")

        company_name = state["company_name"]

        # Call LLM to score features with cost tracking
        llm = ChatOpenAI(
            model=config.LLM_MODEL,
            temperature=config.LLM_TEMPERATURE,
            max_tokens=config.MAX_TOKENS
        )

        prompt = ChatPromptTemplate.from_template(FEATURE_PROMPT)
        chain = prompt | llm

        # Track tokens and cost
        with get_openai_callback() as cb:
            response = chain.invoke({
                "company_name": company_name,
                "research_data": json.dumps(research_data, indent=2)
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

        features = json.loads(content.strip())

        # Validate scores are within range
        for dimension, data in features["features"].items():
            score = data["score"]
            if not (0 <= score <= 10):
                logger.warning(f"Score {score} for {dimension} out of range, clamping")
                data["score"] = max(0, min(10, score))

        # Calculate duration and update state
        duration_ms = (time.time() - start_time) * 1000

        state["features"] = features

        # Add to agent trace
        avg_score = sum(f["score"] for f in features["features"].values()) / len(features["features"])
        state.setdefault("agent_trace", []).append({
            "agent": "feature_extraction",
            "status": "success",
            "duration_ms": duration_ms,
            "tokens": tokens_used,
            "cost_usd": cost_usd,
            "avg_score": round(avg_score, 1)
        })

        logger.info(f"[OK] Feature extraction completed: avg score {avg_score:.1f}/10, {tokens_used} tokens, ${cost_usd:.4f}, {duration_ms:.0f}ms")
        return state

    except json.JSONDecodeError as e:
        logger.error(f"[ERROR] Failed to parse JSON from LLM: {e}")
        state["error"] = f"JSON parsing error: {str(e)}"
        return state

    except Exception as e:
        logger.error(f"[ERROR] Feature extraction failed: {e}")
        state["error"] = str(e)
        return state


if __name__ == "__main__":
    # Test the feature extraction agent
    from src.state import create_initial_state

    print("Testing Feature Extraction Agent...\n")

    # Mock research data
    test_state = create_initial_state("LangChain")
    test_state["research_data"] = {
        "company": "LangChain",
        "products": ["LangChain", "LangSmith", "LangGraph"],
        "key_features": ["Agent orchestration", "LLM integrations", "Observability tools"],
        "target_market": "Developers building LLM applications"
    }

    result_state = feature_extraction_agent(test_state)

    if result_state.get("features"):
        print("[OK] Feature extraction successful!")
        print(json.dumps(result_state["features"], indent=2))
    else:
        print(f"[ERROR] Feature extraction failed: {result_state.get('error')}")
