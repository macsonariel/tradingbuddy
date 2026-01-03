"""
Dummy Market Analysis Functions
Modular functions for generating mock market analysis data
Ready to be replaced with real analysis algorithms
"""

from typing import List, Dict, Tuple
import random
from datetime import datetime, timedelta


def generate_dummy_ohlcv(symbol: str, periods: int = 100, timeframe: str = "1h") -> List[Dict]:
    """
    Generate dummy OHLCV data for a symbol with realistic current prices
    
    Args:
        symbol: Trading symbol
        periods: Number of candles to generate
        timeframe: Chart timeframe (1m, 5m, 15m, 1h, 4h, 1d) - affects timestamp intervals
    
    Returns:
        List of OHLCV dictionaries
    """
    # Updated base prices (more realistic current market prices as of 2024-2025)
    base_prices = {
        "XAUUSD": 2650.0,  # Updated from 2000 to more current gold price
        "EURUSD": 1.0850,
        "GBPUSD": 1.2650,
        "USDJPY": 148.00,
        "BTCUSDT": 62000.0,
        "BTCUSD": 62000.0  # Bitcoin in USD
    }
    
    base_price = base_prices.get(symbol, 100.0)
    ohlcv_data = []
    current_price = base_price
    
    # Calculate time delta based on timeframe
    timeframe_deltas = {
        "1m": timedelta(minutes=1),
        "5m": timedelta(minutes=5),
        "15m": timedelta(minutes=15),
        "1h": timedelta(hours=1),
        "4h": timedelta(hours=4),
        "1d": timedelta(days=1),
        "1w": timedelta(weeks=1),
        "1M": timedelta(days=30),
        "3M": timedelta(days=90)
    }
    time_delta = timeframe_deltas.get(timeframe, timedelta(hours=1))
    
    # Start from current time and go backwards
    now = datetime.now()
    
    for i in range(periods):
        # Generate realistic price movement (smaller movements for shorter timeframes)
        volatility_multiplier = {
            "1m": 0.001,   # 0.1% max movement per minute
            "5m": 0.002,   # 0.2% max movement per 5 minutes
            "15m": 0.003, # 0.3% max movement per 15 minutes
            "1h": 0.005,  # 0.5% max movement per hour
            "4h": 0.01,   # 1% max movement per 4 hours
            "1d": 0.02,   # 2% max movement per day
            "1w": 0.05,   # 5% max movement per week
            "1M": 0.10,   # 10% max movement per month
            "3M": 0.20    # 20% max movement per quarter
        }.get(timeframe, 0.005)
        
        change = random.uniform(-volatility_multiplier, volatility_multiplier) * base_price
        open_price = current_price
        high_price = open_price + abs(random.uniform(0, volatility_multiplier * 0.5) * base_price)
        low_price = open_price - abs(random.uniform(0, volatility_multiplier * 0.5) * base_price)
        close_price = open_price + change
        volume = random.uniform(1000, 10000)
        
        # Ensure high >= close >= low and high >= open >= low
        high_price = max(high_price, open_price, close_price)
        low_price = min(low_price, open_price, close_price)
        
        # Calculate timestamp: go backwards from now
        candle_time = now - (time_delta * (periods - i - 1))
        
        ohlcv_data.append({
            "timestamp": candle_time.isoformat(),
            "open": round(open_price, 2),
            "high": round(high_price, 2),
            "low": round(low_price, 2),
            "close": round(close_price, 2),
            "volume": round(volume, 2)
        })
        
        current_price = close_price
    
    # Sort by timestamp to ensure chronological order (oldest to newest)
    ohlcv_data.sort(key=lambda x: x["timestamp"])
    
    return ohlcv_data


