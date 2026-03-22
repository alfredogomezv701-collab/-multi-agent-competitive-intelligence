# Engineering Improvements & Technical Roadmap

This document tracks planned improvements to increase reliability, observability, and operational maturity.

## Priority 1: Observability Enhancements

### 1.1 Structured Logging with Request Correlation

**Problem:** When multiple analyses run concurrently, logs from different requests get interleaved, making debugging difficult.

**Solution:** Add request correlation IDs and structured JSON logging.

**Implementation:**
```python
# src/observability.py
import logging
import uuid
from contextvars import ContextVar

# Thread-safe request tracking
request_id_var: ContextVar[str] = ContextVar('request_id', default='none')

class CorrelationFilter(logging.Filter):
    def filter(self, record):
        record.request_id = request_id_var.get()
        return True

class StructuredFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps({
            "timestamp": self.formatTime(record),
            "level": record.levelname,
            "request_id": getattr(record, 'request_id', 'N/A'),
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName
        })

# api/main.py middleware
@app.middleware("http")
async def add_request_id(request: Request, call_next):
    request_id = request.headers.get('X-Request-ID', str(uuid.uuid4()))
    request_id_var.set(request_id)

    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response
```

**Benefits:**
- Trace entire request lifecycle across all agents
- Easier debugging of production issues
- Integration-ready for log aggregation tools (ELK, Datadog)

**Effort:** ~30 minutes

---

### 1.2 Enhanced Health Check Endpoint

**Problem:** Current health check only returns "healthy" status. No visibility into actual system performance.

**Solution:** Add operational metrics to health endpoint.

**Implementation:**
```python
class MetricsCollector:
    def __init__(self):
        self.request_history = []  # Last 100 requests
        self.cache_hits = 0
        self.cache_misses = 0

    def record_request(self, duration_ms: float, success: bool, cached: bool):
        self.request_history.append({
            'timestamp': datetime.now(),
            'duration_ms': duration_ms,
            'success': success
        })
        if len(self.request_history) > 100:
            self.request_history.pop(0)

        if cached:
            self.cache_hits += 1
        else:
            self.cache_misses += 1

    def get_stats(self) -> Dict[str, Any]:
        recent = [r for r in self.request_history
                  if r['timestamp'] > datetime.now() - timedelta(hours=1)]

        if not recent:
            return {}

        durations = [r['duration_ms'] for r in recent]
        success_count = sum(1 for r in recent if r['success'])

        total_requests = self.cache_hits + self.cache_misses
        hit_rate = (self.cache_hits / total_requests * 100) if total_requests > 0 else 0

        return {
            'requests_last_hour': len(recent),
            'success_rate_pct': round((success_count / len(recent) * 100), 1),
            'avg_duration_ms': round(sum(durations) / len(durations), 0),
            'p95_duration_ms': round(sorted(durations)[int(len(durations) * 0.95)], 0),
            'cache_hit_rate_pct': round(hit_rate, 1),
            'cost_saved_usd': round(self.cache_hits * 0.0012, 4)
        }

@app.get("/health")
async def health_check():
    stats = metrics.get_stats()

    return {
        "status": "healthy",
        "version": "1.0.0",
        "uptime_seconds": (datetime.now() - app.state.start_time).total_seconds(),
        "cache": {
            "size": analysis_cache.size(),
            "max_size": analysis_cache.max_size,
            "hit_rate_pct": stats.get('cache_hit_rate_pct', 0),
            "cost_saved_usd": stats.get('cost_saved_usd', 0)
        },
        "performance": {
            "requests_last_hour": stats.get('requests_last_hour', 0),
            "success_rate_pct": stats.get('success_rate_pct', 0),
            "avg_duration_ms": stats.get('avg_duration_ms', 0),
            "p95_duration_ms": stats.get('p95_duration_ms', 0)
        }
    }
```

**Benefits:**
- Monitor system health in real-time
- Identify performance degradation early
- Track cost savings from caching
- Ready for external monitoring tools

**Effort:** ~20 minutes

---

### 1.3 Prometheus Metrics Endpoint

**Problem:** No standardized metrics format for monitoring systems.

**Solution:** Add Prometheus-compatible metrics endpoint.

