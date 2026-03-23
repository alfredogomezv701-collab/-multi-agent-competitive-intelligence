"""FastAPI application for Competitive Intelligence Analyzer"""

from fastapi import FastAPI, HTTPException, BackgroundTasks, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from pathlib import Path
from collections import OrderedDict
import logging
import threading
from datetime import datetime, timedelta
import markdown

from src.graph import analyze_company, save_report

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Competitive Intelligence API",
    description="Multi-agent system for analyzing companies using LangGraph",
    version="1.0.0"
)

# CORS Configuration - Allow frontend to access API
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",  # React dev server
        "http://localhost:5173",  # Vite dev server
        "http://localhost:8080",  # Alternative dev port
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure Jinja2 templates
templates = Jinja2Templates(directory="templates")

# Add markdown filter to Jinja2
def markdown_filter(text):
    """Convert markdown to HTML"""
    if not text:
        return ""
    return markdown.markdown(text, extensions=['extra', 'nl2br'])

templates.env.filters['markdown'] = markdown_filter

# Thread-safe cache with TTL and LRU eviction
class AnalysisCache:
    """Thread-safe cache with TTL and LRU eviction"""

    def __init__(self, max_size: int = 100, ttl_hours: int = 24):
        self._cache: OrderedDict[str, Dict[str, Any]] = OrderedDict()
        self._lock = threading.Lock()
        self.max_size = max_size
        self.ttl = timedelta(hours=ttl_hours)

    def _evict_expired(self) -> None:
        """Remove expired entries (must be called with lock held)"""
        now = datetime.now()
        expired_keys = []

        for key, value in self._cache.items():
            completed_at = value.get("completed_at")
            if completed_at:
                completed_time = datetime.fromisoformat(completed_at)
                if now - completed_time > self.ttl:
                    expired_keys.append(key)

        for key in expired_keys:
            logger.info(f"Evicting expired cache entry: {key}")
            del self._cache[key]

    def _evict_lru(self) -> None:
        """Remove least recently used entry (must be called with lock held)"""
        if len(self._cache) >= self.max_size:
            oldest_key = next(iter(self._cache))
            logger.info(f"Cache full, evicting LRU entry: {oldest_key}")
            del self._cache[oldest_key]

    def get(self, key: str) -> Optional[Dict[str, Any]]:
        """Get item from cache (thread-safe)"""
        with self._lock:
            self._evict_expired()
            if key in self._cache:
                # Move to end (mark as recently used)
                self._cache.move_to_end(key)
                return self._cache[key]
            return None

    def set(self, key: str, value: Dict[str, Any]) -> None:
        """Set item in cache (thread-safe)"""
        with self._lock:
            self._evict_expired()
            self._evict_lru()

            # Update or insert
            if key in self._cache:
                self._cache.move_to_end(key)
            self._cache[key] = value

    def update(self, key: str, updates: Dict[str, Any]) -> None:
        """Update existing cache entry (thread-safe)"""
        with self._lock:
            if key in self._cache:
                self._cache[key].update(updates)
                self._cache.move_to_end(key)

    def delete(self, key: str) -> bool:
        """Delete item from cache (thread-safe)"""
        with self._lock:
            if key in self._cache:
                del self._cache[key]
                return True
            return False

    def contains(self, key: str) -> bool:
        """Check if key exists (thread-safe)"""
        with self._lock:
            self._evict_expired()
            return key in self._cache

    def list_all(self) -> List[Dict[str, Any]]:
        """Get all cache entries (thread-safe)"""
        with self._lock:
            self._evict_expired()
            return [
                {
                    "company_name": k,
                    "status": v.get("status"),
                    "started_at": v.get("started_at"),
                    "completed_at": v.get("completed_at"),
                    "total_cost": v.get("total_cost")
                }
                for k, v in self._cache.items()
            ]

    def size(self) -> int:
        """Get cache size (thread-safe)"""
        with self._lock:
            return len(self._cache)


# Initialize cache (24h TTL, max 100 entries)
analysis_cache = AnalysisCache(max_size=100, ttl_hours=24)

# Allowed visualization filenames (security whitelist)
ALLOWED_VISUALIZATIONS = {
    "feature_radar.png",
    "overall_scores.png",
    "pricing_tiers.png"
}


# Request/Response Models

class AnalysisRequest(BaseModel):
    """Request model for starting a new analysis"""
    company_name: str = Field(..., min_length=1, max_length=100, description="Name of company to analyze")
    include_visualizations: bool = Field(default=True, description="Generate visualization charts")

    class Config:
        json_schema_extra = {
            "example": {
                "company_name": "LangChain",
                "include_visualizations": True
            }
        }


class AnalysisStatus(BaseModel):
    """Response model for analysis status"""
    company_name: str
    status: str  # "running", "completed", "failed"
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    report_path: Optional[str] = None
    total_cost: Optional[float] = None
    total_tokens: Optional[int] = None
    error: Optional[str] = None
    cached: bool = False  # Indicates if result was returned from cache


