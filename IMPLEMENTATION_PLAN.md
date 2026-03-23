# Implementation Plan: Competitive Intelligence Analyzer

## Overview
This document provides a detailed, step-by-step implementation plan for building the Competitive Intelligence Analyzer with LangGraph. Follow these phases in order, testing as you go.

**Total estimated time: 4-6 hours**

---

## Phase 1: Foundation & Setup (1 hour)

### 1.1 Project Structure (15 min)
```bash
cd C:\Users\Bruce\job_scout\projects\multi-agent-orchestration
mkdir competitive-intelligence-agent
cd competitive-intelligence-agent

# Create directory structure
mkdir src
mkdir src/agents
mkdir src/tools
mkdir tests
mkdir examples
mkdir outputs
```

### 1.2 Dependencies (15 min)

Create `requirements.txt`:
```
# Core framework
langgraph>=0.1.0
langchain>=0.1.0
langchain-openai>=0.1.0
langchain-anthropic>=0.1.0

# LLM providers (choose one or both)
openai>=1.0.0
anthropic>=0.18.0

# Web search
tavily-python>=0.3.0

# Visualization
matplotlib>=3.8.0
plotly>=5.18.0
pandas>=2.1.0
numpy>=1.26.0

# API
fastapi>=0.109.0
uvicorn>=0.27.0
pydantic>=2.5.0

# Utilities
python-dotenv>=1.0.0
requests>=2.31.0
beautifulsoup4>=4.12.0

# Dev/testing
pytest>=7.4.0
```

Install:
```bash
pip install -r requirements.txt
```

### 1.3 Configuration (15 min)

Create `.env.example`:
```
# LLM Provider (choose one)
OPENAI_API_KEY=your_openai_key_here
ANTHROPIC_API_KEY=your_anthropic_key_here

# Web Search
TAVILY_API_KEY=your_tavily_key_here

# Model settings
LLM_MODEL=gpt-4o-mini
LLM_TEMPERATURE=0.0
MAX_TOKENS=2000

# Logging
LOG_LEVEL=INFO
```

Create `src/config.py`:
```python
import os
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

class Config:
    # LLM settings
    OPENAI_API_KEY: Optional[str] = os.getenv("OPENAI_API_KEY")
    ANTHROPIC_API_KEY: Optional[str] = os.getenv("ANTHROPIC_API_KEY")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "gpt-4o-mini")
    LLM_TEMPERATURE: float = float(os.getenv("LLM_TEMPERATURE", "0.0"))
    MAX_TOKENS: int = int(os.getenv("MAX_TOKENS", "2000"))

    # Search settings
    TAVILY_API_KEY: Optional[str] = os.getenv("TAVILY_API_KEY")

    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # Output directory
    OUTPUT_DIR: str = "outputs"

    @classmethod
    def validate(cls):
        """Validate required config"""
        if not cls.OPENAI_API_KEY and not cls.ANTHROPIC_API_KEY:
            raise ValueError("Must provide OPENAI_API_KEY or ANTHROPIC_API_KEY")
        if not cls.TAVILY_API_KEY:
            raise ValueError("Must provide TAVILY_API_KEY")

config = Config()
```

### 1.4 State Schema (15 min)

Create `src/state.py`:
```python
from typing import TypedDict, Optional, List, Dict, Any
from datetime import datetime

class CompetitiveState(TypedDict, total=False):
    """State for competitive intelligence workflow"""

    # Input
    company_name: str
    include_visualizations: bool

    # Agent outputs
    research_data: Optional[Dict[str, Any]]
    features: Optional[Dict[str, Any]]
    competitors: Optional[List[str]]
    comparison_matrix: Optional[Dict[str, Any]]
    visualizations: Optional[List[str]]
    strategic_insights: Optional[str]

    # Metadata
    agent_trace: List[Dict[str, Any]]
    total_tokens: int
    total_cost: float
    start_time: str
    end_time: Optional[str]
    status: str  # "running", "completed", "failed"
    error: Optional[str]

    # Retry tracking
    research_attempts: int
    comparison_attempts: int
```

