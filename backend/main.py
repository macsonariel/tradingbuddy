"""
Trading Buddy Backend API
FastAPI backend for serving market analysis data
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, RedirectResponse
from typing import Optional, List, Dict
from datetime import datetime
import sys
import os
from fastapi import APIRouter

# Add project root to path (parent of backend directory)
backend_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(backend_dir)
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# Now import from backend package
from backend.api import chart_data, analysis_api

# Import indicators_api with error handling
try:
    from backend.api import indicators_api
except ImportError as e:
    print(f"Warning: Could not import indicators_api: {e}")
    indicators_api = None

# Import price_action_api with error handling
try:
    from backend.api import price_action_api
except ImportError as e:
    print(f"Warning: Could not import price_action_api: {e}")
    price_action_api = None


app = FastAPI(
    title="Trading Buddy API",
    description="Market analysis API for Trading Buddy",
    version="1.0.0"
)

# CORS middleware to allow frontend requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static directories for HTML, CSS, and JavaScript (from app/ folder)
app_root = os.path.join(project_root, "app")
app.mount("/app/html", StaticFiles(directory=os.path.join(app_root, "html")), name="app_html")
app.mount("/app/css", StaticFiles(directory=os.path.join(app_root, "css")), name="app_css")
app.mount("/app/js", StaticFiles(directory=os.path.join(app_root, "js")), name="app_js")
app.mount("/html", StaticFiles(directory=os.path.join(app_root, "html")), name="html")
app.mount("/css", StaticFiles(directory=os.path.join(app_root, "css")), name="css")
app.mount("/js", StaticFiles(directory=os.path.join(app_root, "js")), name="js")
app.mount("/script", StaticFiles(directory=os.path.join(app_root, "js")), name="script")  # Alias for backwards compatibility
app.mount("/img", StaticFiles(directory=os.path.join(app_root, "img")), name="img")

# Mount static content directory for lesson HTML content
static_root = os.path.join(project_root, "static")
app.mount("/static", StaticFiles(directory=static_root), name="static")

# Mount backend directories for auth and chart
backend_auth = os.path.join(project_root, "backend", "auth")
app.mount("/backend/auth", StaticFiles(directory=backend_auth), name="backend_auth")

backend_chart = os.path.join(project_root, "backend", "chart")
app.mount("/backend/chart", StaticFiles(directory=backend_chart), name="backend_chart")

# Include routers
# Include routers
app.include_router(chart_data.router)
app.include_router(analysis_api.router)

# Include indicators router if available
if indicators_api:
    app.include_router(indicators_api.router)
    print("Indicators API router loaded successfully")
else:
    print("Warning: Indicators API router not available")

# Include price action router if available
if price_action_api:
    app.include_router(price_action_api.router)
    print("Price Action API router loaded successfully")
else:
    print("Warning: Price Action API router not available")

# Include SMC API router
try:
    from backend.api import smc_api
    app.include_router(smc_api.router)
    print("SMC API router loaded successfully")
except ImportError as e:
    print(f"Warning: Could not import smc_api: {e}")

# Include Core API router
try:
    from backend.api import core_api
    app.include_router(core_api.router)
    print("Core API router loaded successfully")
except ImportError as e:
    print(f"Warning: Could not import core_api: {e}")

# Include Narrative API router
try:
    from backend.api import narrative_api
    app.include_router(narrative_api.router)
    print("Narrative API router loaded successfully")
except ImportError as e:
    print(f"Warning: Could not import narrative_api: {e}")




@app.get("/")
async def root():
    """Root endpoint - redirect to the dashboard"""
    return RedirectResponse(url="/html/dashboard/dashboard.html")


@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}


@app.post("/api/summarize-scanners")
async def summarize_scanners():
    """Trigger scanner summary generation and return output path or error."""
    try:
        # Import the summary collector and run it
        from backend.chart.summary import collect_scanners

        # run the collector (it returns integer exit code)
        rc = collect_scanners.main()
        if rc == 0:
            return {"status": "ok", "path": "backend/chart/summary/sum.txt"}
        else:
            raise HTTPException(status_code=500, detail=f"collector exited with code {rc}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

