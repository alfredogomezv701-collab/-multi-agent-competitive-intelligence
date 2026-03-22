# Competitive Intelligence API Documentation

RESTful API for running competitive intelligence analyses using multi-agent orchestration.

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

Returns API status and version.

**Response:**
```json
{
  "service": "Competitive Intelligence API",
  "status": "healthy",
  "version": "1.0.0"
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

**Response:**
```json
{
  "company_name": "LangChain",
  "status": "pending",
  "started_at": "2026-03-22T12:00:00"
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

- **Background Tasks:** Analyses run in background threads to avoid blocking API
- **In-Memory Cache:** Results stored in memory (use Redis/database for production)
- **File Storage:** Reports and visualizations saved to `outputs/` directory
- **Cost Tracking:** Full token and cost tracking per analysis (~$0.0012 per company)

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
