# Competitive Intelligence API Documentation

RESTful API for running competitive intelligence analyses using multi-agent orchestration.

## Enterprise Features

✅ **Thread-Safe Cache** - Concurrent request handling with locking
✅ **LRU Eviction** - Automatic cache management (max 100 entries)
✅ **TTL Expiry** - 24-hour cache lifetime with auto-cleanup
✅ **Request Deduplication** - Returns cached results for recent analyses (saves LLM costs)
✅ **CORS Support** - Pre-configured for frontend integration
✅ **Path Traversal Protection** - Whitelisted file access for security

## Quick Start

```bash
# Start the API server
uvicorn api.main:app --reload

# Server runs at http://localhost:8000
# API docs available at http://localhost:8000/docs
```

## Endpoints

### Health Check

```http
GET /
```

Returns API status, version, and cache metrics.

**Response:**
```json
{
  "service": "Competitive Intelligence API",
  "status": "healthy",
  "version": "1.0.0",
  "cache_size": 5,
  "cache_max_size": 100,
  "cache_ttl_hours": 24.0
}
```

---

### Start Analysis

```http
POST /analyze
Content-Type: application/json

{
  "company_name": "LangChain",
  "include_visualizations": true
}
```

Starts a background analysis job. Analysis takes 20-60 seconds.

**Request Deduplication:** If a completed analysis exists and is less than 24 hours old, the API returns the cached result immediately instead of running a new analysis. This saves LLM API costs.

**Response (new analysis):**
```json
{
  "company_name": "LangChain",
  "status": "pending",
  "started_at": "2026-03-22T12:00:00",
  "cached": false
}
```

**Response (cached result):**
```json
{
  "company_name": "LangChain",
  "status": "completed",
  "started_at": "2026-03-22T11:00:00",
  "completed_at": "2026-03-22T11:00:30",
  "report_path": "outputs/langchain_20260322_110000/report.md",
  "total_cost": 0.0012,
  "total_tokens": 5234,
  "cached": true
}
```

---

### Check Status

```http
GET /status/{company_name}
```

Returns current analysis status.

**Response:**
```json
{
  "company_name": "LangChain",
  "status": "completed",
  "started_at": "2026-03-22T12:00:00",
  "completed_at": "2026-03-22T12:00:30",
  "report_path": "outputs/langchain_20260322_120000/report.md",
  "total_cost": 0.0012,
  "total_tokens": 5234
}
```

**Status values:**
- `pending` - Queued, not started
- `running` - Analysis in progress
- `completed` - Analysis finished successfully
- `failed` - Analysis encountered an error

---

### Get Results

```http
GET /result/{company_name}
```

Returns complete analysis results (only available when status = completed).

**Response:**
```json
{
  "company_name": "LangChain",
  "status": "completed",
  "research_data": {...},
  "features": {...},
  "competitors": ["Haystack", "LlamaIndex"],
  "comparison_matrix": {...},
  "strategic_insights": "## Competitive Strengths...",
  "visualizations": ["feature_radar.png", "overall_scores.png"],
  "total_tokens": 5234,
  "total_cost": 0.0012,
  "agent_trace": [...]
}
```

---

### Download Report

```http
GET /report/{company_name}
```

Downloads the markdown report file.

**Response:** Markdown file download

---

### Download Visualization

```http
GET /visualization/{company_name}/{filename}
```

Downloads a specific visualization chart.

**Parameters:**
- `filename` - One of: `feature_radar.png`, `overall_scores.png`, `pricing_tiers.png`

**Response:** PNG image file

---

### List All Analyses

```http
GET /analyses
```

Returns a list of all analyses (completed and in-progress).

**Response:**
```json
{
  "analyses": [
    {
      "company_name": "LangChain",
      "status": "completed",
      "started_at": "2026-03-22T12:00:00",
      "completed_at": "2026-03-22T12:00:30",
      "total_cost": 0.0012
    }
  ],
  "count": 1
}
```

