# Dual-Perspective Market Analysis

## Overview

The Universal Market Analyzer now provides **dual-perspective analysis** for each timeframe, giving you both:

1. **MACRO Perspective**: Overall/Big Picture trend (longer lookback window)
2. **MICRO Perspective**: Session/Current activity (shorter lookback window)

This allows you to see both "where the market is going overall" AND "what it's doing right now."

## How It Works

### MACRO Lookback (Overall Direction)
**Purpose**: Shows the broader market context and overall trend direction

**Lookback Windows**:
- **1m**: 480 candles (~8 hours)
- **5m**: 288 candles (~24 hours / 1 full day)
- **15m**: 192 candles (~2 days)
- **30m**: 96 candles (~2 days)
- **1h**: 168 candles (~1 week)
- **4h**: 84 candles (~2 weeks)
- **1d**: 60 candles (~2 months)
- **1w**: 26 candles (~6 months)

**Use Case**: "Is the market in an uptrend or downtrend over the past week/month?"

### MICRO Lookback (Current Session)
**Purpose**: Shows recent price action and current session behavior

**Lookback Windows**:
- **1m**: 60 candles (last 1 hour)
- **5m**: 48 candles (last 4 hours)
- **15m**: 32 candles (last 8 hours / typical trading session)
- **30m**: 16 candles (last 8 hours)
- **1h**: 24 candles (last 24 hours / 1 day)
- **4h**: 6 candles (last 24 hours / 1 day)
- **1d**: 5 candles (last week / 5 trading days)
- **1w**: 4 candles (last month)

**Use Case**: "What is the market doing right now in today's session?"

## Example Scenarios

### Scenario 1: Pullback in Uptrend
```
MACRO (1 week lookback):
  Direction: Bullish
  Strength: 75/100

MICRO (24 hours lookback):
  Direction: Bearish
  Strength: 60/100

Interpretation: Overall uptrend, but experiencing a short-term pullback.
Trading Decision: Look for bullish continuation entries as pullback ends.
```

### Scenario 2: New Trend Emerging
```
MACRO (1 week lookback):
  Direction: Bearish
  Strength: 55/100

MICRO (24 hours lookback):
  Direction: Bullish
  Strength: 70/100

Interpretation: Overall downtrend weakening, strong bullish session today.
Trading Decision: Possible trend reversal - watch for confirmation.
```

### Scenario 3: Strong Trend Continuation
```
MACRO (1 week lookback):
  Direction: Bullish
  Strength: 80/100

MICRO (24 hours lookback):
  Direction: Bullish
  Strength: 75/100

Interpretation: Strong uptrend continues with bullish momentum.
Trading Decision: Trend-following entries, avoid counter-trend trades.
```

### Scenario 4: Consolidation
```
MACRO (1 week lookback):
  Direction: Neutral
  Strength: 45/100

MICRO (24 hours lookback):
  Direction: Neutral
  Strength: 40/100

Interpretation: Market is ranging with no clear direction.
Trading Decision: Range-bound strategies, wait for breakout.
```

## API Response Structure

Each timeframe now includes these additional fields:

```json
{
  "timeframes": {
    "1h": {
      "timeframe": "1h",

      // Default metrics (adaptive lookback)
      "trend_direction": "Bullish",
      "trend_strength": 75.0,
      "structure_quality": 68.0,

      // MACRO: Overall/Big Picture (168 candles = ~1 week)
      "macro_trend_direction": "Bullish",
      "macro_trend_strength": 80.0,
      "macro_structure_quality": 72.0,

      // MICRO: Session/Current (24 candles = ~1 day)
      "micro_trend_direction": "Bearish",
      "micro_trend_strength": 60.0,
      "micro_structure_quality": 55.0,

      // Other data...
      "swings_count": 45,
      "levels_count": 12,
      "events_count": 3
    }
  }
}
```

## Dashboard Display

The market analysis panel now shows both perspectives for the current timeframe:

```
📊 Current Timeframe (1h)

📈 OVERALL DIRECTION (Macro)
   Trend: Bullish
   Strength: 80/100

⚡ CURRENT SESSION (Micro)
   Trend: Bearish
   Strength: 60/100

Swings: 45 | Levels: 12 | Events: 3
```