**Test:** Run `python -c "from src.config import config; config.validate()"` (will fail if keys not set)

---

## Phase 2: Tools & Utilities (45 min)

### 2.1 Web Search Tool (20 min)

Create `src/tools/web_search.py`:
```python
from typing import List, Dict, Any
from tavily import TavilyClient
from src.config import config
import logging

logger = logging.getLogger(__name__)

class WebSearch:
    def __init__(self):
        self.client = TavilyClient(api_key=config.TAVILY_API_KEY)

    def search(self, query: str, max_results: int = 5) -> List[Dict[str, Any]]:
        """Search web and return results"""
        try:
            logger.info(f"Web search: {query}")
            response = self.client.search(
                query=query,
                max_results=max_results,
                search_depth="advanced"
            )

            results = []
            for result in response.get("results", []):
                results.append({
                    "title": result.get("title"),
                    "url": result.get("url"),
                    "content": result.get("content"),
                    "score": result.get("score", 0.0)
                })

            logger.info(f"Found {len(results)} results")
            return results

        except Exception as e:
            logger.error(f"Search failed: {e}")
            return []

# Singleton instance
web_search = WebSearch()
```

**Test:** Create `tests/test_web_search.py` and test with a simple query

### 2.2 Chart Generator (25 min)

Create `src/tools/chart_generator.py`:
```python
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)

class ChartGenerator:
    def __init__(self, output_dir: str = "outputs"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)

    def generate_bar_chart(
        self,
        data: Dict[str, float],
        title: str,
        ylabel: str,
        filename: str
    ) -> str:
        """Generate bar chart comparing values"""
        try:
            fig, ax = plt.subplots(figsize=(10, 6))

            companies = list(data.keys())
            values = list(data.values())

            ax.bar(companies, values, color='steelblue', alpha=0.8)
            ax.set_title(title, fontsize=16, fontweight='bold')
            ax.set_ylabel(ylabel, fontsize=12)
            ax.set_xlabel('Companies', fontsize=12)
            ax.grid(axis='y', alpha=0.3)

            plt.xticks(rotation=45, ha='right')
            plt.tight_layout()

            filepath = self.output_dir / filename
            plt.savefig(filepath, dpi=300, bbox_inches='tight')
            plt.close()

            logger.info(f"Generated bar chart: {filepath}")
            return str(filepath)

        except Exception as e:
            logger.error(f"Bar chart generation failed: {e}")
            return None

    def generate_radar_chart(
        self,
        data: Dict[str, Dict[str, float]],
        title: str,
        filename: str
    ) -> str:
        """Generate radar chart comparing feature scores"""
        try:
            # Extract categories and companies
            categories = list(next(iter(data.values())).keys())
            companies = list(data.keys())

            # Number of variables
            N = len(categories)
            angles = np.linspace(0, 2 * np.pi, N, endpoint=False).tolist()
            angles += angles[:1]  # Complete the circle

            fig, ax = plt.subplots(figsize=(10, 10), subplot_kw=dict(projection='polar'))

            for company in companies:
                values = [data[company][cat] for cat in categories]
                values += values[:1]  # Complete the circle
                ax.plot(angles, values, 'o-', linewidth=2, label=company)
                ax.fill(angles, values, alpha=0.15)

            ax.set_xticks(angles[:-1])
            ax.set_xticklabels(categories)
            ax.set_ylim(0, 10)
            ax.set_title(title, fontsize=16, fontweight='bold', pad=20)
            ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1))
            ax.grid(True)

            plt.tight_layout()

            filepath = self.output_dir / filename
            plt.savefig(filepath, dpi=300, bbox_inches='tight')
            plt.close()

            logger.info(f"Generated radar chart: {filepath}")
            return str(filepath)

        except Exception as e:
            logger.error(f"Radar chart generation failed: {e}")
            return None

# Singleton instance
chart_generator = ChartGenerator()
```

**Test:** Create dummy data and generate both chart types

---

## Phase 3: Individual Agents (2 hours)

### 3.1 Research Agent (30 min)

