# Lookback Period Optimization

## Problem Identified

The Universal Market Analyzer was showing **low confidence on perfectly bullish/bearish markets** due to:

1. **Too many candles** being analyzed (default: 500)
2. **Only last 4 swings** used for trend direction (too narrow)
3. **Only most recent phase** used for trend strength (too volatile)

### Example Issue:
- Analyzing 500 candles on 1h timeframe = ~21 days of data
- Recent 4 swings might only represent last few hours
- Creates disconnect: "visually bullish" but "low confidence"

## Solutions Implemented

### 1. Adaptive Swing Lookback

**Before:** Always used last 4 swings regardless of total swings detected

**After:** Adaptive lookback based on data size
```python
if total_swings < 10:
    lookback = total_swings  # Use all swings
elif total_swings < 20:
    lookback = 8  # Medium-term view
else:
    lookback = 12  # Broader view for larger datasets
```

**Also added:** 20% conviction margin to prevent noise
- Must have 1.2x more bullish/bearish signals to declare trend
- Otherwise returns "Neutral"

### 2. Weighted Phase Strength

**Before:** Only used most recent phase confidence

**After:** Weighted average of recent phases
- Most recent phase: **50% weight**
- Previous 2-3 phases: **30% weight**
- Earlier phases: **20% weight**

This provides more **stable strength readings** that don't swing wildly on phase transitions.

### 3. Reduced API Default Lookback

**Before:** `periods: int = 500`

**After:** `periods: int = 150`

## Recommended Lookback Periods

| Timeframe | Recommended Candles | Time Coverage | Rationale |
|-----------|-------------------|---------------|-----------|
| **1m/5m** | 100-200 | 1-2 hours | Fast-moving, need recent data |
| **15m/30m** | 100-150 | 1-3 days | Intraday trends |
| **1h** | 100-200 | 4-8 days | Best balance for swing trading |
| **4h** | 100-150 | 16-25 days | Position trading context |
| **1d** | 50-100 | 2-3 months | Long-term trends |

### Why These Numbers?

**Too Few Candles:**
- Not enough swings/structure detected
- Higher variance in analysis
- Missing important levels

**Too Many Candles:**
- Recent trends diluted by old data
- Low confidence on current direction
- Analyzing ancient history instead of current market

**Sweet Spot (100-200):**
- Sufficient structure for reliable analysis
- Recent enough to reflect current market
- Balance between history and recency

## Impact on Analysis Quality

### Before (500 candles):
```
Candles: 500
Swings: 165
Trend Direction: Bearish (from last 4 swings)
Trend Strength: 47/100 (from 1 phase)
Visual: 8% down
Result: Mismatch - looking at 4 recent swings vs 21 days data
```

### After (150 candles):
```
Candles: 150
Swings: 50-80
Trend Direction: Bearish (from last 12 swings)
Trend Strength: 55/100 (weighted from 3-5 phases)
Visual: 3% down
Result: Better alignment - more swings analyzed, stable strength
```

## Files Modified

1. **universal_market_analyzer.py**
   - `_calculate_trend_direction()`: Adaptive swing lookback (lines 933-968)
   - `_calculate_trend_strength()`: Weighted phase averaging (lines 970-1005)

2. **indicators_api.py**
   - `UniversalMarketAnalysisRequest`: Reduced default from 500 to 150 (line 803)
   - Added lookback recommendations in docstring (lines 792-799)

## Usage Recommendations

### For API Calls:
```python
# Good - default is now optimized
analysis = await universal_market_analysis(
    symbol="BTCUSDT",
    current_timeframe="1h"
    # periods defaults to 150
)

# Better - customize for your timeframe
analysis = await universal_market_analysis(
    symbol="BTCUSDT",
    current_timeframe="15m",
    periods=120  # 1.5 days for 15m
)
```

### For Direct Analyzer Use:
```python
# Fetch appropriate amount of data
chart_data = fetch_ohlcv(
    symbol="BTCUSDT",
    timeframe="1h",
    lookback=150  # Recommended for 1h
)

analyzer = UniversalMarketAnalyzer()
analysis = analyzer.analyze(chart_data, "1h", "BTCUSDT")
```

## Testing

Run the lookback analysis test:
```bash
cd backend
python test_lookback_analysis.py
```

This demonstrates:
- How different lookback periods affect analysis
- Adaptive swing lookback in action
- Weighted phase strength calculation
- Optimal balance between history and recency
