# Spike Detection (Volume + Price Momentum)

## Overview

The Universal Market Analyzer includes **comprehensive spike detection** that combines both volume analysis and price momentum to identify explosive market moves. Spike detection catches:

- 🚀 **High-Conviction Breakouts** - Volume + momentum confirming breakout validity
- 💥 **Powerful Reversals** - Volume surge with directional price momentum
- ⚡ **Institutional Activity** - Large volume with strong price action
- 📈 **Explosive Moves** - Both volume and momentum aligned

## How It Works

### Dual-Factor Analysis

The analyzer uses **two complementary factors** to identify true market spikes:

**1. Volume Factor (50 points)**
- Compares current volume vs average volume over lookback period
- Volume Ratio = Current Volume / Average Volume
- Detects institutional activity and smart money flows

**2. Price Momentum Factor (50 points)**
- Measures price change strength relative to ATR (volatility)
- Analyzes candle characteristics (body size, conviction)
- Detects explosive directional moves

**Combined Approach Benefits:**
- **Volume alone** can spike without price action (whale accumulation/distribution)
- **Price alone** can move without volume (low liquidity, stop hunting)
- **Both together** = high-conviction explosive moves worth trading
- Filters out false breakouts and low-conviction setups

### Dynamic Lookback Windows

The analyzer uses **timeframe-appropriate lookback windows** to calculate average volume baselines:

| Timeframe | Lookback Candles | Time Coverage | Use Case |
|-----------|------------------|---------------|----------|
| **1m** | 15 candles | Last 15 minutes | Scalping momentum |
| **5m** | 12 candles | Last 1 hour | Intraday breakouts |
| **15m** | 8 candles | Last 2 hours | Session momentum |
| **30m** | 6 candles | Last 3 hours | Swing entries |
| **1h** | 10 candles | Last 10 hours | Day trading momentum |
| **4h** | 6 candles | Last day | Position entries |
| **1d** | 5 candles | Last week | Swing/position trading |
| **1w** | 4 candles | Last month | Long-term trends |

### Detection Criteria

A spike is detected by combining volume and price momentum factors:

#### 1. Volume Factor (50 points max)

**Volume Ratio Analysis:**
- Current volume vs average volume over lookback period
- Ratio = Current Volume / Average Volume

**Scoring:**
- Ratio ≥ 3.0x: 50 points (extreme volume - institutional)
- Ratio ≥ 2.5x: 45 points (very high volume)
- Ratio ≥ 2.0x: 40 points (high volume)
- Ratio ≥ 1.5x: 30 points (elevated volume)
- Ratio 1.0-1.5x: Scaled linearly (15-30 points)
- Ratio < 1.0x: Scaled linearly (0-15 points)

#### 2. Price Momentum Factor (50 points max)

**Combines Multiple Sub-Factors:**

A. **Price Change Strength (25 points)**
- Absolute price movement over lookback period
- Normalized by ATR (Average True Range)
- Large moves relative to volatility score higher

B. **Candle Conviction (15 points)**
- Body-to-wick ratio of recent candles
- High ratio = clean directional moves
- Low ratio = indecision

C. **Directional Consistency (10 points)**
- Percentage of candles moving in spike direction
- High percentage = consistent momentum
- Low percentage = choppy/indecisive

### Spike Strength Formula

```
Total Strength = Volume Factor (50) + Price Momentum Factor (50)

Where:
  Volume Factor = f(volume_ratio)

  Price Momentum = Price Change (25) +
                   Candle Conviction (15) +
                   Directional Consistency (10)

Strength Range: 0-100
```

### Detection Threshold

A spike is **flagged as significant** when **ALL** conditions are met:

1. **Volume Ratio ≥ 1.5x** (elevated volume or higher)
2. **Total Strength ≥ 60/100** (strong combined signal)
3. **Absolute Price Change ≥ 0.5%** (meaningful price movement)

This ensures we only detect moves with:
- ✅ Above-average volume (institutional interest)
- ✅ Strong price momentum (directional conviction)
- ✅ Meaningful magnitude (worth trading)

## API Response