Create `src/agents/research.py`:
```python
from typing import Dict, Any
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from src.tools.web_search import web_search
from src.config import config
import logging
import json

logger = logging.getLogger(__name__)

RESEARCH_PROMPT = """You are a competitive intelligence research agent.

Company to research: {company_name}

Your task:
1. Analyze the search results provided
2. Extract key information about products, pricing, features, target market
3. Return structured JSON

Search Results:
{search_results}

Return valid JSON in this format:
{{
  "company": "Company name",
  "website": "URL",
  "products": ["Product 1", "Product 2"],
  "pricing_tiers": [{{"name": "Tier", "price": "Price"}}],
  "target_market": "Description",
  "key_features": ["Feature 1", "Feature 2"],
  "tech_stack": ["Tech 1", "Tech 2"],
  "sources": ["URL 1", "URL 2"]
}}

Return ONLY valid JSON, no additional text."""

def research_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """Research company information"""
    company_name = state["company_name"]
    attempts = state.get("research_attempts", 0)

    logger.info(f"Research agent: {company_name} (attempt {attempts + 1})")

    try:
        # Web search
        query = f"{company_name} company products pricing features"
        search_results = web_search.search(query, max_results=5)

        if not search_results:
            raise ValueError("No search results found")

        # Format results for LLM
        formatted_results = "\n\n".join([
            f"Title: {r['title']}\nURL: {r['url']}\nContent: {r['content']}"
            for r in search_results
        ])

        # Call LLM
        llm = ChatOpenAI(model=config.LLM_MODEL, temperature=0.0)
        prompt = ChatPromptTemplate.from_template(RESEARCH_PROMPT)
        chain = prompt | llm

        response = chain.invoke({
            "company_name": company_name,
            "search_results": formatted_results
        })

        # Parse JSON
        research_data = json.loads(response.content)

        # Update state
        state["research_data"] = research_data
        state["research_attempts"] = attempts + 1

        # Add to trace
        state.setdefault("agent_trace", []).append({
            "agent": "research",
            "status": "success",
            "output_keys": list(research_data.keys())
        })

        logger.info(f"Research completed: found {len(research_data.get('products', []))} products")
        return state

    except Exception as e:
        logger.error(f"Research failed: {e}")
        state["research_attempts"] = attempts + 1
        state["error"] = str(e)
        return state
```

### 3.2 Feature Extraction Agent (20 min)

Create `src/agents/feature_extraction.py`:
```python
from typing import Dict, Any
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from src.config import config
import logging
import json

logger = logging.getLogger(__name__)

FEATURE_PROMPT = """You are a feature extraction agent.

Research data:
{research_data}

Score the company on these dimensions (0-10 scale):
1. agent_framework - Agent orchestration capabilities
2. observability - Monitoring and debugging tools
3. deployment - Infrastructure and deployment support
4. integrations - Ecosystem and integrations
5. documentation - Documentation quality

Return valid JSON:
{{
  "features": {{
    "agent_framework": {{"score": 8, "reason": "..."}},
    "observability": {{"score": 7, "reason": "..."}},
    "deployment": {{"score": 9, "reason": "..."}},
    "integrations": {{"score": 8, "reason": "..."}},
    "documentation": {{"score": 7, "reason": "..."}}
  }}
}}

Return ONLY valid JSON."""

def feature_extraction_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """Extract and score features"""
    logger.info("Feature extraction agent")

    try:
        research_data = state.get("research_data")
        if not research_data:
            raise ValueError("No research data available")

        llm = ChatOpenAI(model=config.LLM_MODEL, temperature=0.0)
        prompt = ChatPromptTemplate.from_template(FEATURE_PROMPT)
        chain = prompt | llm

        response = chain.invoke({
            "research_data": json.dumps(research_data, indent=2)
        })

        features = json.loads(response.content)

        state["features"] = features
        state.setdefault("agent_trace", []).append({
            "agent": "feature_extraction",
            "status": "success"
        })

        logger.info("Feature extraction completed")
        return state

    except Exception as e:
        logger.error(f"Feature extraction failed: {e}")
        state["error"] = str(e)
        return state
```

