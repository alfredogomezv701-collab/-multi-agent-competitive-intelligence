"""Research Agent - Gathers company information from web sources"""

from typing import Dict, Any
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_community.callbacks import get_openai_callback
from src.tools.web_search import web_search
from src.config import config
from src.observability import logger
import json
import time


RESEARCH_PROMPT = """You are a competitive intelligence research agent analyzing web search results.

Company to research: {company_name}

Search Results:
{search_results}

Your task:
Extract key information and return VALID JSON in this exact format:

{{
  "company": "Company name",
  "website": "Official website URL or null",
  "products": ["Product 1", "Product 2"],
  "pricing_tiers": [
    {{"name": "Tier name", "price": "Price string (e.g. '$39/mo' or 'Free')"}}
  ],
  "target_market": "Brief description of target customers",
  "key_features": ["Feature 1", "Feature 2", "Feature 3"],
  "tech_stack": ["Technology 1", "Technology 2"],
  "sources": ["URL 1", "URL 2"]
}}

Rules:
- Return ONLY valid JSON, no markdown or explanation
- Use null for missing information, not empty strings
- Include at least 2-3 sources from the search results
- Extract all pricing tiers if available
- Be concise but informative

JSON:"""


def research_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """Research agent - gathers company information from web

    Args:
        state: Current workflow state

    Returns:
        Updated state with research_data
    """
    try:
        logger.info(f"[DEBUG] research_agent called with state keys: {list(state.keys())}")
        company_name = state["company_name"]
        attempts = state.get("research_attempts", 0)

        logger.info(f"[RESEARCH] Research Agent starting: {company_name} (attempt {attempts + 1})")
        start_time = time.time()
    except Exception as e:
        logger.error(f"[CRITICAL] research_agent initialization failed: {e}")
        logger.error(f"[CRITICAL] State type: {type(state)}, State: {state}")
        state["error"] = f"Research agent initialization failed: {str(e)}"
        state["research_attempts"] = state.get("research_attempts", 0) + 1
        return state

    try:
        # Perform web search
        search_results = web_search.search_company(company_name)

        if not search_results:
            raise ValueError("No search results found")

        # Format results for LLM
        formatted_results = "\n\n".join([
            f"[{i+1}] Title: {r['title']}\n    URL: {r['url']}\n    Content: {r['content']}"
            for i, r in enumerate(search_results[:5])
        ])

        # Call LLM to extract structured data with cost tracking
        llm = ChatOpenAI(
            model=config.LLM_MODEL,
            temperature=config.LLM_TEMPERATURE,
            max_tokens=config.MAX_TOKENS
        )

        prompt = ChatPromptTemplate.from_template(RESEARCH_PROMPT)
        chain = prompt | llm

        # Track tokens and cost
        with get_openai_callback() as cb:
            response = chain.invoke({
                "company_name": company_name,
                "search_results": formatted_results
            })

            # Update cumulative tokens and cost
            state["total_tokens"] = state.get("total_tokens", 0) + cb.total_tokens
            state["total_cost"] = state.get("total_cost", 0.0) + cb.total_cost

            tokens_used = cb.total_tokens
            cost_usd = cb.total_cost

        # Parse JSON response
        content = response.content.strip()

        # Remove markdown code blocks if present
        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]

        research_data = json.loads(content.strip())

        # Calculate duration and update state
        duration_ms = (time.time() - start_time) * 1000

        state["research_data"] = research_data
        state["research_attempts"] = attempts + 1

        # Add to agent trace
        state.setdefault("agent_trace", []).append({
            "agent": "research",
            "status": "success",
            "duration_ms": duration_ms,
            "tokens": tokens_used,
            "cost_usd": cost_usd,
            "products_found": len(research_data.get("products", [])),
            "sources": len(research_data.get("sources", []))
        })

        logger.info(f"[OK] Research completed: {len(research_data.get('products', []))} products, {tokens_used} tokens, ${cost_usd:.4f}, {duration_ms:.0f}ms")
        return state

    except json.JSONDecodeError as e:
        logger.error(f"[ERROR] Failed to parse JSON from LLM: {e}")
        state["research_attempts"] = attempts + 1
        state["error"] = f"JSON parsing error: {str(e)}"
        return state

    except Exception as e:
        logger.error(f"[ERROR] Research failed: {e}")
        state["research_attempts"] = attempts + 1
        state["error"] = str(e)
        return state


if __name__ == "__main__":
    # Test the research agent
    from src.state import create_initial_state

    print("Testing Research Agent...\n")

    test_state = create_initial_state("LangChain", include_visualizations=True)
    result_state = research_agent(test_state)

    if result_state.get("research_data"):
        print("[OK] Research successful!")
        print(json.dumps(result_state["research_data"], indent=2))
    else:
        print(f"[ERROR] Research failed: {result_state.get('error')}")