Each timeframe includes comprehensive spike metrics:

```json
{
  "timeframes": {
    "1h": {
      // ... other metrics ...

      "spike_direction": "Bullish",
      "spike_strength": 78.0,
      "spike_detected": true,

      // Volume component
      "volume_ratio": 2.8,
      "volume_score": 45.0,
      "current_volume": 15000000,
      "avg_volume": 5357143,

      // Price momentum component
      "momentum_score": 33.0,
      "price_change_pct": 1.8,
      "candle_conviction": 0.75,
      "directional_consistency": 0.80,

      "spike_candles_analyzed": 10
    }
  }
}
```

## Dashboard Display

When a spike is detected, a pulsing alert appears:

```
┌─────────────────────────────────────┐
│ 🚀 Bullish Spike                    │
│    Strength: 78/100                 │
│    Volume: 2.8x | Momentum: +1.8%   │
└─────────────────────────────────────┘
```

### Visual Indicators

- **Bullish Spike**: Green gradient background with 🚀 icon
- **Bearish Spike**: Red gradient background with 💥 icon
- **Dual Metrics**: Shows both volume ratio and price change
- **Strength Bar**: Visual bar showing combined strength
- **Pulsing Animation**: Subtle pulse to draw attention
- **Auto-hide**: Only shows when spike detected

## Trading Use Cases

### 1. High-Conviction Breakout

**Scenario**: Price breaks resistance with volume AND momentum

```
MACRO: Neutral 50/100
MICRO: Bullish 60/100
SPIKE: Bullish 82/100 ✅
  ↳ Volume: 2.5x (45pts) + Momentum: +2.1% (37pts)

Action: STRONG breakout confirmed - enter long
Reasoning: Volume + momentum = institutional participation with conviction
```

### 2. Explosive Reversal

**Scenario**: Market suddenly shifts with extreme volume and momentum

```
MACRO: Bearish 70/100
MICRO: Bullish 55/100
SPIKE: Bullish 88/100 ✅
  ↳ Volume: 3.2x (50pts) + Momentum: +1.9% (38pts)

Action: Powerful trend reversal - high conviction entry
Reasoning: Extreme volume + strong momentum = smart money entering aggressively
```

### 3. Trend Acceleration

**Scenario**: Strong trend with volume and momentum confirmation

```
MACRO: Bullish 75/100
MICRO: Bullish 70/100
SPIKE: Bullish 76/100 ✅
  ↳ Volume: 2.0x (40pts) + Momentum: +1.5% (36pts)

Action: Trend continuation - add to position
Reasoning: Both volume and momentum confirm trend strength
```

### 4. False Breakout Filter - Scenario A

**Scenario**: Breakout with volume but NO momentum

```
MACRO: Bearish 60/100
MICRO: Bullish 45/100
SPIKE: Not Detected ❌
  ↳ Volume: 2.2x (42pts) + Momentum: +0.3% (18pts) = 60pts
  ↳ FAIL: Price change < 0.5%

Action: Avoid breakout - no price conviction despite volume
Reasoning: Volume spike without momentum = accumulation/distribution, not breakout
```

### 5. False Breakout Filter - Scenario B

**Scenario**: Breakout with momentum but NO volume

```
MACRO: Bullish 55/100
MICRO: Bullish 60/100
SPIKE: Not Detected ❌
  ↳ Volume: 0.9x (13pts) + Momentum: +1.2% (35pts) = 48pts
  ↳ FAIL: Volume ratio < 1.5x

Action: Avoid breakout - low volume move likely to fail
Reasoning: Price movement without volume = retail-driven, lacks institutional backing
```

## Example Scenarios

### Scenario 1: Perfect Spike (TRADE THIS)

```json
{
  "spike_direction": "Bullish",
  "spike_strength": 88.0,
  "spike_detected": true,

  "volume_ratio": 3.2,
  "volume_score": 50.0,
  "current_volume": 25000000,
  "avg_volume": 7812500,

  "momentum_score": 38.0,
  "price_change_pct": 2.1,
  "candle_conviction": 0.85,
  "directional_consistency": 0.90
}
```

