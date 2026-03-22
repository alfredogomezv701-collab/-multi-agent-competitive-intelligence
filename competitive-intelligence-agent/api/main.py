"""FastAPI application for Competitive Intelligence Analyzer"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from pathlib import Path
import logging
from datetime import datetime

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

# In-memory storage for analysis results (in production, use a database)
analysis_cache: Dict[str, Dict[str, Any]] = {}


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
    started_at: str
    completed_at: Optional[str] = None
    report_path: Optional[str] = None
    total_cost: Optional[float] = None
    total_tokens: Optional[int] = None
    error: Optional[str] = None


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

def run_analysis_task(company_name: str, include_visualizations: bool):
    """Run analysis in background and store results"""
    try:
        logger.info(f"Starting background analysis for: {company_name}")

        # Update status to running
        analysis_cache[company_name]["status"] = "running"

        # Run the analysis
        result = analyze_company(company_name, include_visualizations)

        # Save report
        report_path = save_report(result)
        result["report_path"] = report_path
        result["completed_at"] = datetime.now().isoformat()

        # Store result
        analysis_cache[company_name] = result

        logger.info(f"Completed analysis for: {company_name}")

    except Exception as e:
        logger.error(f"Analysis failed for {company_name}: {e}")
        analysis_cache[company_name] = {
            "company_name": company_name,
            "status": "failed",
            "error": str(e),
            "started_at": analysis_cache[company_name]["started_at"],
            "completed_at": datetime.now().isoformat()
        }


# API Endpoints

@app.get("/")
def read_root():
    """Health check endpoint"""
    return {
        "service": "Competitive Intelligence API",
        "status": "healthy",
        "version": "1.0.0"
    }


@app.post("/analyze", response_model=AnalysisStatus)
async def start_analysis(request: AnalysisRequest, background_tasks: BackgroundTasks):
    """
    Start a new competitive intelligence analysis for a company.

    The analysis runs in the background and can take 20-60 seconds.
    Use the GET /status/{company_name} endpoint to check progress.
    """
    company_name = request.company_name.strip()

    # Check if analysis already exists and is running
    if company_name in analysis_cache:
        existing = analysis_cache[company_name]
        if existing.get("status") == "running":
            raise HTTPException(
                status_code=409,
                detail=f"Analysis already running for {company_name}"
            )

    # Initialize status
    analysis_cache[company_name] = {
        "company_name": company_name,
        "status": "pending",
        "started_at": datetime.now().isoformat()
    }

    # Queue background task
    background_tasks.add_task(
        run_analysis_task,
        company_name,
        request.include_visualizations
    )

    logger.info(f"Queued analysis for: {company_name}")

    return AnalysisStatus(
        company_name=company_name,
        status="pending",
        started_at=analysis_cache[company_name]["started_at"]
    )


@app.get("/status/{company_name}", response_model=AnalysisStatus)
def get_status(company_name: str):
    """
    Get the status of an analysis.

    Returns current status: pending, running, completed, or failed.
    """
    if company_name not in analysis_cache:
        raise HTTPException(
            status_code=404,
            detail=f"No analysis found for {company_name}"
        )

    result = analysis_cache[company_name]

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
    if company_name not in analysis_cache:
        raise HTTPException(
            status_code=404,
            detail=f"No analysis found for {company_name}"
        )

    result = analysis_cache[company_name]

    if result.get("status") != "completed":
        raise HTTPException(
            status_code=400,
            detail=f"Analysis not completed. Current status: {result.get('status')}"
        )

    return AnalysisResult(**result)


@app.get("/report/{company_name}")
def get_report(company_name: str):
    """
    Download the markdown report for a company analysis.

    Returns the report.md file for download.
    """
    if company_name not in analysis_cache:
        raise HTTPException(
            status_code=404,
            detail=f"No analysis found for {company_name}"
        )

    result = analysis_cache[company_name]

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
    """
    if company_name not in analysis_cache:
        raise HTTPException(
            status_code=404,
            detail=f"No analysis found for {company_name}"
        )

    result = analysis_cache[company_name]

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
    """
    summaries = []
    for company_name, result in analysis_cache.items():
        summaries.append({
            "company_name": company_name,
            "status": result.get("status"),
            "started_at": result.get("started_at"),
            "completed_at": result.get("completed_at"),
            "total_cost": result.get("total_cost")
        })

    return {"analyses": summaries, "count": len(summaries)}


@app.delete("/analysis/{company_name}")
def delete_analysis(company_name: str):
    """
    Delete an analysis from the cache.

    Note: This only removes from cache, not from disk.
    """
    if company_name not in analysis_cache:
        raise HTTPException(
            status_code=404,
            detail=f"No analysis found for {company_name}"
        )

    del analysis_cache[company_name]

    return {"message": f"Analysis for {company_name} deleted from cache"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