class AnalysisResult(BaseModel):
    """Complete analysis result"""
    company_name: str
    status: str
    research_data: Optional[Dict[str, Any]] = None
    features: Optional[Dict[str, Any]] = None
    competitors: Optional[List[str]] = None
    comparison_matrix: Optional[Dict[str, Any]] = None
    strategic_insights: Optional[str] = None
    visualizations: Optional[List[str]] = None
    total_tokens: int = 0
    total_cost: float = 0.0
    agent_trace: List[Dict[str, Any]] = []


# Background task function

def run_analysis_task(company_name: str, include_visualizations: bool) -> None:
    """Run analysis in background and store results (thread-safe)"""
    try:
        logger.info(f"Starting background analysis for: {company_name}")

        # Update status to running (thread-safe)
        analysis_cache.update(company_name, {"status": "running"})

        # Run the analysis
        result = analyze_company(company_name, include_visualizations)

        # Save report
        report_path = save_report(result)
        result["report_path"] = report_path
        result["completed_at"] = datetime.now().isoformat()

        # Store result (thread-safe)
        analysis_cache.set(company_name, result)

        logger.info(f"Completed analysis for: {company_name}")

    except Exception as e:
        logger.error(f"Analysis failed for {company_name}: {e}")

        # Get started_at from cache
        existing = analysis_cache.get(company_name)
        started_at = existing.get("started_at") if existing else datetime.now().isoformat()

        # Store failure (thread-safe)
        analysis_cache.set(company_name, {
            "company_name": company_name,
            "status": "failed",
            "error": str(e),
            "started_at": started_at,
            "completed_at": datetime.now().isoformat()
        })