### 3.3 Comparison Agent (30 min)

Create `src/agents/comparison.py`:
```python
from typing import Dict, Any
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from src.tools.web_search import web_search
from src.config import config
import logging
import json

logger = logging.getLogger(__name__)

COMPARISON_PROMPT = """You are a competitive comparison agent.

Company: {company_name}
Company features: {company_features}

Competitor search results:
{competitor_info}

Tasks:
1. Identify 3-5 direct competitors
2. Score each competitor on the same feature dimensions (0-10 scale)

Return valid JSON:
{{
  "competitors": ["Competitor 1", "Competitor 2", "Competitor 3"],
  "comparison_matrix": {{
    "agent_framework": {{"{company_name}": 9, "Competitor 1": 7, ...}},
    "observability": {{...}},
    "deployment": {{...}},
    "integrations": {{...}},
    "documentation": {{...}}
  }}
}}

Return ONLY valid JSON."""

def comparison_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """Find and compare competitors"""
    company_name = state["company_name"]
    attempts = state.get("comparison_attempts", 0)

    logger.info(f"Comparison agent: {company_name} (attempt {attempts + 1})")

    try:
        features = state.get("features")
        if not features:
            raise ValueError("No features available")

        # Search for competitors
        query = f"{company_name} competitors alternatives"
        search_results = web_search.search(query, max_results=5)

        formatted_results = "\n\n".join([
            f"{r['title']}: {r['content']}"
            for r in search_results
        ])

        # Extract company scores from features
        company_scores = {
            key: val["score"]
            for key, val in features["features"].items()
        }

        llm = ChatOpenAI(model=config.LLM_MODEL, temperature=0.0)
        prompt = ChatPromptTemplate.from_template(COMPARISON_PROMPT)
        chain = prompt | llm

        response = chain.invoke({
            "company_name": company_name,
            "company_features": json.dumps(company_scores),
            "competitor_info": formatted_results
        })

        comparison = json.loads(response.content)

        state["competitors"] = comparison["competitors"]
        state["comparison_matrix"] = comparison["comparison_matrix"]
        state["comparison_attempts"] = attempts + 1

        state.setdefault("agent_trace", []).append({
            "agent": "comparison",
            "status": "success",
            "competitors_found": len(comparison["competitors"])
        })

        logger.info(f"Comparison completed: {len(comparison['competitors'])} competitors")
        return state

    except Exception as e:
        logger.error(f"Comparison failed: {e}")
        state["comparison_attempts"] = attempts + 1
        state["error"] = str(e)
        return state
```

### 3.4 Visualization Agent (30 min)

Create `src/agents/visualization.py`:
```python
from typing import Dict, Any, List
from src.tools.chart_generator import chart_generator
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

def visualization_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """Generate visualizations based on available data"""
    logger.info("Visualization agent")

    visualizations = []
    company_name = state["company_name"]

    try:
        comparison_matrix = state.get("comparison_matrix")
        research_data = state.get("research_data")

        if not comparison_matrix:
            logger.warning("No comparison data for visualization")
            state["visualizations"] = []
            return state

        # Create output directory for this company
        timestamp = state.get("start_time", "").replace(":", "-").replace(" ", "_")
        output_subdir = f"{company_name.lower().replace(' ', '_')}_{timestamp}"
        output_path = Path("outputs") / output_subdir
        output_path.mkdir(parents=True, exist_ok=True)

        # 1. Feature radar chart
        if comparison_matrix:
            radar_data = {}
            for dimension, scores in comparison_matrix.items():
                for company, score in scores.items():
                    if company not in radar_data:
                        radar_data[company] = {}
                    radar_data[company][dimension] = score

            radar_file = chart_generator.generate_radar_chart(
                data=radar_data,
                title=f"Feature Comparison: {company_name}",
                filename=f"{output_subdir}/feature_radar.png"
            )
            if radar_file:
                visualizations.append(radar_file)

        # 2. Pricing bar chart (if pricing data available)
        if research_data and research_data.get("pricing_tiers"):
            # Simple pricing comparison (would need competitor pricing in real version)
            pricing_data = {}
            for tier in research_data["pricing_tiers"]:
                tier_name = tier.get("name", "Unknown")
                price_str = tier.get("price", "0")
                # Extract numeric price (simplified)
                try:
                    price = float(''.join(filter(str.isdigit, price_str))) if price_str else 0
                    pricing_data[tier_name] = price
                except:
                    pass

            if pricing_data:
                bar_file = chart_generator.generate_bar_chart(
                    data=pricing_data,
                    title=f"Pricing Tiers: {company_name}",
                    ylabel="Price ($)",
                    filename=f"{output_subdir}/pricing_comparison.png"
                )
                if bar_file:
                    visualizations.append(bar_file)

        state["visualizations"] = visualizations
        state.setdefault("agent_trace", []).append({
            "agent": "visualization",
            "status": "success",
            "charts_generated": len(visualizations)
        })

        logger.info(f"Generated {len(visualizations)} visualizations")
        return state

    except Exception as e:
        logger.error(f"Visualization failed: {e}")
        state["visualizations"] = visualizations  # Partial success
        return state
```