**Implementation:**
```python
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
from fastapi import Response

# Define metrics
api_requests_total = Counter(
    'api_requests_total',
    'Total API requests',
    ['endpoint', 'status']
)
api_request_duration = Histogram(
    'api_request_duration_seconds',
    'API request duration',
    ['endpoint']
)
cache_hits_total = Counter('cache_hits_total', 'Total cache hits')
cache_misses_total = Counter('cache_misses_total', 'Total cache misses')
llm_cost_total = Counter('llm_cost_usd_total', 'Total LLM API costs in USD')
active_analyses = Gauge('active_analyses', 'Number of analyses currently running')

@app.get("/metrics")
async def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

# Usage in endpoints
@app.post("/analyze")
async def start_analysis(request: AnalysisRequest, background_tasks: BackgroundTasks):
    with api_request_duration.labels(endpoint='/analyze').time():
        try:
            result = # ... existing code ...
            api_requests_total.labels(endpoint='/analyze', status='success').inc()

            if result.get('cached'):
                cache_hits_total.inc()
            else:
                cache_misses_total.inc()

            return result
        except Exception as e:
            api_requests_total.labels(endpoint='/analyze', status='error').inc()
            raise
```

**Benefits:**
- Industry-standard metrics format
- Integration with Grafana dashboards
- Automated alerting on anomalies
- Historical trend analysis

**Effort:** ~15 minutes

---

## Priority 2: Production Reliability

### 2.1 Graceful Shutdown Handler

**Problem:** Hard kills during deployment may drop in-flight requests.

**Solution:** Implement SIGTERM handler for graceful shutdown.

**Implementation:**
```python
import signal
import asyncio

shutdown_event = asyncio.Event()

def handle_shutdown(signum, frame):
    logger.info("Received shutdown signal, finishing in-flight requests...")
    shutdown_event.set()

signal.signal(signal.SIGTERM, handle_shutdown)
signal.signal(signal.SIGINT, handle_shutdown)

@app.middleware("http")
async def check_shutdown(request: Request, call_next):
    if shutdown_event.is_set():
        return JSONResponse(
            status_code=503,
            content={"error": "Server shutting down, please retry"},
            headers={"Retry-After": "10"}
        )
    return await call_next(request)

@app.on_event("shutdown")
async def shutdown_handler():
    logger.info("Waiting for in-flight requests to complete...")
    # Wait for background tasks to finish (timeout after 30s)
    await asyncio.sleep(min(30, max_background_task_duration))
    logger.info("Shutdown complete")
```

**Benefits:**
- Zero-downtime deployments
- Kubernetes/ECS compatibility
- Better user experience during rollouts
- Prevents request loss

**Effort:** ~15 minutes

---

### 2.2 Circuit Breaker for External APIs

**Problem:** If Tavily/OpenAI APIs are down, we keep retrying and wasting resources.

**Solution:** Implement circuit breaker pattern.

**Implementation:**
```python
from enum import Enum
from datetime import datetime, timedelta

class CircuitState(Enum):
    CLOSED = "closed"  # Normal operation
    OPEN = "open"      # Failing, reject immediately
    HALF_OPEN = "half_open"  # Testing if recovered

class CircuitBreaker:
    def __init__(self, failure_threshold=5, timeout_seconds=60):
        self.failure_threshold = failure_threshold
        self.timeout = timedelta(seconds=timeout_seconds)
        self.failures = 0
        self.state = CircuitState.CLOSED
        self.last_failure_time = None

    def call(self, func, *args, **kwargs):
        if self.state == CircuitState.OPEN:
            if datetime.now() - self.last_failure_time > self.timeout:
                self.state = CircuitState.HALF_OPEN
            else:
                raise Exception("Circuit breaker is OPEN")

        try:
            result = func(*args, **kwargs)
            if self.state == CircuitState.HALF_OPEN:
                self.state = CircuitState.CLOSED
                self.failures = 0
            return result
        except Exception as e:
            self.failures += 1
            self.last_failure_time = datetime.now()

            if self.failures >= self.failure_threshold:
                self.state = CircuitState.OPEN
                logger.error(f"Circuit breaker opened after {self.failures} failures")
            raise

# Usage
tavily_breaker = CircuitBreaker(failure_threshold=3, timeout_seconds=60)
openai_breaker = CircuitBreaker(failure_threshold=5, timeout_seconds=120)

def search_with_circuit_breaker(query):
    return tavily_breaker.call(tavily.search, query)
```

