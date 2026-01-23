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
from backend.api import chart_data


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
app.include_router(chart_data.router)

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

# Include Price Action API router
try:
    from backend.api import price_action_api
    app.include_router(price_action_api.router)
    print("Price Action API router loaded successfully")
except ImportError as e:
    print(f"Warning: Could not import price_action_api: {e}")

# Include Indicators API router
try:
    from backend.api import indicators_api
    app.include_router(indicators_api.router)
    print("Indicators API router loaded successfully")
except ImportError as e:
    print(f"Warning: Could not import indicators_api: {e}")

# Include cTrader API router
try:
    from backend.api import ctrader_api
    app.include_router(ctrader_api.router)
    print("cTrader API router loaded successfully")
except ImportError as e:
    print(f"Warning: Could not import ctrader_api: {e}")

# Include Analysis API router
try:
    from backend.api import analysis_api
    app.include_router(analysis_api.router)
    print("Analysis API router loaded successfully")
except ImportError as e:
    print(f"Warning: Could not import analysis_api: {e}")

# Include Learning Chart Lab API router
try:
    import importlib.util
    learning_chart_api_path = os.path.join(project_root, "tests", "learning-chart-lab", "backend", "api.py")
    if os.path.exists(learning_chart_api_path):
        spec = importlib.util.spec_from_file_location("learning_chart_api", learning_chart_api_path)
        learning_chart_api = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(learning_chart_api)
        app.include_router(learning_chart_api.router)
        print("Learning Chart Lab API router loaded successfully")
except Exception as e:
    print(f"Warning: Could not import learning_chart_api: {e}")


# Mount tests folder for learning chart lab
tests_root = os.path.join(project_root, "tests", "learning-chart-lab", "frontend")
if os.path.exists(tests_root):
    app.mount("/tests/learning-chart-lab", StaticFiles(directory=tests_root, html=True), name="learning_chart_lab")
    print(f"Learning Chart Lab mounted at /tests/learning-chart-lab")



@app.get("/")
async def root():
    """Root endpoint - redirect to the dashboard"""
    return RedirectResponse(url="/html/dashboard/dashboard.html")


@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