### 3.5 Strategy Agent (10 min)

Create `src/agents/strategy.py`:
```python
from typing import Dict, Any
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from src.config import config
import logging
import json

logger = logging.getLogger(__name__)

STRATEGY_PROMPT = """You are a business strategy agent.

Company: {company_name}

Research data:
{research_data}

Feature scores:
{features}

Competitor comparison:
{comparison}

Generate strategic insights (200-300 words):

## Competitive Strengths
(2-3 key strengths)

## Gaps & Weaknesses
(vs competitors)

## Market Positioning
(enterprise vs indie, pricing strategy)

## Strategic Insights
(opportunities, threats, recommendations)

Write in clear, concise markdown."""

def strategy_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """Generate strategic insights"""
    logger.info("Strategy agent")

    try:
        llm = ChatOpenAI(model=config.LLM_MODEL, temperature=0.3)
        prompt = ChatPromptTemplate.from_template(STRATEGY_PROMPT)
        chain = prompt | llm

        response = chain.invoke({
            "company_name": state["company_name"],
            "research_data": json.dumps(state.get("research_data", {}), indent=2),
            "features": json.dumps(state.get("features", {}), indent=2),
            "comparison": json.dumps(state.get("comparison_matrix", {}), indent=2)
        })

        state["strategic_insights"] = response.content
        state.setdefault("agent_trace", []).append({
            "agent": "strategy",
            "status": "success"
        })

        logger.info("Strategy completed")
        return state

    except Exception as e:
        logger.error(f"Strategy failed: {e}")
        state["error"] = str(e)
        return state
```

**Test each agent:** Create simple test scripts with mock state data

---

## Phase 4: LangGraph Orchestration (1.5 hours)

### 4.1 Define Graph (45 min)

