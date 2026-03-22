# Competitive Intelligence Scoring Methodology

This document describes the scoring rubric used by the Feature Extraction Agent to ensure consistent, reproducible company evaluations.

## Overview

All companies are evaluated across **5 standardized dimensions** using a **0-10 scale**. Each score is accompanied by evidence-based reasoning from the research data.

## Design Rationale

**Why these 5 dimensions?**
- Covers key areas for evaluating AI/LLM companies
- Measurable with publicly available information
- Relevant for competitive comparison
- Balances technical (agent framework, deployment) and product (documentation, integrations) aspects

**Why 0-10 scale?**
- Granular enough to show meaningful differences
- Familiar format (like NPS, product ratings)
- Allows for statistical aggregation
- Clear visualization in radar charts

## Scoring Rubric

### General Guidelines

| Score Range | Description |
|-------------|-------------|
| **9-10** | Industry leading, best-in-class, sets the standard |
| **7-8** | Strong capability, competitive, good implementation |
| **5-6** | Adequate/basic capability, room for improvement |
| **3-4** | Limited capability, significant gaps |
| **1-2** | Minimal capability, early stage |
| **0** | No capability or no evidence found |

---

### Dimension 1: Agent Framework

**Identifier:** `agent_framework`

**What it measures:** Agent orchestration and workflow capabilities

**Scoring Criteria:**

| Score | Criteria | Key Indicators |
|-------|----------|----------------|
| **9-10** | Advanced multi-agent orchestration, state management, complex workflows | - Native multi-agent support<br>- State machine / workflow engine<br>- Conditional routing<br>- Built-in retry/error handling<br>- Human-in-the-loop features |
| **7-8** | Good agent support, basic orchestration | - Agent framework capabilities<br>- Basic workflow support<br>- Some orchestration features<br>- Actively maintained |
| **5-6** | Simple agent capabilities, limited orchestration | - Can build agents but limited support<br>- Requires custom orchestration code<br>- Basic chaining only |
| **3-4** | Basic scripting only, no real agent framework | - Single-agent focused<br>- No workflow primitives<br>- Manual coordination required |
| **0-2** | No agent capabilities | - Infrastructure/database only<br>- Not designed for agents |

**Example Scores:**
- **LangChain: 8/10** - "Strong multi-agent orchestration capabilities with LangGraph"
- **Pinecone: 5/10** - "No specific information on agent orchestration capabilities"

---

### Dimension 2: Observability

**Identifier:** `observability`

**What it measures:** Monitoring, debugging, and tracing tools

**Scoring Criteria:**

| Score | Criteria | Key Indicators |
|-------|----------|----------------|
| **9-10** | Comprehensive tracing, debugging UI, performance analytics, production monitoring | - Dedicated observability platform<br>- Trace visualization<br>- Token/cost tracking<br>- Performance dashboards<br>- Integration with monitoring tools |
| **7-8** | Good logging and basic debugging tools | - Built-in logging<br>- Basic metrics<br>- Debugging support<br>- Cost visibility |
| **5-6** | Basic logging, limited visibility | - Standard logging only<br>- Manual cost tracking needed<br>- Limited introspection |
| **3-4** | Minimal logging, no debugging tools | - Sparse logging<br>- No structured observability<br>- DIY monitoring required |
| **0-2** | No observability features | - Not designed for monitoring<br>- Would need external tools |

**Example Scores:**
- **LangChain: 9/10** - "LangSmith provides comprehensive tracing and debugging"
- **Vercel: 7/10** - "Good observability with monitoring and analytics dashboards"
- **Pinecone: 4/10** - "Limited details on monitoring and debugging tools"

---

### Dimension 3: Deployment

**Identifier:** `deployment`

**What it measures:** Infrastructure and deployment support

**Scoring Criteria:**

| Score | Criteria | Key Indicators |
|-------|----------|----------------|
| **9-10** | Fully managed, auto-scaling, multi-cloud, enterprise-ready | - Managed service<br>- Auto-scaling<br>- Multiple regions<br>- CDN / edge deployment<br>- Zero-config production |
| **7-8** | Good deployment options, some managed features | - Cloud-friendly<br>- Containerization support<br>- Scaling documentation<br>- Some infrastructure automation |
| **5-6** | Self-hosted required, basic deployment support | - Manual deployment<br>- Basic container support<br>- Limited scaling guidance<br>- Works but requires setup |
| **3-4** | Manual deployment, limited infrastructure | - Local development focus<br>- Unclear production path<br>- Limited docs on deployment |
| **0-2** | Not designed for deployment | - Research/prototype only<br>- No production considerations |

