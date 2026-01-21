"""
Learning Chart Lab - Backend API
Provides endpoints for fetching historic data with analysis.

Uses the core engine's swing detector and classifier for consistent results.
"""

from fastapi import APIRouter, Query
from typing import List
import httpx

# Import core engine components
from backend.chart.engines.core.schemas.candle import Candle
from backend.chart.engines.core.schemas.swing import SwingPoint
from backend.chart.engines.core.detectors.swing_detector import detect_swings, SwingDetectorConfig
from backend.chart.engines.core.detectors.swing_classifier import classify_swings

router = APIRouter(prefix="/api/learning-chart", tags=["learning-chart"])


@router.get("/historic")
async def get_historic_data(
    symbol: str = Query(default="BTCUSDT"),
    timeframe: str = Query(default="15m"),
    limit: int = Query(default=100, ge=20, le=500)
):
    """
    Fetch historic candle data from Binance and run swing analysis.
    Uses the core engine's swing detector and classifier.
    """
    # Fetch candles from Binance
    raw_candles = await fetch_binance_klines(symbol, timeframe, limit)
    
    if not raw_candles:
        return {"error": "Failed to fetch data", "candles": [], "swingPoints": []}
    
    # Convert to Candle dataclass for core engine
    candles = [
        Candle(
            timestamp=c["timestamp"],
            open=c["open"],
            high=c["high"],
            low=c["low"],
            close=c["close"],
            volume=c["volume"],
            index=i
        )
        for i, c in enumerate(raw_candles)
    ]
    
    # Use core engine's swing detection (with alternation built-in)
    config = SwingDetectorConfig(lookback=2)
    raw_swings: List[SwingPoint] = detect_swings(candles, timeframe, config)
    
    # Use core engine's swing classifier (HH/HL/LH/LL labels)
    classified_swings: List[SwingPoint] = classify_swings(raw_swings)
    
    # Convert SwingPoints to JSON-serializable format for frontend
    swing_points = [swing_to_dict(s) for s in classified_swings]
    
    # Detect FVGs (still using local logic - could be migrated later)
    fvgs = detect_fvgs(raw_candles)
    
    # Calculate key levels from swing points
    key_levels = calculate_key_levels(swing_points)
    
    return {
        "symbol": symbol,
        "timeframe": timeframe,
        "candles": raw_candles,
        "swingPoints": swing_points,
        "fvgs": fvgs,
        "keyLevels": key_levels
    }


def swing_to_dict(swing: SwingPoint) -> dict:
    """Convert SwingPoint dataclass to JSON-serializable dict for frontend."""
    # Map label to structure for frontend coloring
    structure_map = {
        "HH": "higher_high",
        "HL": "higher_low",
        "LH": "lower_high",
        "LL": "lower_low",
        None: "initial"
    }
    
    return {
        "id": swing.id,
        "index": swing.index,
        "timestamp": swing.timestamp,
        "price": swing.price,
        "type": swing.kind,  # "high" or "low"
        "label": swing.label or ("SH" if swing.kind == "high" else "SL"),
        "structure": structure_map.get(swing.label, "initial"),
        "degree": swing.degree
    }


async def fetch_binance_klines(symbol: str, interval: str, limit: int):
    """Fetch klines from Binance API."""
    url = "https://api.binance.com/api/v3/klines"
    params = {
        "symbol": symbol.upper(),
        "interval": interval,
        "limit": limit
    }
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            candles = []
            for kline in data:
                candles.append({
                    "timestamp": kline[0],
                    "open": float(kline[1]),
                    "high": float(kline[2]),
                    "low": float(kline[3]),
                    "close": float(kline[4]),
                    "volume": float(kline[5])
                })
            
            return candles
    except Exception as e:
        print(f"Error fetching Binance data: {e}")
        return None


def detect_fvgs(candles: list) -> list:
    """Detect Fair Value Gaps (3-candle imbalances)."""
    fvgs = []
    
    for i in range(2, len(candles)):
        c1 = candles[i - 2]
        c3 = candles[i]
        
        # Bullish FVG: candle 3 low > candle 1 high
        if c3["low"] > c1["high"]:
            fvgs.append({
                "startIndex": i - 1,
                "endIndex": None,
                "high": c3["low"],
                "low": c1["high"],
                "type": "bullish",
                "filled": False
            })
        
        # Bearish FVG: candle 3 high < candle 1 low
        elif c3["high"] < c1["low"]:
            fvgs.append({
                "startIndex": i - 1,
                "endIndex": None,
                "high": c1["low"],
                "low": c3["high"],
                "type": "bearish",
                "filled": False
            })
    
    # Check which FVGs have been filled
    for fvg in fvgs:
        for i in range(fvg["startIndex"] + 2, len(candles)):
            candle = candles[i]
            if fvg["type"] == "bullish" and candle["low"] <= fvg["low"]:
                fvg["filled"] = True
                fvg["endIndex"] = i
                break
            elif fvg["type"] == "bearish" and candle["high"] >= fvg["high"]:
                fvg["filled"] = True
                fvg["endIndex"] = i
                break
    
    return fvgs[:20]  # Limit to most recent 20


def calculate_key_levels(swing_points: list) -> list:
    """Calculate key price levels from swing point clusters."""
    if not swing_points:
        return []
    
    # Group nearby swing points as potential levels
    levels = []
    threshold_pct = 0.002  # 0.2% price threshold
    
    for swing in swing_points:
        price = swing["price"]
        found_cluster = False
        
        for level in levels:
            if abs(level["price"] - price) / price < threshold_pct:
                level["touches"] += 1
                found_cluster = True
                break
        
        if not found_cluster:
            levels.append({
                "price": price,
                "touches": 1,
                "label": f"Level @ {price:.2f}"
            })
    
    # Return levels with multiple touches
    return [l for l in levels if l["touches"] >= 2]