Create `src/graph.py`:
```python
from typing import Dict, Any, Literal
from langgraph.graph import StateGraph, END
from src.state import CompetitiveState
from src.agents.research import research_agent
from src.agents.feature_extraction import feature_extraction_agent
from src.agents.comparison import comparison_agent
from src.agents.visualization import visualization_agent
from src.agents.strategy import strategy_agent
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

# Conditional routing functions
def should_retry_research(state: CompetitiveState) -> Literal["extract", "research", "end"]:
    """Check if research succeeded or should retry"""
    if state.get("research_data"):
        return "extract"

    attempts = state.get("research_attempts", 0)
    if attempts < 3:
        logger.warning(f"Research attempt {attempts} failed, retrying...")
        return "research"

    logger.error("Research failed after 3 attempts")
    state["status"] = "failed"
    return "end"

def should_retry_comparison(state: CompetitiveState) -> Literal["visualize", "comparison", "strategy"]:
    """Check if comparison succeeded or should retry"""
    if state.get("comparison_matrix"):
        return "visualize" if state.get("include_visualizations") else "strategy"

    attempts = state.get("comparison_attempts", 0)
    if attempts < 2:
        logger.warning(f"Comparison attempt {attempts} failed, retrying...")
        return "comparison"

    logger.warning("Comparison failed, skipping to strategy")
    return "strategy"

def should_visualize(state: CompetitiveState) -> Literal["strategy", "visualize"]:
    """Check if we should generate visualizations"""
    if state.get("include_visualizations", True) and state.get("comparison_matrix"):
        return "visualize"
    return "strategy"

# Build the graph
def create_workflow() -> StateGraph:
    """Create the competitive intelligence workflow"""

    workflow = StateGraph(CompetitiveState)

    # Add nodes
    workflow.add_node("research", research_agent)
    workflow.add_node("extract", feature_extraction_agent)
    workflow.add_node("comparison", comparison_agent)
    workflow.add_node("visualize", visualization_agent)
    workflow.add_node("strategy", strategy_agent)

    # Set entry point
    workflow.set_entry_point("research")

    # Add edges
    workflow.add_conditional_edges(
        "research",
        should_retry_research,
        {
            "extract": "extract",
            "research": "research",
            "end": END
        }
    )

    workflow.add_edge("extract", "comparison")

    workflow.add_conditional_edges(
        "comparison",
        should_retry_comparison,
        {
            "visualize": "visualize",
            "comparison": "comparison",
            "strategy": "strategy"
        }
    )

    workflow.add_edge("visualize", "strategy")
    workflow.add_edge("strategy", END)

    return workflow

# Compile workflow
workflow = create_workflow()
app = workflow.compile()

# Main execution function
def analyze_company(company_name: str, include_visualizations: bool = True) -> Dict[str, Any]:
    """Analyze a company and generate competitive intelligence report"""

    logger.info(f"Starting analysis: {company_name}")

    initial_state: CompetitiveState = {
        "company_name": company_name,
        "include_visualizations": include_visualizations,
        "agent_trace": [],
        "total_tokens": 0,
        "total_cost": 0.0,
        "start_time": datetime.now().isoformat(),
        "status": "running",
        "research_attempts": 0,
        "comparison_attempts": 0
    }

    try:
        # Run the workflow
        final_state = app.invoke(initial_state)

        final_state["end_time"] = datetime.now().isoformat()
        final_state["status"] = "completed" if not final_state.get("error") else "failed"

        logger.info(f"Analysis completed: {company_name}")
        return final_state

    except Exception as e:
        logger.error(f"Analysis failed: {e}")
        initial_state["status"] = "failed"
        initial_state["error"] = str(e)
        initial_state["end_time"] = datetime.now().isoformat()
        return initial_state
```

### 4.2 Test Graph (45 min)

Create `tests/test_graph.py`:
```python
import pytest
from src.graph import analyze_company
import json

def test_full_workflow():
    """Test complete workflow with real company"""
    result = analyze_company("LangChain", include_visualizations=True)

    assert result["status"] in ["completed", "failed"]
    assert "agent_trace" in result
    assert len(result["agent_trace"]) > 0

    if result["status"] == "completed":
        assert result.get("research_data") is not None
        assert result.get("features") is not None
        assert result.get("strategic_insights") is not None

        print(json.dumps(result, indent=2, default=str))

if __name__ == "__main__":
    test_full_workflow()
```

Run: `python tests/test_graph.py`

---

## Phase 5: Observability & Error Handling (45 min)

### 5.1 Logging Setup (20 min)

Create `src/observability.py`:
```python
import logging
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any

class StructuredLogger:
    def __init__(self, log_dir: str = "logs"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)

        # Set up file handler
        log_file = self.log_dir / f"workflow_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"

        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )

    @staticmethod
    def log_agent_execution(
        agent_name: str,
        input_data: Dict[str, Any],
        output_data: Dict[str, Any],
        duration_ms: float,
        tokens: int = 0,
        cost: float = 0.0,
        status: str = "success"
    ):
        """Log structured agent execution data"""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "agent": agent_name,
            "duration_ms": duration_ms,
            "tokens": tokens,
            "cost_usd": cost,
            "status": status,
            "input_keys": list(input_data.keys()),
            "output_keys": list(output_data.keys())
        }

        logging.info(f"Agent execution: {json.dumps(log_entry)}")
        return log_entry

# Initialize logger
structured_logger = StructuredLogger()
```