**Example Scores:**
- **Vercel: 9/10** - "Fully managed platform with auto-scaling and edge deployment"
- **Pinecone: 8/10** - "Fully managed service with scalable infrastructure"
- **LangChain: 7/10** - "Good cloud deployment support but requires setup"

---

### Dimension 4: Integrations

**Identifier:** `integrations`

**What it measures:** Ecosystem breadth and integration options

**Scoring Criteria:**

| Score | Criteria | Key Indicators |
|-------|----------|----------------|
| **9-10** | 50+ integrations, major platforms, extensive ecosystem | - Extensive integration marketplace<br>- All major LLM providers<br>- Popular data sources<br>- Vector databases<br>- Developer tools |
| **7-8** | 20-50 integrations, good coverage | - Multiple cloud providers<br>- Several LLM integrations<br>- Common data sources<br>- Active ecosystem growth |
| **5-6** | 10-20 integrations, basic coverage | - Basic third-party support<br>- Limited but functional<br>- Core integrations present |
| **3-4** | <10 integrations, limited ecosystem | - Few official integrations<br>- Mostly community-built<br>- Limited provider support |
| **0-2** | No integration ecosystem | - Standalone tool<br>- Manual integration required |

**Example Scores:**
- **LangChain: 9/10** - "Extensive integrations with external data sources and LLM providers"
- **Vercel: 8/10** - "Good integration ecosystem with major platforms"
- **Pinecone: 7/10** - "Supports multiple cloud providers"

---

### Dimension 5: Documentation

**Identifier:** `documentation`

**What it measures:** Documentation quality and completeness

**Scoring Criteria:**

| Score | Criteria | Key Indicators |
|-------|----------|----------------|
| **9-10** | Comprehensive docs, tutorials, examples, API reference, community guides | - Complete API documentation<br>- Step-by-step tutorials<br>- Code examples for common tasks<br>- Architecture guides<br>- Active community resources |
| **7-8** | Good docs, some examples, clear getting started | - Clear getting started guide<br>- API reference present<br>- Some example code<br>- Reasonably complete |
| **5-6** | Basic docs, minimal examples | - Basic documentation exists<br>- Limited examples<br>- May require experimentation<br>- Some gaps |
| **3-4** | Sparse docs, unclear guidance | - Incomplete documentation<br>- Few or no examples<br>- Hard to get started<br>- Outdated content |
| **0-2** | No meaningful documentation | - README only<br>- Community forums as docs<br>- Trial and error required |

**Example Scores:**
- **LangChain: 8/10** - "Comprehensive documentation with modular components and tutorials"
- **Vercel: 8/10** - "Good documentation with clear guides and examples"
- **Pinecone: 6/10** - "Basic documentation, quality not explicitly mentioned"

---

## Scoring Process

### 1. Research Phase
The Research Agent gathers public information about the company:
- Official website, product pages, documentation
- Pricing information
- Recent news and announcements
- Technical blog posts
- GitHub repositories (if applicable)

### 2. Feature Extraction
The Feature Extraction Agent analyzes the research data and:
1. Evaluates evidence for each of the 5 dimensions
2. Assigns scores based on the rubric above
3. Provides specific reasoning citing evidence
4. Notes uncertainty when information is insufficient

### 3. Conservative Estimation
When information is missing or unclear:
- Score conservatively (lower end of range)
- Explicitly mention "limited information" in reasoning
- Prefer "no evidence" over speculation

### 4. Output Format
```json
{
  "features": {
    "agent_framework": {
      "score": 8,
      "reason": "Strong multi-agent orchestration with LangGraph"
    },
    "observability": {
      "score": 9,
      "reason": "LangSmith provides comprehensive tracing and debugging"
    },
    "deployment": {
      "score": 7,
      "reason": "Good cloud deployment support but requires setup"
    },
    "integrations": {
      "score": 9,
      "reason": "Extensive integrations with LLM providers and tools"
    },
    "documentation": {
      "score": 8,
      "reason": "Comprehensive docs with tutorials and examples"
    }
  }
}
```

---

## Consistency & Reproducibility

### Version Control
**Current Version:** 1.0 (March 2026)

Any changes to the scoring rubric should be:
1. Documented as a new version
2. Applied consistently to all future analyses
3. Historical analyses marked with rubric version used

### Quality Assurance
To ensure consistent scoring:
- Same rubric prompt used for all companies
- LLM temperature set to 0.0 (deterministic)
- Reasoning must cite specific evidence
- Spot-check scores for obvious inconsistencies

### Comparison Validity
Scores are only comparable when:
- Using the same rubric version
- Same LLM model and temperature
- Similar quality of research data

