"""
Zones API Endpoint
Provides API endpoints for fetching supply/demand zones and swing points
"""

from fastapi import APIRouter, Query, HTTPException
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import time

router = APIRouter()


@router.get("/api/zones")
async def get_zones(
    symbol: str = Query(..., description="Trading symbol (e.g., BTCUSD, BTCUSDT, XAUUSD)"),
    from_time: Optional[int] = Query(None, alias="from", description="Start timestamp (Unix seconds)"),
    to_time: Optional[int] = Query(None, alias="to", description="End timestamp (Unix seconds)"),
    interval: Optional[str] = Query("60", description="Chart interval (e.g., '60' for 1h, '240' for 4h, 'D' for daily)")
):
    """
    Get supply/demand zones and swing points for a given symbol and time range
    
    Args:
        symbol: Trading symbol
        from_time: Start timestamp in Unix seconds (optional, defaults to 24 hours ago)
        to_time: End timestamp in Unix seconds (optional, defaults to now)
        interval: Chart interval (default: "60" for 1 hour)
    
    Returns:
        JSON object containing:
        - zones: Array of zone objects with fromTime, toTime, high, low, color
        - swings: Array of swing objects with timestamp, price, type
    """
    try:
        # Default time range: last 24 hours if not provided
        current_time = int(time.time())
        if to_time is None:
            to_time = current_time
        if from_time is None:
            # Default to 24 hours ago
            from_time = current_time - (24 * 3600)
        
        # Validate time range
        if from_time >= to_time:
            raise HTTPException(
                status_code=400,
                detail="from_time must be less than to_time"
            )
        
        # Generate mock data for testing
        zones = generate_mock_zones(symbol, from_time, to_time)
        swings = generate_mock_swings(symbol, from_time, to_time)
        
        return {
            "symbol": symbol,
            "from": from_time,
            "to": to_time,
            "interval": interval,
            "zones": zones,
            "swings": swings,
            "zones_count": len(zones),
            "swings_count": len(swings),
            "timestamp": current_time
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching zones: {str(e)}"
        )


def generate_mock_zones(symbol: str, from_time: int, to_time: int) -> List[Dict]:
    """
    Generate mock supply/demand zones for testing
    
    Args:
        symbol: Trading symbol
        from_time: Start timestamp
        to_time: End timestamp
    
    Returns:
        List of zone objects (1 zone for testing)
    """
    # Mock zone data - Supply zone (red)
    zone = {
        "fromTime": from_time,
        "toTime": to_time,
        "high": 65000.0,  # Top of supply zone
        "low": 64500.0,   # Bottom of supply zone
        "color": "rgba(255, 0, 0, 0.2)"  # Semi-transparent red
    }
    
    return [zone]


def generate_mock_swings(symbol: str, from_time: int, to_time: int) -> List[Dict]:
    """
    Generate mock swing highs and lows for testing
    
    Args:
        symbol: Trading symbol
        from_time: Start timestamp
        to_time: End timestamp
    
    Returns:
        List of swing objects
    """
    # Calculate time range
    time_range = to_time - from_time
    quarter = time_range // 4
    three_quarters = time_range * 3 // 4
    
    # Mock swing data
    swings = [
        {
            "timestamp": from_time + quarter,
            "price": 64000.0,
            "type": "high"
        },
        {
            "timestamp": from_time + three_quarters,
            "price": 61800.0,
            "type": "low"
        }
    ]
    
    return swings