def detect_market_structure(ohlcv_data: List[Dict]) -> Dict:
    """
    Detect Break of Structure (BOS) and Change of Character (CHOCH) points
    
    Args:
        ohlcv_data: List of OHLCV dictionaries
    
    Returns:
        Dictionary with BOS and CHOCH points
    """
    if len(ohlcv_data) < 20:
        return {"bos": [], "choch": []}
    
    bos_points = []
    choch_points = []
    
    # Simple BOS detection: price breaks previous swing high/low
    swing_highs = []
    swing_lows = []
    
    for i in range(2, len(ohlcv_data) - 2):
        # Detect swing highs
        if (ohlcv_data[i]["high"] > ohlcv_data[i-1]["high"] and 
            ohlcv_data[i]["high"] > ohlcv_data[i-2]["high"] and
            ohlcv_data[i]["high"] > ohlcv_data[i+1]["high"] and
            ohlcv_data[i]["high"] > ohlcv_data[i+2]["high"]):
            swing_highs.append(ohlcv_data[i]["high"])
        
        # Detect swing lows
        if (ohlcv_data[i]["low"] < ohlcv_data[i-1]["low"] and 
            ohlcv_data[i]["low"] < ohlcv_data[i-2]["low"] and
            ohlcv_data[i]["low"] < ohlcv_data[i+1]["low"] and
            ohlcv_data[i]["low"] < ohlcv_data[i+2]["low"]):
            swing_lows.append(ohlcv_data[i]["low"])
    
    # BOS: price breaks above previous swing high or below previous swing low
    if swing_highs and len(ohlcv_data) > 0:
        last_swing_high = max(swing_highs[-3:]) if len(swing_highs) >= 3 else max(swing_highs)
        if ohlcv_data[-1]["close"] > last_swing_high:
            bos_points.append(round(last_swing_high, 2))
    
    if swing_lows and len(ohlcv_data) > 0:
        last_swing_low = min(swing_lows[-3:]) if len(swing_lows) >= 3 else min(swing_lows)
        if ohlcv_data[-1]["close"] < last_swing_low:
            bos_points.append(round(last_swing_low, 2))
    
    # CHOCH: trend reversal points (simplified)
    if len(ohlcv_data) >= 10:
        recent_trend = "up" if ohlcv_data[-1]["close"] > ohlcv_data[-10]["close"] else "down"
        prev_trend = "up" if ohlcv_data[-10]["close"] > ohlcv_data[-20]["close"] else "down"
        
        if recent_trend != prev_trend:
            choch_points.append(round(ohlcv_data[-10]["close"], 2))
    
    # Add some dummy points for demonstration
    if not bos_points:
        mid_price = (ohlcv_data[-1]["high"] + ohlcv_data[-1]["low"]) / 2
        bos_points = [round(mid_price + 5, 2), round(mid_price + 10, 2)]
    
    if not choch_points:
        mid_price = (ohlcv_data[-1]["high"] + ohlcv_data[-1]["low"]) / 2
        choch_points = [round(mid_price - 5, 2)]
    
    return {
        "bos": bos_points[:3],  # Limit to 3 points
        "choch": choch_points[:2]  # Limit to 2 points
    }


def detect_supply_zones(ohlcv_data: List[Dict]) -> List[Dict]:
    """
    Detect supply zones (resistance areas)
    
    Args:
        ohlcv_data: List of OHLCV dictionaries
    
    Returns:
        List of supply zone dictionaries with 'from' and 'to' prices
    """
    if len(ohlcv_data) < 10:
        return []
    
    supply_zones = []
    
    # Find areas where price rejected (high wicks, multiple touches)
    rejection_candles = []
    for i in range(len(ohlcv_data) - 10, len(ohlcv_data)):
        candle = ohlcv_data[i]
        # High rejection: upper wick is significant
        upper_wick = candle["high"] - max(candle["open"], candle["close"])
        body = abs(candle["close"] - candle["open"])
        if upper_wick > body * 1.5:
            rejection_candles.append(candle["high"])
    
    # Group nearby rejection levels into zones
    if rejection_candles:
        rejection_candles.sort()
        current_zone_start = rejection_candles[0]
        current_zone_end = rejection_candles[0]
        
        for price in rejection_candles[1:]:
            if price - current_zone_end < (current_zone_end * 0.01):  # Within 1%
                current_zone_end = price
            else:
                supply_zones.append({
                    "from": round(current_zone_start - (current_zone_start * 0.002), 2),
                    "to": round(current_zone_end + (current_zone_end * 0.002), 2)
                })
                current_zone_start = price
                current_zone_end = price
        
        # Add last zone
        supply_zones.append({
            "from": round(current_zone_start - (current_zone_start * 0.002), 2),
            "to": round(current_zone_end + (current_zone_end * 0.002), 2)
        })
    
    # If no zones detected, create dummy zones
    if not supply_zones:
        current_price = ohlcv_data[-1]["close"]
        supply_zones = [
            {"from": round(current_price * 1.01, 2), "to": round(current_price * 1.015, 2)},
            {"from": round(current_price * 1.02, 2), "to": round(current_price * 1.025, 2)}
        ]
    
    return supply_zones[:3]  # Limit to 3 zones