**Benefits:**
- Fail fast when dependencies are down
- Automatic recovery testing
- Reduced resource waste
- Better error messages to users

**Effort:** ~30 minutes

---

## Priority 3: Performance & Testing

### 3.1 Load Testing & Benchmarks

**Problem:** No documented performance characteristics under load.

**Solution:** Create load testing suite and document results.

**Implementation:**
```python
# tests/load_test.py
import asyncio
import time
from concurrent.futures import ThreadPoolExecutor
import requests
import statistics

def load_test(n_concurrent=10, n_total=50):
    """Test concurrent request handling"""
    base_url = "http://localhost:8000"
    companies = ["LangChain", "Pinecone", "Anthropic", "OpenAI", "Vercel"]

    results = []

    def make_request(i):
        company = companies[i % len(companies)]
        start = time.time()

        try:
            resp = requests.post(
                f"{base_url}/analyze",
                json={"company_name": company}
            )

            # Poll for completion
            max_wait = 120
            elapsed = 0
            while elapsed < max_wait:
                status_resp = requests.get(f"{base_url}/status/{company}")
                data = status_resp.json()

                if data.get("status") == "completed":
                    duration = time.time() - start
                    return {
                        "success": True,
                        "duration": duration,
                        "cached": data.get("cached", False),
                        "cost": data.get("total_cost", 0)
                    }

                time.sleep(2)
                elapsed += 2

            return {"success": False, "error": "timeout"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    with ThreadPoolExecutor(max_workers=n_concurrent) as executor:
        results = list(executor.map(make_request, range(n_total)))

    # Analyze results
    successes = [r for r in results if r.get('success')]
    cached = [r for r in successes if r.get('cached')]
    uncached = [r for r in successes if not r.get('cached')]

    print(f"\n{'='*70}")
    print(f"Load Test: {n_concurrent} concurrent users, {n_total} total requests")
    print(f"{'='*70}")
    print(f"Success rate: {len(successes)/n_total*100:.1f}%")
    print(f"Cache hit rate: {len(cached)/len(successes)*100:.1f}%" if successes else "N/A")

    if cached:
        cached_durations = [r['duration'] for r in cached]
        print(f"\nCached requests:")
        print(f"  Avg: {statistics.mean(cached_durations):.2f}s")
        print(f"  P95: {statistics.quantiles(cached_durations, n=20)[18]:.2f}s")

    if uncached:
        uncached_durations = [r['duration'] for r in uncached]
        print(f"\nUncached requests:")
        print(f"  Avg: {statistics.mean(uncached_durations):.2f}s")
        print(f"  P95: {statistics.quantiles(uncached_durations, n=20)[18]:.2f}s")

    total_cost = sum(r.get('cost', 0) for r in uncached)
    print(f"\nTotal LLM cost: ${total_cost:.4f}")
    print(f"Cost per analysis (with {len(cached)/len(successes)*100:.0f}% cache hit): ${total_cost/n_total:.4f}")
    print(f"{'='*70}\n")

if __name__ == "__main__":
    load_test(n_concurrent=5, n_total=25)
```

**Document results in README:**
```markdown
## Performance Benchmarks

**Test Configuration:** 5 concurrent users, 25 requests, local deployment

| Metric | Cached | Uncached |
|--------|--------|----------|
| Avg Response Time | 1.2s | 24.5s |
| P95 Response Time | 2.1s | 28.3s |
| Success Rate | 100% | 100% |

**Cache Performance:**
- Hit rate: 76% (after warmup)
- Cost savings: $0.22 per 1000 requests
- Throughput: ~120 analyses/hour

**Bottlenecks:**
1. Research agent (Tavily): ~7s
2. Comparison agent: ~6s
3. Strategy agent: ~8s

**Optimization Opportunities:**
- Parallel agent execution (research + comparison)
- Streaming responses via SSE
```

**Benefits:**
- Understand system limits
- Identify bottlenecks
- Quantify cache benefits
- Set SLAs/SLOs

**Effort:** ~30 minutes (test) + ~15 minutes (documentation)

---

### 3.2 Agent Performance Profiling

**Problem:** Don't know which parts of agent execution are slow.

**Solution:** Add detailed profiling per agent step.

