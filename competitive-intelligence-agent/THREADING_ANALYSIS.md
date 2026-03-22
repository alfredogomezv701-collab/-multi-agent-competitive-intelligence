# Threading & Performance Analysis

## Current Issue: Slow Server Response

The server is experiencing slowness due to **synchronous blocking operations** in a single-threaded FastAPI worker.

## Root Cause

### 1. **FastAPI Background Tasks (Current Implementation)**
```python
background_tasks.add_task(run_analysis_task, company_name, include_visualizations)
```

**Problem:**
- BackgroundTasks runs in the **same worker thread** as the HTTP requests
- Each analysis takes ~25-30 seconds and **blocks that worker**
- With default uvicorn settings (1 worker), this means:
  - While analysis runs, **no other HTTP requests can be handled**
  - Homepage loads will timeout
  - API calls will queue up

### 2. **Synchronous LLM/API Calls**
All OpenAI and Tavily API calls are synchronous:
```python
# In research_agent():
response = chain.invoke({...})  # Blocks for ~5-10 seconds

# In web_search.py:
response = self.client.search(...)  # Blocks for ~1-2 seconds
```

**Impact:**
- Research agent: ~7s blocked
- Feature extraction: ~3s blocked
- Comparison: ~7s blocked
- Visualization: ~2s blocked (computational)
- Strategy: ~9s blocked

**Total per analysis: ~28 seconds of blocking**

## Solutions (Priority Order)

### **Option 1: True Background Processing (Recommended)**

Use a proper task queue instead of FastAPI BackgroundTasks:

**A. Celery + Redis** (Production-grade)
```python
# Install:
# pip install celery redis

# celery_app.py
from celery import Celery

app = Celery('competitive_intelligence', broker='redis://localhost:6379/0')

@app.task
def run_analysis_celery(company_name: str, include_visualizations: bool):
    return analyze_company(company_name, include_visualizations)

# api/main.py
@app.post("/analyze")
async def start_analysis(request: AnalysisRequest):
    task = run_analysis_celery.delay(request.company_name, request.include_visualizations)
    return {"task_id": task.id, "status": "queued"}
```

**Benefits:**
- Dedicated worker processes
- Retries and failure handling
- Scalable (can add more workers)
- HTTP server stays responsive

**B. Python multiprocessing** (Simpler)
```python
from multiprocessing import Process

def run_analysis_process(company_name: str, include_visualizations: bool):
    result = analyze_company(company_name, include_visualizations)
    analysis_cache.set(company_name, result)

@app.post("/analyze")
async def start_analysis(request: AnalysisRequest):
    process = Process(target=run_analysis_process, args=(request.company_name, request.include_visualizations))
    process.start()
    return {"status": "pending"}
```

**Benefits:**
- No external dependencies
- Simpler than Celery
- HTTP server stays responsive

**Drawback:**
- Process management is manual
- No built-in retry/monitoring

### **Option 2: Increase Uvicorn Workers**

Run with multiple workers:
```bash
uvicorn api.main:app --workers 4 --port 8001
```

**Benefits:**
- Quick fix, no code changes
- 4 workers = can handle 4 concurrent analyses

**Drawbacks:**
- Each worker has its own memory (cache not shared)
- Still blocks workers during analysis
- Limited scalability

### **Option 3: Make API Calls Async**

Convert all blocking operations to async:
```python
# Install async versions:
# pip install httpx aiohttp

# web_search.py
class WebSearch:
    async def search(self, query: str):
        async with httpx.AsyncClient() as client:
            response = await client.post(tavily_url, ...)
        return results

# research.py
async def research_agent(state):
    search_results = await web_search.search_company(company_name)

    # Use async OpenAI client
    async with ChatOpenAI(...) as llm:
        response = await llm.ainvoke(...)
```

**Benefits:**
- Single worker can handle multiple concurrent operations
- Best performance per worker
- Modern Python best practice

**Drawbacks:**
- Requires rewriting all agent code
- LangGraph needs async support
- More complex debugging

## Recommended Quick Fix (For Now)

**Run with 4 workers:**
```bash
pkill -f "uvicorn api.main:app"
cd competitive-intelligence-agent
source activate jobscout
unset SSL_CERT_FILE
uvicorn api.main:app --workers 4 --port 8001
```

**Note:** Cache will not be shared between workers. Need to use Redis or similar for shared cache.

## Current Performance Metrics

**Single Analysis:**
- Time: ~25-30 seconds
- Tokens: ~5000-6000
- Cost: ~$0.0012
- Agents: 5 (all execute successfully ✅)

**Bottlenecks:**
1. Strategy agent: 9s (longest)
2. Comparison agent: 7s
3. Research agent: 7s

## Long-term Recommendation

**For production:**
1. ✅ Switch to Celery + Redis for background tasks
2. ✅ Convert to async/await for all API calls
3. ✅ Use Redis for shared cache across workers
4. ✅ Add rate limiting per user
5. ✅ Add analysis queue management (max concurrent)
6. ✅ Add progress websockets for real-time updates

**Estimated effort:** 4-6 hours

## Current Status

✅ **Fixed:** SSL certificate issue
✅ **Working:** All 5 agents executing successfully
⚠️ **Issue:** Single worker blocking on background tasks
📝 **Solution:** Multi-worker setup or Celery integration