# API Endpoints

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Homepage with analysis form"""
    # Get list of recent analyses (latest 9 for 3x3 grid)
    all_analyses = analysis_cache.list_all()
    # Sort by started_at descending (most recent first), handling None values
    recent_analyses = sorted(
        all_analyses,
        key=lambda x: x.get("started_at") or "0000-00-00",
        reverse=True
    )[:9]

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "recent_analyses": recent_analyses
        }
    )


@app.get("/api/health")
def health_check():
    """Health check endpoint"""
    return {
        "service": "Competitive Intelligence API",
        "status": "healthy",
        "version": "1.0.0",
        "cache_size": analysis_cache.size(),
        "cache_max_size": analysis_cache.max_size,
        "cache_ttl_hours": analysis_cache.ttl.total_seconds() / 3600
    }


@app.post("/analyze", response_model=AnalysisStatus)
async def start_analysis(request: AnalysisRequest, background_tasks: BackgroundTasks):
    """
    Start a new competitive intelligence analysis for a company.

    The analysis runs in the background and can take 20-60 seconds.
    Use the GET /status/{company_name} endpoint to check progress.

    Request deduplication: If a recent completed analysis exists (< 24h),
    returns the cached result instead of running a new analysis.
    """
    company_name = request.company_name.strip()

    # Request deduplication - check for recent completed analysis
    existing = analysis_cache.get(company_name)
    if existing:
        status = existing.get("status")

        # If analysis is running, return conflict
        if status == "running":
            raise HTTPException(
                status_code=409,
                detail=f"Analysis already running for {company_name}"
            )

        # If recent completed analysis exists, return cached result
        if status == "completed":
            completed_at = existing.get("completed_at")
            if completed_at:
                completed_time = datetime.fromisoformat(completed_at)
                age_hours = (datetime.now() - completed_time).total_seconds() / 3600

                if age_hours < 24:
                    logger.info(f"Returning cached analysis for {company_name} (age: {age_hours:.1f}h)")
                    return AnalysisStatus(
                        company_name=company_name,
                        status="completed",
                        started_at=existing.get("started_at"),
                        completed_at=completed_at,
                        report_path=existing.get("report_path"),
                        total_cost=existing.get("total_cost"),
                        total_tokens=existing.get("total_tokens"),
                        cached=True
                    )

    # Initialize status (thread-safe)
    analysis_cache.set(company_name, {
        "company_name": company_name,
        "status": "pending",
        "started_at": datetime.now().isoformat()
    })

    # Queue background task
    background_tasks.add_task(
        run_analysis_task,
        company_name,
        request.include_visualizations
    )

    logger.info(f"Queued new analysis for: {company_name}")

    started_at = analysis_cache.get(company_name).get("started_at")
    return AnalysisStatus(
        company_name=company_name,
        status="pending",
        started_at=started_at
    )


@app.get("/status/{company_name}", response_model=AnalysisStatus)
def get_status(company_name: str):
    """
    Get the status of an analysis.

    Returns current status: pending, running, completed, or failed.
    """
    result = analysis_cache.get(company_name)

    if not result:
        raise HTTPException(
            status_code=404,
            detail=f"No analysis found for {company_name}"
        )

    return AnalysisStatus(
        company_name=result["company_name"],
        status=result.get("status", "unknown"),
        started_at=result.get("started_at"),
        completed_at=result.get("completed_at"),
        report_path=result.get("report_path"),
        total_cost=result.get("total_cost"),
        total_tokens=result.get("total_tokens"),
        error=result.get("error")
    )


@app.get("/result/{company_name}", response_model=AnalysisResult)
def get_result(company_name: str):
    """
    Get the complete analysis results for a company.

    Only available after analysis is completed.
    """
    result = analysis_cache.get(company_name)

    if not result:
        raise HTTPException(
            status_code=404,
            detail=f"No analysis found for {company_name}"
        )

    if result.get("status") != "completed":
        raise HTTPException(
            status_code=400,
            detail=f"Analysis not completed. Current status: {result.get('status')}"
        )

    return AnalysisResult(**result)


@app.get("/report/{company_name}", response_class=HTMLResponse)
async def view_report(request: Request, company_name: str):
    """
    Display analysis results as an HTML page.

    Shows complete analysis with visualizations, metrics, and insights.
    """
    result = analysis_cache.get(company_name)

    if not result or result.get("status") != "completed":
        # Redirect back to home if not ready
        return RedirectResponse(url="/", status_code=303)

    return templates.TemplateResponse(
        request=request,
        name="report.html",
        context={
            "company_name": result.get("company_name"),
            "total_cost": result.get("total_cost", 0.0),
            "total_tokens": result.get("total_tokens", 0),
            "agent_trace": result.get("agent_trace", []),
            "visualizations": result.get("visualizations", []),
            "strategic_insights": result.get("strategic_insights", ""),
            "features": result.get("features"),
            "comparison_matrix": result.get("comparison_matrix")
        }
    )


@app.get("/download/{company_name}")
def download_report(company_name: str):
    """
    Download the markdown report for a company analysis.

    Returns the report.md file for download.
    """
    result = analysis_cache.get(company_name)

    if not result:
        raise HTTPException(
            status_code=404,
            detail=f"No analysis found for {company_name}"
        )

    if result.get("status") != "completed":
        raise HTTPException(
            status_code=400,
            detail=f"Analysis not completed. Current status: {result.get('status')}"
        )

    report_path = result.get("report_path")
    if not report_path or not Path(report_path).exists():
        raise HTTPException(
            status_code=404,
            detail="Report file not found"
        )

    return FileResponse(
        path=report_path,
        media_type="text/markdown",
        filename=f"{company_name}_report.md"
    )


@app.get("/visualization/{company_name}/{filename}")
def get_visualization(company_name: str, filename: str):
    """
    Download a specific visualization chart.

    Available filenames: feature_radar.png, overall_scores.png, pricing_tiers.png

    Security: Only whitelisted filenames are allowed to prevent path traversal.
    """
    # Security: Validate filename against whitelist
    if filename not in ALLOWED_VISUALIZATIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid filename. Allowed: {', '.join(ALLOWED_VISUALIZATIONS)}"
        )

    result = analysis_cache.get(company_name)

    if not result:
        raise HTTPException(
            status_code=404,
            detail=f"No analysis found for {company_name}"
        )

    if result.get("status") != "completed":
        raise HTTPException(
            status_code=400,
            detail=f"Analysis not completed. Current status: {result.get('status')}"
        )

    # Get visualization directory from report path
    report_path = result.get("report_path")
    if not report_path:
        raise HTTPException(status_code=404, detail="Report path not found")

    viz_dir = Path(report_path).parent
    viz_path = viz_dir / filename

    # Security: Verify the resolved path is within the expected directory
    try:
        viz_path_resolved = viz_path.resolve()
        viz_dir_resolved = viz_dir.resolve()

        if not viz_path_resolved.is_relative_to(viz_dir_resolved):
            raise HTTPException(
                status_code=400,
                detail="Invalid file path"
            )
    except (ValueError, OSError):
        raise HTTPException(
            status_code=400,
            detail="Invalid file path"
        )

    if not viz_path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Visualization {filename} not found"
        )

    return FileResponse(
        path=str(viz_path),
        media_type="image/png",
        filename=filename
    )


@app.get("/analyses")
def list_analyses():
    """
    List all analyses in the cache.

    Returns a summary of all completed and in-progress analyses.
    Automatically excludes expired entries.
    """
    summaries = analysis_cache.list_all()
    return {"analyses": summaries, "count": len(summaries)}


@app.delete("/analysis/{company_name}")
def delete_analysis(company_name: str):
    """
    Delete an analysis from the cache.

    Note: This only removes from cache, not from disk.
    """
    deleted = analysis_cache.delete(company_name)

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail=f"No analysis found for {company_name}"
        )

    return {"message": f"Analysis for {company_name} deleted from cache"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