### 5.2 Add Token/Cost Tracking (25 min)

Update each agent to track tokens and costs. Example for research agent:

```python
from langchain.callbacks import get_openai_callback

# In research_agent function, wrap LLM call:
with get_openai_callback() as cb:
    response = chain.invoke({...})

    # Update state with costs
    state["total_tokens"] = state.get("total_tokens", 0) + cb.total_tokens
    state["total_cost"] = state.get("total_cost", 0.0) + cb.total_cost

    # Add to trace
    state.setdefault("agent_trace", []).append({
        "agent": "research",
        "status": "success",
        "tokens": cb.total_tokens,
        "cost": cb.total_cost,
        "duration_ms": duration  # Add timing
    })
```

---

## Phase 6: FastAPI + Demo (1 hour)

### 6.1 FastAPI Implementation (40 min)

Create `src/api.py`:
```python
from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Optional, Dict, Any
import uuid
from pathlib import Path
from src.graph import analyze_company
from src.config import config
import json
import logging

logger = logging.getLogger(__name__)

app = FastAPI(title="Competitive Intelligence Analyzer API")

# In-memory task storage (use Redis/DB in production)
tasks: Dict[str, Dict[str, Any]] = {}

class AnalysisRequest(BaseModel):
    company_name: str
    include_visualizations: bool = True

class AnalysisResponse(BaseModel):
    task_id: str
    status: str

@app.post("/analyze", response_model=AnalysisResponse)
async def analyze(request: AnalysisRequest, background_tasks: BackgroundTasks):
    """Start company analysis"""
    task_id = str(uuid.uuid4())

    tasks[task_id] = {
        "status": "pending",
        "company_name": request.company_name
    }

    # Run analysis in background
    background_tasks.add_task(run_analysis, task_id, request.company_name, request.include_visualizations)

    return AnalysisResponse(task_id=task_id, status="pending")

def run_analysis(task_id: str, company_name: str, include_viz: bool):
    """Background task to run analysis"""
    try:
        tasks[task_id]["status"] = "running"
        result = analyze_company(company_name, include_viz)
        tasks[task_id].update(result)
    except Exception as e:
        logger.error(f"Analysis failed: {e}")
        tasks[task_id]["status"] = "failed"
        tasks[task_id]["error"] = str(e)

@app.get("/status/{task_id}")
async def get_status(task_id: str):
    """Get analysis status"""
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail="Task not found")

    return {
        "task_id": task_id,
        "status": tasks[task_id].get("status"),
        "company_name": tasks[task_id].get("company_name")
    }

@app.get("/result/{task_id}")
async def get_result(task_id: str):
    """Get full analysis result"""
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail="Task not found")

    task = tasks[task_id]

    if task["status"] != "completed":
        raise HTTPException(
            status_code=400,
            detail=f"Analysis not completed. Status: {task['status']}"
        )

    return task

@app.get("/visualizations/{task_id}/{filename}")
async def get_visualization(task_id: str, filename: str):
    """Download visualization"""
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail="Task not found")

    task = tasks[task_id]
    visualizations = task.get("visualizations", [])

    # Find matching file
    for viz_path in visualizations:
        if filename in viz_path:
            from fastapi.responses import FileResponse
            return FileResponse(viz_path)

    raise HTTPException(status_code=404, detail="Visualization not found")

@app.get("/health")
async def health():
    """Health check"""
    return {"status": "healthy", "version": "1.0.0"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
```

### 6.2 CLI Demo (20 min)