**Interpretation**:
- ✅ 3.2x average volume (extreme institutional activity)
- ✅ 2.1% price movement (strong momentum)
- ✅ 85% candle conviction (clean directional bodies)
- ✅ 90% directional consistency (aligned candles)
- **Result**: 88/100 strength = EXTREMELY HIGH CONVICTION

**Action**: Aggressive entry - all factors aligned

---

### Scenario 2: High Volume, Weak Momentum (AVOID)

```json
{
  "spike_direction": "Neutral",
  "spike_strength": 58.0,
  "spike_detected": false,

  "volume_ratio": 2.5,
  "volume_score": 45.0,
  "current_volume": 20000000,
  "avg_volume": 8000000,

  "momentum_score": 13.0,
  "price_change_pct": 0.3,
  "candle_conviction": 0.40,
  "directional_consistency": 0.45
}
```

**Interpretation**:
- ✅ 2.5x volume (strong institutional activity)
- ❌ 0.3% price movement (weak momentum)
- ❌ 40% candle conviction (indecisive candles)
- ❌ 45% consistency (choppy)
- **Result**: 58/100 strength but FAILED (price change < 0.5%)

**Action**: Avoid - likely accumulation/distribution, not breakout

---

### Scenario 3: Strong Momentum, Low Volume (AVOID)

```json
{
  "spike_direction": "Bullish",
  "spike_strength": 53.0,
  "spike_detected": false,

  "volume_ratio": 0.8,
  "volume_score": 12.0,
  "current_volume": 4000000,
  "avg_volume": 5000000,

  "momentum_score": 41.0,
  "price_change_pct": 1.5,
  "candle_conviction": 0.78,
  "directional_consistency": 0.85
}
```

**Interpretation**:
- ❌ 0.8x volume (below average - retail driven)
- ✅ 1.5% price movement (strong momentum)
- ✅ 78% candle conviction (clean bodies)
- ✅ 85% consistency (aligned candles)
- **Result**: 53/100 strength but FAILED (volume ratio < 1.5x)

**Action**: Avoid - retail-driven move, likely to reverse

---

### Scenario 4: Balanced Weak Spike (NO TRADE)

```json
{
  "spike_direction": "Neutral",
  "spike_strength": 32.0,
  "spike_detected": false,

  "volume_ratio": 1.1,
  "volume_score": 16.5,
  "current_volume": 5500000,
  "avg_volume": 5000000,

  "momentum_score": 15.5,
  "price_change_pct": 0.4,
  "candle_conviction": 0.45,
  "directional_consistency": 0.50
}
```

**Interpretation**:
- ❌ 1.1x volume (barely above average)
- ❌ 0.4% price movement (weak momentum)
- ❌ 45% candle conviction (indecisive)
- ❌ 50% consistency (choppy)
- **Result**: 32/100 strength = VERY WEAK

**Action**: Stay out - choppy, low-conviction environment

## Integration with Dual Perspective

Spike detection adds a **third dimension** to your analysis:

| Perspective | Timeframe | Purpose |
|-------------|-----------|---------|
| **MACRO** | Weeks/months | Overall market direction |
| **MICRO** | Hours/days | Current session activity |
| **SPIKE** | Latest 5-15 candles | Explosive institutional moves |

### Example: Perfect Entry Setup

```
Symbol: BTCUSDT
Timeframe: 1h

📈 MACRO (1 week): Bullish 75/100
   → Overall uptrend established

⚡ MICRO (24 hours): Bearish 55/100
   → Pullback in uptrend

🚀 SPIKE: Bullish 85/100 DETECTED
   ├─ Volume: 2.8x average (47pts)
   ├─ Momentum: +1.7% price move (38pts)
   └─ Institutions aggressively buying the pullback

INTERPRETATION:
Uptrend (macro) + pullback (micro) + explosive buying spike
= PERFECT LONG ENTRY

TRADE SETUP:
- Direction: LONG
- Entry: Current price
- Stop: Below pullback low
- Target: Previous high
- Confidence: EXTREMELY HIGH (all 3 perspectives aligned)

REASONING:
✅ Macro uptrend intact
✅ Pullback providing entry
✅ Volume + momentum confirming smart money accumulation
✅ High probability the pullback is ending
```