---

### Delete Analysis

```http
DELETE /analysis/{company_name}
```

Removes an analysis from the cache (does not delete files from disk).

**Response:**
```json
{
  "message": "Analysis for LangChain deleted from cache"
}
```

## Usage Examples

### Python

```python
import requests
import time

# Start analysis
response = requests.post("http://localhost:8000/analyze", json={
    "company_name": "Stripe",
    "include_visualizations": True
})
print(response.json())

# Poll until complete
while True:
    status = requests.get("http://localhost:8000/status/Stripe").json()
    if status["status"] == "completed":
        break
    time.sleep(5)

# Get results
result = requests.get("http://localhost:8000/result/Stripe").json()
print(f"Competitors: {result['competitors']}")

# Download report
report = requests.get("http://localhost:8000/report/Stripe")
with open("stripe_report.md", "wb") as f:
    f.write(report.content)
```

### cURL

```bash
# Start analysis
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{"company_name": "Vercel", "include_visualizations": true}'

# Check status
curl http://localhost:8000/status/Vercel

# Download report
curl http://localhost:8000/report/Vercel -o vercel_report.md
```

## Interactive Documentation

FastAPI provides automatic interactive API documentation:

- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

## Architecture

### Core Components

- **Background Tasks:** Analyses run in background threads to avoid blocking API
- **Thread-Safe Cache:** Custom `AnalysisCache` class with `threading.Lock` for concurrent access
- **LRU Eviction:** OrderedDict-based LRU with configurable max size (default: 100 entries)
- **TTL Management:** Automatic expiry of entries older than 24 hours
- **File Storage:** Reports and visualizations saved to `outputs/` directory
- **Cost Tracking:** Full token and cost tracking per analysis (~$0.0012 per company)

### Enterprise Features

**1. Thread Safety**
- All cache operations protected with locks
- Safe for concurrent requests from multiple clients
- No race conditions or data corruption

**2. Cache Management**
- **TTL:** Entries expire after 24 hours
- **LRU:** Least recently used entries evicted when cache reaches max size
- **Auto-cleanup:** Expired entries removed on every cache access

**3. Request Deduplication**
- Completed analyses cached for 24 hours
- Subsequent requests return cached results instantly
- Saves ~$0.0012 per duplicate request (LLM API costs)

**4. Security**
- **CORS:** Pre-configured allowed origins for frontend integration
- **Path Traversal Protection:** Whitelist validation for file downloads
- **Path Resolution Check:** Ensures served files are within expected directories

**5. Observability**
- Health endpoint reports cache metrics
- Structured logging with request details
- Full analysis trace with per-agent costs

## Scoring Methodology

All companies are evaluated on **5 standardized dimensions** using a consistent **0-10 scoring rubric**:

1. **Agent Framework** - Agent orchestration and workflow capabilities
2. **Observability** - Monitoring, debugging, and tracing tools
3. **Deployment** - Infrastructure and deployment support
4. **Integrations** - Ecosystem breadth and integration options
5. **Documentation** - Documentation quality and completeness

Each score is evidence-based and includes reasoning. Scores are reproducible and auditable.

**For detailed rubric criteria and scoring examples, see:**
📄 [SCORING_METHODOLOGY.md](SCORING_METHODOLOGY.md)

**Quick Reference:**
- **9-10:** Industry leading, best-in-class
- **7-8:** Strong capability, competitive
- **5-6:** Adequate/basic, room for improvement
- **3-4:** Limited capability, gaps
- **0-2:** Minimal or no capability

## Error Handling

All endpoints return appropriate HTTP status codes:

- `200` - Success
- `400` - Bad request (e.g., analysis not completed)
- `404` - Resource not found
- `409` - Conflict (e.g., analysis already running)
- `500` - Internal server error

Error responses include detail messages:
```json
{
  "detail": "Analysis not completed. Current status: running"
}
```