def detect_demand_zones(ohlcv_data: List[Dict]) -> List[Dict]:
    """
    Detect demand zones (support areas)
    
    Args:
        ohlcv_data: List of OHLCV dictionaries
    
    Returns:
        List of demand zone dictionaries with 'from' and 'to' prices
    """
    if len(ohlcv_data) < 10:
        return []
    
    demand_zones = []
    
    # Find areas where price bounced (lower wicks, multiple touches)
    bounce_candles = []
    for i in range(len(ohlcv_data) - 10, len(ohlcv_data)):
        candle = ohlcv_data[i]
        # Lower rejection: lower wick is significant
        lower_wick = min(candle["open"], candle["close"]) - candle["low"]
        body = abs(candle["close"] - candle["open"])
        if lower_wick > body * 1.5:
            bounce_candles.append(candle["low"])
    
    # Group nearby bounce levels into zones
    if bounce_candles:
        bounce_candles.sort()
        current_zone_start = bounce_candles[0]
        current_zone_end = bounce_candles[0]
        
        for price in bounce_candles[1:]:
            if price - current_zone_end < (current_zone_end * 0.01):  # Within 1%
                current_zone_end = price
            else:
                demand_zones.append({
                    "from": round(current_zone_start - (current_zone_start * 0.002), 2),
                    "to": round(current_zone_end + (current_zone_end * 0.002), 2)
                })
                current_zone_start = price
                current_zone_end = price
        
        # Add last zone
        demand_zones.append({
            "from": round(current_zone_start - (current_zone_start * 0.002), 2),
            "to": round(current_zone_end + (current_zone_end * 0.002), 2)
        })
    
    # If no zones detected, create dummy zones
    if not demand_zones:
        current_price = ohlcv_data[-1]["close"]
        demand_zones = [
            {"from": round(current_price * 0.98, 2), "to": round(current_price * 0.985, 2)},
            {"from": round(current_price * 0.975, 2), "to": round(current_price * 0.98, 2)}
        ]
    
    return demand_zones[:3]  # Limit to 3 zones


def detect_fair_value_gaps(ohlcv_data: List[Dict]) -> List[Dict]:
    """
    Detect Fair Value Gaps (FVG) / Imbalances
    
    Args:
        ohlcv_data: List of OHLCV dictionaries
    
    Returns:
        List of FVG dictionaries with 'from' and 'to' prices
    """
    if len(ohlcv_data) < 3:
        return []
    
    fvg_zones = []
    
    # FVG: gap between candle bodies (not wicks)
    for i in range(1, len(ohlcv_data) - 1):
        prev_candle = ohlcv_data[i-1]
        current_candle = ohlcv_data[i]
        next_candle = ohlcv_data[i+1]
        
        # Bullish FVG: gap up
        prev_high = max(prev_candle["open"], prev_candle["close"])
        next_low = min(next_candle["open"], next_candle["close"])
        current_low = min(current_candle["open"], current_candle["close"])
        current_high = max(current_candle["open"], current_candle["close"])
        
        if next_low > prev_high:
            fvg_zones.append({
                "from": round(prev_high, 2),
                "to": round(next_low, 2)
            })
        
        # Bearish FVG: gap down
        if next_high < prev_low:
            fvg_zones.append({
                "from": round(next_high, 2),
                "to": round(prev_low, 2)
            })
    
    # If no FVG detected, create dummy FVG
    if not fvg_zones:
        current_price = ohlcv_data[-1]["close"]
        fvg_zones = [
            {"from": round(current_price * 0.995, 2), "to": round(current_price * 1.005, 2)}
        ]
    
    return fvg_zones[:2]  # Limit to 2 FVGs


def determine_market_phase(ohlcv_data: List[Dict], market_structure: Dict) -> str:
    """
    Determine current market phase (accumulation, markup, distribution, markdown)
    
    Args:
        ohlcv_data: List of OHLCV dictionaries
        market_structure: Dictionary with BOS/CHOCH points
    
    Returns:
        Market phase string
    """
    if len(ohlcv_data) < 20:
        return "accumulation"
    
    # Simple phase detection based on price action
    recent_prices = [candle["close"] for candle in ohlcv_data[-20:]]
    price_range = max(recent_prices) - min(recent_prices)
    current_price = ohlcv_data[-1]["close"]
    avg_price = sum(recent_prices) / len(recent_prices)
    
    # Accumulation: price consolidating near lows
    if current_price < avg_price and price_range < (avg_price * 0.02):
        return "accumulation"
    
    # Markup: strong upward movement
    if current_price > avg_price * 1.01:
        return "markup"
    
    # Distribution: price consolidating near highs
    if current_price > avg_price and price_range < (avg_price * 0.02):
        return "distribution"
    
    # Markdown: strong downward movement
    if current_price < avg_price * 0.99:
        return "markdown"
    
    return "accumulation"


def determine_trend(ohlcv_data: List[Dict]) -> str:
    """
    Determine current trend direction
    
    Args:
        ohlcv_data: List of OHLCV dictionaries
    
    Returns:
        Trend string: "bullish", "bearish", or "neutral"
    """
    if len(ohlcv_data) < 10:
        return "neutral"
    
    # Compare recent price to earlier price
    recent_price = ohlcv_data[-1]["close"]
    earlier_price = ohlcv_data[-10]["close"]
    
    change_percent = ((recent_price - earlier_price) / earlier_price) * 100
    
    if change_percent > 0.5:
        return "bullish"
    elif change_percent < -0.5:
        return "bearish"
    else:
        return "neutral"