## Code Implementation

### Backend (Python)

```python
# Spike detection is automatically computed for each timeframe
from backend.chart.analyzer.universal_market_analyzer import UniversalMarketAnalyzer

analyzer = UniversalMarketAnalyzer()
analysis = analyzer.analyze(
    chart_data_by_timeframe=chart_data,
    current_timeframe='1h',
    symbol='BTCUSDT'
)

# Access spike data
current_tf = analysis.get_current_timeframe()
if current_tf.spike_detected:
    print(f"🚀 {current_tf.spike_direction} spike detected!")
    print(f"Strength: {current_tf.spike_strength}/100")
    print(f"  Volume: {current_tf.volume_ratio:.1f}x ({current_tf.volume_score}pts)")
    print(f"  Momentum: {current_tf.price_change_pct:+.1f}% ({current_tf.momentum_score}pts)")
```

### Frontend (JavaScript)

```javascript
// Display spike alert
const currentTf = data.timeframes[data.current_timeframe];

if (currentTf.spike_detected) {
    const direction = currentTf.spike_direction;
    const strength = currentTf.spike_strength;
    const volumeRatio = currentTf.volume_ratio;
    const priceChange = currentTf.price_change_pct;

    // Show pulsing alert with both metrics
    showSpikeAlert(direction, strength, volumeRatio, priceChange);
}
```

## Customization

### Adjust Detection Thresholds

In [universal_market_analyzer.py](universal_market_analyzer.py):

```python
# Default thresholds
VOLUME_THRESHOLD = 1.5      # Volume must be 1.5x average or higher
STRENGTH_THRESHOLD = 60     # Combined strength must be 60/100 or higher
PRICE_CHANGE_THRESHOLD = 0.5  # Price must move at least 0.5%

detected = (volume_ratio >= VOLUME_THRESHOLD and
            strength >= STRENGTH_THRESHOLD and
            abs(price_change_pct) >= PRICE_CHANGE_THRESHOLD)

# More sensitive (catch more spikes):
VOLUME_THRESHOLD = 1.3
STRENGTH_THRESHOLD = 55
PRICE_CHANGE_THRESHOLD = 0.3

# Less sensitive (only strongest spikes):
VOLUME_THRESHOLD = 2.0
STRENGTH_THRESHOLD = 70
PRICE_CHANGE_THRESHOLD = 1.0
```

### Adjust Component Weights

```python
# Default: 50/50 split between volume and momentum
VOLUME_WEIGHT = 50
MOMENTUM_WEIGHT = 50

# Volume-focused (60/40):
VOLUME_WEIGHT = 60
MOMENTUM_WEIGHT = 40

# Momentum-focused (40/60):
VOLUME_WEIGHT = 40
MOMENTUM_WEIGHT = 60
```

### Adjust Lookback Windows

```python
spike_lookback_map = {
    '1h': 10,   # Default: last 10 candles
    # Change to:
    '1h': 15,   # Last 15 candles for more data
}
```

## Benefits

### 1. Dual Confirmation
- **Volume** confirms institutional participation
- **Momentum** confirms directional conviction
- **Both together** = highest probability setups

### 2. Filter False Breakouts
- **High volume, low momentum** = accumulation/distribution (not breakout)
- **High momentum, low volume** = retail pump (likely to fail)
- **Both high** = genuine explosive move (trade this!)

### 3. Detect Smart Money
- Large volume = institutions entering/exiting
- Strong momentum = directional conviction
- Combined = smart money moving aggressively

### 4. Quantified Conviction
- Total strength score (0-100)
- Individual component scores (volume, momentum)
- Clear thresholds for trading decisions

### 5. Context-Aware
- Timeframe-appropriate lookback windows
- ATR-normalized price movements
- Relative volume (not absolute)

## Limitations

### 1. Reactive, Not Predictive
- Analyzes **recent candles** (already happened)
- Detects spikes as they occur, not before
- Use for confirmation, not prediction