Create `examples/demo.py`:
```python
#!/usr/bin/env python3
"""Simple CLI demo for competitive intelligence analyzer"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.graph import analyze_company
import json
from datetime import datetime

def main():
    print("=== Competitive Intelligence Analyzer ===\n")

    company_name = input("Enter company name to analyze: ").strip()

    if not company_name:
        print("Error: Company name required")
        return

    print(f"\nAnalyzing {company_name}...")
    print("This may take 30-60 seconds...\n")

    result = analyze_company(company_name, include_visualizations=True)

    # Print summary
    print("\n" + "="*50)
    print(f"Analysis Status: {result['status']}")
    print(f"Total Cost: ${result.get('total_cost', 0):.4f}")
    print(f"Total Tokens: {result.get('total_tokens', 0)}")
    print("="*50 + "\n")

    # Print agent trace
    print("Agent Execution Trace:")
    for trace in result.get("agent_trace", []):
        print(f"  - {trace['agent']}: {trace['status']}")

    print("\n")

    # Print strategic insights
    if result.get("strategic_insights"):
        print("Strategic Insights:")
        print("-" * 50)
        print(result["strategic_insights"])
        print("-" * 50 + "\n")

    # Print visualizations
    if result.get("visualizations"):
        print("Generated Visualizations:")
        for viz in result["visualizations"]:
            print(f"  - {viz}")
        print()

    # Save full result
    output_file = f"analysis_{company_name.lower().replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(output_file, 'w') as f:
        json.dump(result, f, indent=2, default=str)

    print(f"Full results saved to: {output_file}")

if __name__ == "__main__":
    main()
```

Make executable: `chmod +x examples/demo.py`

---

## Phase 7: Polish & Documentation (1 hour)

### 7.1 Generate Example Analyses (30 min)

Run analyses for portfolio:
```bash
python examples/demo.py
# Enter: LangChain
# Wait for completion
# Repeat for: Pinecone, OpenAI
```

Copy best outputs to `examples/` directory

### 7.2 Docker (15 min)

Create `Dockerfile`:
```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "src.api:app", "--host", "0.0.0.0", "--port", "8000"]
```

Create `.dockerignore`:
```
__pycache__
*.pyc
.env
outputs/
logs/
.git/
```

Test: `docker build -t competitive-intelligence .`

### 7.3 README (15 min)

Create comprehensive README.md with:
- Hero image/screenshot
- Quick start
- Architecture diagram
- Example outputs
- API documentation
- Design decisions

---

## Validation Checklist

Before pushing to GitHub:

- [ ] All 5 agents work independently
- [ ] LangGraph workflow executes end-to-end
- [ ] At least 2 visualizations generate successfully
- [ ] FastAPI endpoints respond correctly
- [ ] CLI demo works
- [ ] Docker image builds
- [ ] README is complete with screenshots
- [ ] At least 2-3 example analyses saved
- [ ] Error handling tested (invalid company, API failures)
- [ ] Logs are structured and readable

---

## Next Steps After Completion

1. **Push to GitHub** with clear commit messages
2. **Add to portfolio** with link and screenshots
3. **LinkedIn post** showcasing the project
4. **Prepare demo** for interviews (5-min walkthrough)
5. **Document learnings** for future reference

---

## Troubleshooting

**"No module named langgraph"**
- Run: `pip install langgraph`

**"Tavily API key missing"**
- Get key from https://tavily.com/ (free tier)
- Add to `.env`

**Charts not generating**
- Check matplotlib installation
- Verify output directory exists and is writable

**LangGraph errors**
- Check state schema matches between nodes
- Verify all conditional edges return valid node names
- Add logging to see state transitions

**High API costs**
- Use GPT-4o-mini instead of GPT-4
- Reduce max_tokens in config
- Add caching for repeated queries

---

## Estimated Phase Times

- Phase 1: 1 hour (setup)
- Phase 2: 45 min (tools)
- Phase 3: 2 hours (agents)
- Phase 4: 1.5 hours (LangGraph)
- Phase 5: 45 min (observability)
- Phase 6: 1 hour (API)
- Phase 7: 1 hour (polish)

**Total: ~8 hours** (buffer included)

With focus and testing as you go, can complete in 4-6 hours.