This makes it immediately clear:
- **Overall Direction**: Market is bullish over the past week
- **Current Session**: Experiencing a bearish pullback today

## Trading Applications

### 1. Trend Following
- **Align with MACRO**: Take trades in the direction of the macro trend
- **Enter on MICRO**: Wait for micro pullbacks in macro direction
- **Example**: Macro bullish → wait for micro bearish pullback → enter long

### 2. Reversal Trading
- **Watch for Divergence**: Micro consistently opposing macro may signal reversal
- **Confirm with Strength**: Micro strength > 70 against weak macro (< 50)
- **Example**: Macro bearish (50) + Micro bullish (75) = possible reversal

### 3. Momentum Trading
- **Strong Alignment**: Both macro and micro in same direction
- **High Strength**: Both showing > 70 strength
- **Example**: Macro bullish (80) + Micro bullish (75) = strong momentum

### 4. Range Trading
- **Both Neutral**: Macro and micro both show neutral direction
- **Low Strength**: Both showing < 50 strength
- **Example**: Trade range boundaries, avoid directional bias

## Code Implementation

### Backend (Python)

The analyzer computes both perspectives automatically:

```python
from backend.chart.analyzer.universal_market_analyzer import UniversalMarketAnalyzer

analyzer = UniversalMarketAnalyzer()
analysis = analyzer.analyze(
    chart_data_by_timeframe=chart_data,
    current_timeframe='1h',
    symbol='BTCUSDT'
)

# Access macro perspective
macro_trend = analysis.timeframe_analyses['1h'].macro_trend_direction
macro_strength = analysis.timeframe_analyses['1h'].macro_trend_strength

# Access micro perspective
micro_trend = analysis.timeframe_analyses['1h'].micro_trend_direction
micro_strength = analysis.timeframe_analyses['1h'].micro_trend_strength
```

### Frontend (JavaScript)

Display both perspectives in the UI:

```javascript
const currentTf = data.timeframes[data.current_timeframe];

// Macro (Overall)
document.getElementById('macroTrend').textContent = currentTf.macro_trend_direction;
document.getElementById('macroStrength').textContent = `${currentTf.macro_trend_strength}/100`;

// Micro (Session)
document.getElementById('microTrend').textContent = currentTf.micro_trend_direction;
document.getElementById('microStrength').textContent = `${currentTf.micro_trend_strength}/100`;
```

## Customizing Lookback Windows

You can adjust the lookback windows in [universal_market_analyzer.py](universal_market_analyzer.py):

```python
# Lines 397-420
MACRO_CANDLE_LOOKBACK = {
    '1h': 168,  # Change to 240 for ~10 days instead of 1 week
    # ... other timeframes
}

MICRO_CANDLE_LOOKBACK = {
    '1h': 24,   # Change to 12 for ~12 hours instead of 1 day
    # ... other timeframes
}
```

## Benefits

### 1. Context + Precision
- **MACRO** provides context and overall direction
- **MICRO** provides precise current conditions
- Together, they paint a complete picture

### 2. Better Entry Timing
- Know the overall trend (macro)
- Enter on optimal short-term conditions (micro)
- Example: Buy pullbacks in uptrends

### 3. Risk Management
- Avoid counter-trend trades (opposing macro)
- Recognize when session moves against overall trend
- Adjust position size based on alignment

### 4. Clear Communication
- "Overall bullish, currently pulling back" is clearer than single metric
- Easy to explain to others
- Dashboard shows both at a glance

## Backward Compatibility

The analyzer maintains backward compatibility:

- **Default metrics** (trend_direction, trend_strength, structure_quality) still exist
- **HTF** timeframes default to MACRO perspective
- **Current TF and LTF** default to MICRO perspective
- Existing code continues to work without changes

## Related Documentation

- [Lookback Optimization](LOOKBACK_OPTIMIZATION.md) - Original lookback improvements
- [Weighted Confidence](WEIGHTED_CONFIDENCE.md) - HTF/LTF weighting system
- [Scanner Integration](FIXES_APPLIED.md) - Scanner integration fixes