### 2. Market Context Matters
- News events cause spikes (not always sustainable)
- Time of day affects volume (market open vs close)
- Exchange-specific volume (doesn't represent total market)

### 3. Timeframe Dependent
- Thresholds need adjustment per timeframe
- What's "explosive" on 1m may not matter on 1d
- Compare within same timeframe only

### 4. Not All Spikes Are Tradable
- **Counter-trend spikes** = risky (check macro)
- **End-of-move spikes** = exhaustion (reversal coming)
- **News-driven spikes** = volatility (not trend)

## Best Practices

### ✅ DO

1. **Use All Three Perspectives**
   - Check MACRO trend (overall direction)
   - Check MICRO trend (current session)
   - Use SPIKE for entry timing
   - Best trades = all three aligned

2. **Focus on High-Strength Spikes**
   - Strength ≥ 80: Extremely high conviction (aggressive entry)
   - Strength 70-79: High conviction (standard entry)
   - Strength 60-69: Moderate conviction (smaller position)
   - Strength < 60: Wait for better setup

3. **Verify Both Components**
   - Volume score ≥ 40: Strong institutional activity
   - Momentum score ≥ 30: Strong directional conviction
   - Both high = highest probability trades

4. **Consider Market Context**
   - Time of day (higher volume at open/close)
   - News events (spikes may not be sustainable)
   - Key levels (spikes at support/resistance = significant)
   - Trend direction (with-trend spikes > counter-trend)

5. **Watch for Divergence**
   - Price new high + volume declining = exhaustion
   - Price consolidation + volume spiking = accumulation
   - Use spikes to confirm or reject price action

### ❌ DON'T

1. **Trade Spikes in Isolation**
   - Always check macro/micro trends
   - Spike detection is confirmation, not standalone signal
   - Context is everything

2. **Chase Every Spike**
   - Not all spikes are tradable (counter-trend, exhaustion)
   - Wait for spikes aligned with macro trend
   - Better to miss a trade than force a bad one

3. **Ignore Component Breakdown**
   - High total strength can hide imbalance
   - Check if strength comes from volume, momentum, or both
   - Best setups have both components strong

4. **Over-leverage**
   - Even strong spikes can reverse
   - Use proper position sizing
   - Always use stop losses

5. **Ignore Timeframe**
   - 1m spike ≠ 1d spike in significance
   - Higher timeframe spikes = more reliable
   - Don't over-trade lower timeframe noise

## Related Documentation

- [Dual Perspective Analysis](DUAL_PERSPECTIVE_ANALYSIS.md) - Macro/Micro trends
- [Lookback Optimization](LOOKBACK_OPTIMIZATION.md) - Adaptive lookback periods
- [Weighted Confidence](WEIGHTED_CONFIDENCE.md) - HTF/LTF weighting

## Summary

Spike detection adds a crucial **third dimension** to market analysis by combining volume and price momentum:

### Three-Perspective Framework

| Perspective | Question Answered | Timeframe |
|-------------|------------------|-----------|
| **MACRO** | Where is the market going? | Weeks/months |
| **MICRO** | What's it doing now? | Hours/days |
| **SPIKE** | Is it moving explosively? | Latest 5-15 candles |

### Key Advantages

1. **Dual Confirmation**: Volume + Momentum (not just one factor)
2. **Filters False Signals**: Catches both volume and price conviction
3. **Quantified Strength**: 0-100 score with component breakdown
4. **Context-Aware**: Timeframe-appropriate lookbacks and thresholds

### Trading Philosophy

**Volume without momentum** = Accumulation/distribution (wait)
**Momentum without volume** = Retail pump (avoid)
**Volume + Momentum** = Explosive institutional move (TRADE!)

### Key Takeaway

Price tells you **what** is happening.
Volume tells you **who** cares.
Momentum tells you **how much** conviction.

**All three together = highest probability explosive moves worth trading.**

Use spike detection to:
- ✅ Confirm breakouts with institutional backing
- ✅ Identify explosive reversals with conviction
- ✅ Time entries with precision
- ✅ Filter out low-conviction setups
- ✅ Trade only when smart money is moving aggressively