**Implementation:**
```python
import cProfile
import pstats
from io import StringIO

class AgentProfiler:
    def __init__(self, agent_name: str):
        self.agent_name = agent_name
        self.profiler = cProfile.Profile()

    def __enter__(self):
        self.profiler.enable()
        return self

    def __exit__(self, *args):
        self.profiler.disable()

        s = StringIO()
        stats = pstats.Stats(self.profiler, stream=s)
        stats.sort_stats('cumulative')
        stats.print_stats(10)  # Top 10 functions

        logger.debug(f"Profile for {self.agent_name}:\n{s.getvalue()}")

# Usage in agents
def research_agent(state):
    with AgentProfiler("research"):
        # ... existing code ...
```

**Benefits:**
- Identify slow functions
- Optimize hot paths
- Reduce latency

**Effort:** ~20 minutes

---

## Priority 4: Developer Experience

### 4.1 Local Development Docker Compose

**Problem:** Setting up local environment requires multiple manual steps.

**Solution:** Single-command local environment setup.

**Implementation:**
```yaml
# docker-compose.yml
version: '3.8'

services:
  api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - TAVILY_API_KEY=${TAVILY_API_KEY}
    volumes:
      - ./outputs:/app/outputs
      - ./logs:/app/logs
    command: uvicorn api.main:app --host 0.0.0.0 --reload

  # Optional: Add Redis for production-like cache
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

  # Optional: Prometheus for metrics
  prometheus:
    image: prom/prometheus:latest
    ports:
      - "9090:9090"
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
```

**Benefits:**
- Consistent dev environment
- Easier onboarding
- Production parity

**Effort:** ~20 minutes

---

### 4.2 Environment Validation Script

**Problem:** Silent failures when API keys are wrong or missing.

**Solution:** Startup validation with clear error messages.

**Implementation:**
```python
# src/config.py
def validate_environment():
    """Validate all required environment variables and API access"""
    errors = []

    # Check API keys
    if not config.OPENAI_API_KEY:
        errors.append("OPENAI_API_KEY not set")

    if not config.TAVILY_API_KEY:
        errors.append("TAVILY_API_KEY not set")

    # Test API access
    try:
        import openai
        openai.api_key = config.OPENAI_API_KEY
        # Quick test call
        openai.Model.list()
    except Exception as e:
        errors.append(f"OpenAI API test failed: {e}")

    try:
        from src.tools.web_search import WebSearchTool
        tool = WebSearchTool()
        # Quick test search
        tool.search("test")
    except Exception as e:
        errors.append(f"Tavily API test failed: {e}")

    if errors:
        print("\n❌ Environment validation failed:\n")
        for error in errors:
            print(f"  - {error}")
        print("\nPlease check your .env file and API keys.\n")
        sys.exit(1)

    print("✅ Environment validation passed\n")

# api/main.py
@app.on_event("startup")
async def startup_validation():
    validate_environment()
    app.state.start_time = datetime.now()
```

**Benefits:**
- Fail fast with clear errors
- Better developer experience
- Prevent runtime surprises

**Effort:** ~15 minutes

---

## Summary & Roadmap

### Phase 1: Observability (1-1.5 hours)
- [ ] Structured logging with correlation IDs
- [ ] Enhanced health check endpoint
- [ ] Prometheus metrics endpoint

### Phase 2: Reliability (45 min)
- [ ] Graceful shutdown handler
- [ ] Circuit breaker for external APIs

### Phase 3: Performance (1 hour)
- [ ] Load testing suite
- [ ] Performance documentation
- [ ] Agent profiling

### Phase 4: Developer Experience (30 min)
- [ ] Docker compose setup
- [ ] Environment validation

**Total estimated effort:** ~3-4 hours
**Impact:** Transforms project from "good demo" to "production-ready system"

---

## Future Considerations

### Advanced Features (Stretch Goals)
- WebSocket/SSE for real-time progress updates
- Distributed tracing (OpenTelemetry)
- Rate limiting per API key
- Multi-tenancy support
- Scheduled/cron analyses
- Historical trend tracking
- Custom scoring dimensions
- PDF report generation

### Infrastructure
- Kubernetes manifests
- Terraform for cloud deployment
- GitHub Actions CI/CD
- Automated security scanning
- Performance regression tests

### Data & Analytics
- Analysis result database (PostgreSQL)
- Time-series metrics (InfluxDB)
- Competitor trend tracking
- Industry benchmark datasets
