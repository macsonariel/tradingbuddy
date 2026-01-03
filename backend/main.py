"""
Trading Buddy Backend API
FastAPI backend for serving market analysis data
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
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
from backend import dummy_analysis as analysis
from backend.api import chart_data, zones_api

# Import indicators_api with error handling
try:
    from backend.api import indicators_api
except ImportError as e:
    print(f"Warning: Could not import indicators_api: {e}")
    indicators_api = None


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
app.mount("/html", StaticFiles(directory=os.path.join(app_root, "html")), name="html")
app.mount("/css", StaticFiles(directory=os.path.join(app_root, "css")), name="css")
app.mount("/js", StaticFiles(directory=os.path.join(app_root, "js")), name="js")
app.mount("/script", StaticFiles(directory=os.path.join(app_root, "js")), name="script")  # Alias for backwards compatibility
app.mount("/img", StaticFiles(directory=os.path.join(app_root, "img")), name="img")

# Mount backend chart client-side scripts (indicators-api.js, structure renders)
backend_chart = os.path.join(project_root, "backend", "chart")
app.mount("/backend/chart", StaticFiles(directory=backend_chart), name="backend_chart")

# Include routers
app.include_router(chart_data.router)
app.include_router(zones_api.router)

# Include indicators router if available
if indicators_api:
    app.include_router(indicators_api.router)
    print("Indicators API router loaded successfully")
else:
    print("Warning: Indicators API router not available")




@app.get("/")
async def root():
    """Root endpoint - serve the dashboard"""
    dashboard_path = os.path.join(project_root, "html", "dashboard", "dashboard.html")
    if os.path.exists(dashboard_path):
        return FileResponse(dashboard_path)
    return {
        "message": "Trading Buddy API",
        "version": "1.0.0",
        "endpoints": {
            "analyze": "/api/analyze?symbol=XAUUSD&style=intraday&concept=SMC",
            "dashboard": "/html/dashboard/dashboard.html"
        }
    }


@app.get("/api/analyze")
async def analyze_market(
    symbol: str = Query(..., description="Trading symbol (e.g., XAUUSD, EURUSD)"),
    style: Optional[str] = Query("intraday", description="Trading style (intraday, swing, scalping)"),
    concept: Optional[str] = Query("SMC", description="Trading concept (SMC, ICT, Price Action)")
):
    """
    Analyze market and return structured analysis data
    
    Args:
        symbol: Trading pair symbol (e.g., XAUUSD, EURUSD)
        style: Trading style (intraday, swing, scalping)
        concept: Trading concept (SMC, ICT, Price Action)
    
    Returns:
        JSON object with market analysis including zones, BOS, FVG, etc.
    """
    try:
        # Generate dummy OHLCV data
        ohlcv_data = analysis.generate_dummy_ohlcv(symbol)
        
        # Perform market structure analysis
        market_structure = analysis.detect_market_structure(ohlcv_data)
        
        # Detect supply and demand zones
        supply_zones = analysis.detect_supply_zones(ohlcv_data)
        demand_zones = analysis.detect_demand_zones(ohlcv_data)
        
        # Detect fair value gaps
        fvg_zones = analysis.detect_fair_value_gaps(ohlcv_data)
        
        # Determine market phase
        phase = analysis.determine_market_phase(ohlcv_data, market_structure)
        
        # Get trend direction
        trend = analysis.determine_trend(ohlcv_data)
        
        # Get BOS and CHOCH points
        bos_points = market_structure.get("bos", [])
        choch_points = market_structure.get("choch", [])
        
        # Format response
        response = {
            "symbol": symbol,
            "timeframe": "1h",
            "style": style,
            "concept": concept,
            "trend": trend,
            "phase": phase,
            "supplyZones": supply_zones,
            "demandZones": demand_zones,
            "bos": bos_points,
            "choch": choch_points,
            "fvg": fvg_zones,
            "timestamp": datetime.utcnow().isoformat(),
            "analysis": {
                "summary": f"Market is currently in a {phase} phase with {trend} trend. "
                          f"Detected {len(supply_zones)} supply zones and {len(demand_zones)} demand zones. "
                          f"{len(bos_points)} BOS points and {len(choch_points)} CHOCH points identified.",
                "keyLevels": {
                    "resistance": max([zone["to"] for zone in supply_zones]) if supply_zones else None,
                    "support": min([zone["from"] for zone in demand_zones]) if demand_zones else None
                }
            }
        }
        
        return response
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis error: {str(e)}")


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
    uvicorn.run(app, host="0.0.0.0", port=8001)