---

## Portfolio Analysis Results

### Summary Statistics (3 Companies Analyzed)

| Dimension | Min | Max | Avg | Median |
|-----------|-----|-----|-----|--------|
| Agent Framework | 5 | 8 | 7.0 | 7 |
| Observability | 4 | 9 | 6.7 | 7 |
| Deployment | 7 | 9 | 8.0 | 8 |
| Integrations | 7 | 9 | 8.3 | 9 |
| Documentation | 6 | 8 | 7.3 | 8 |

### Company Scores

**LangChain** (AI Framework)
- Agent Framework: 8/10
- Observability: 9/10 ⭐
- Deployment: 7/10
- Integrations: 9/10 ⭐
- Documentation: 8/10
- **Average: 8.2/10**

**Pinecone** (Vector Database)
- Agent Framework: 5/10
- Observability: 4/10 ⚠️
- Deployment: 8/10 ⭐
- Integrations: 7/10
- Documentation: 6/10
- **Average: 6.0/10**

**Vercel** (Platform/Deployment)
- Agent Framework: 7/10
- Observability: 7/10
- Deployment: 9/10 ⭐
- Integrations: 8/10
- Documentation: 8/10
- **Average: 7.8/10**

---

## Interpreting Scores

### Individual Dimensions
- **8-10:** Competitive strength, potential differentiator
- **6-7:** Meets expectations, parity with market
- **4-5:** Weak area, potential concern for buyers
- **0-3:** Significant gap, likely dealbreaker for some users

### Overall Average
- **8.0+:** Leader in category, strong across multiple dimensions
- **6.5-7.9:** Solid player, competitive in most areas
- **5.0-6.4:** Niche player or early stage, specific use cases
- **<5.0:** Very early or limited scope product

### Radar Chart Interpretation
The visualization shows at a glance:
- **Large area:** Well-rounded product
- **Spikey shape:** Specialized strengths
- **Small area:** Needs development across dimensions
- **Gaps vs competitors:** Where to focus improvement efforts

---

## Design Decisions

### Why These Specific Dimensions?

**Agent Framework** - Core capability for LLM application platforms. Differentiates frameworks from infrastructure.

**Observability** - Critical for production deployments. Shows maturity beyond "it works on my laptop."

**Deployment** - Real-world usability factor. Great tech that's hard to deploy has limited adoption.

**Integrations** - Ecosystem lock-in and developer productivity. More integrations = faster development.

**Documentation** - Developer experience. Poor docs increase time-to-value and support burden.

### What We Explicitly Don't Score

**Performance/Speed** - Too variable based on use case, hardware, configuration. Would need benchmarks per company.

**Pricing** - Documented separately. Hard to score objectively (what's expensive for startups may be cheap for enterprises).

**Community Size** - Correlates with age more than quality. New but excellent products would score unfairly low.

**Company Funding/Valuation** - Not relevant to product capabilities.

### Future Rubric Improvements

Potential additions for v2.0:
- **Security/Compliance** dimension (SOC2, GDPR, etc.)
- **Customization/Extensibility** dimension
- **Performance** (if standardized benchmark suite created)
- Industry-specific dimensions (e.g., "RAG capabilities" for frameworks)

---

## Using This Rubric

### For Developers
Reference this when interpreting analysis results. Understand what each score means and its limitations.

### For Extending the System
If modifying the Feature Extraction Agent:
1. Update the prompt in `src/agents/feature_extraction.py`
2. Increment version number in this document
3. Document changes in a changelog
4. Consider re-scoring existing companies for consistency

### For Comparison
Only compare scores from the same rubric version. Cross-version comparisons may not be valid.

---

## Limitations & Caveats

**Information Quality**
- Scores depend on publicly available information
- Companies with better marketing may score higher
- Recent changes may not be reflected
- Some capabilities hard to verify without hands-on testing

**Scoring Consistency**
- LLM-based scoring has some variance (mitigated by low temperature)
- Interpretation of evidence can vary
- Conservative estimates may underscore some companies

**Scope Limitations**
- Focuses on AI/LLM tooling companies
- Rubric may not apply well to other industries
- Dimensions chosen for this specific market

**Temporal Validity**
- Scores represent point-in-time evaluation
- Products change rapidly
- Recommend re-analysis every 3-6 months for active monitoring

---

## Changelog

### Version 1.0 (March 2026)
- Initial rubric design
- 5 dimensions established
- 0-10 scale with detailed criteria per dimension
- Conservative estimation for missing data
- Analyzed: LangChain, Pinecone, Vercel
