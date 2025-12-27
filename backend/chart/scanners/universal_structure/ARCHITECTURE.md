# Universal Structure Architecture

## Overview

This package implements a three-stage pipeline for market structure analysis:

```
Raw Candles → swing_scanner.py → Raw Swings (id, type, price, timestamp)
                      ↓
              swing_resolver.py → Labeled Swings + Structural Events (BOS/CHoCH)
                      ↓
             phase_analyzer.py → Market Phases
```

## Module Responsibilities

### 1. swing_scanner.py - Raw Swing Detection

**Purpose**: Scan candlestick data and identify swing points (highs/lows)

**Input**: 
- Chart data (OHLCV)
- Timeframe
- Sensitivity settings

**Output**: List of raw swing points (minimal data)
```python
[
    {
        "id": "1H_H_1703174400",
        "type": "high",  # or "low"
        "price": 42150.50,
        "timestamp": 1703174400
    },
    ...
]
```

**Key Functions**:
- `detect_swing_structure()` - Main detection function
- `detect_swings()` - Raw swing detection logic
- `filter_alternating_swings()` - Ensure highs/lows alternate

**Does NOT**:
- Label swing structures (moved to swing_resolver)
- Detect BOS/CHoCH
- Determine phases
- Maintain state between scans

---

### 2. swing_resolver.py - Structure Labeling & Event Detection

**Purpose**: 
1. Label swing points with market structure (HH, HL, LH, LL)
2. Detect structural breakouts (BOS) and changes (CHoCH)

**Input**: 
- Raw swings from swing_scanner.py (id, type, price, timestamp)
- Timeframe
- Chart data (for close confirmation)

**Output**: 
1. Swings with structure labels and protection status:
```python
[
    {
        "id": "1H_H_1703174400",
        "type": "high",
        "price": 42150.50,
        "timestamp": 1703174400,
        "structure": "HH",       # Added by swing_resolver
        "is_protected": False    # True if this is a protected swing
    },
    ...
]
```

**Protected Swing Rules**:
- A LOW becomes protected when a subsequent HH breaks the previous high
- A HIGH becomes protected when a subsequent LL breaks the previous low
- Only one low and one high can be protected at a time (most recent)
- Breaking a protected level triggers CHoCH instead of BOS

2. Structural events (rich objects):
```python
[
    {
        "id": "1H_BOS_bull_1703174400_1H_H_1703174400",
        "type": "BOS",  # or "CHoCH"
        "direction": "bullish",  # or "bearish"
        "tf": "1H",
        "timestamp": 1703174400,
        
        # Swing references (by ID, not index)
        "trigger_swing_id": "1H_H_1703174400",
        "broken_swing_id": "1H_H_1703170800",
        "level": 42100.00,  # Price level that was broken
        
        # Structure context
        "structure_context": {
            "from": "bullish",  # or "bearish", "range"
            "to": "bullish"     # or "bearish"
        },
        
        # Importance and confidence
        "importance": "major",  # or "minor"
        "confidence": 0.85,     # 0.0 to 1.0
        
        # Additional metadata
        "trigger_price": 42150.50,
        "broken_price": 42100.00,
        "label": "BOS↑"
    },
    ...
]
```

**Key Logic**:
- **Structure Labeling**:
  - Compare each high with previous high (HH/LH/EH)
  - Compare each low with previous low (HL/LL/EL)

- **BOS (Break of Structure)** - Continuation break:
  - Bullish BOS: New high > Previous high with structure HH (continuation in uptrend)
  - Bearish BOS: New low < Previous low with structure LL (continuation in downtrend)
  - BOS confirms trend continuation
  
- **CHoCH (Change of Character)** - Structure reversal:
  - Protected swing concept:
    - In bullish structure, the swing LOW becomes "protected" when HH forms
    - In bearish structure, the swing HIGH becomes "protected" when LL forms
  - Bullish CHoCH: Break of protected high after bearish structure (reversal to bullish)
  - Bearish CHoCH: Break of protected low after bullish structure (reversal to bearish)
  - Early reversal detection: HL + break of LH = bullish CHoCH

- **Confidence Scoring**:
  - Base confidence: 0.70
  - Close confirmation bonus: +0.15 (candle closes beyond level)
  - Strong structure bonus: +0.10 (2+ consecutive structure confirms)

- **Importance Classification**:
  - CHoCH events are always "major" (structure reversal)
  - BOS events are "major" if continuing strong structure (2+ consecutive)
  - Other BOS events are "minor"

**Key Functions**:
- `label_swing_structures()` - Label HH, HL, LH, LL
- `detect_structure_events()` - Detect BOS/CHoCH from labeled swings
- `classify_swings_internal_external()` - Classify based on HTF swing levels
- `get_htf_for_timeframe()` - Get the reference HTF for a timeframe
- `process_scan()` - Main processing function (labels + detects)

**Maintains**:
- Historical swing state per timeframe
- Event history with deduplication
- Event timestamps

**Does NOT**:
- Classify market phases
- Aggregate events over time
- Make trading decisions

---

### 2a. Internal/External Swing Classification

**Purpose**: Classify swing points as internal or external based on higher timeframe structure.

**Concept**:
- **External swings**: Align with HTF swing prices, define range boundaries
- **Internal swings**: Between HTF levels, inside the trading range

**HTF Reference Map**:
| LTF | HTF Reference |
|-----|---------------|
| 1m  | 30m           |
| 5m  | 1h            |
| 15m | 4h            |
| 30m | 4h            |
| 1h  | Daily         |
| 4h  | Weekly        |
| Daily | Monthly     |
| Weekly | 3-Month    |

**Matching Logic**:
Since HTF and LTF swing timestamps rarely align exactly, matching is done by **price proximity**:
1. Compare LTF swing price with HTF swing prices of the same type (high↔high, low↔low)
2. If within tolerance (default 0.5% or 1 ATR), classify as external
3. Otherwise classify as internal

**Output** (added to swing objects):
```python
{
    "id": "1H_L_1703174400",
    "type": "low",
    "price": 42000.00,
    "structure": "HL",
    "is_protected": False,
    "swing_class": "external",  # or "internal"
    "htf_level": 41995.50       # The matched HTF price (null for internal)
}
```

**Usage Example**:
```python
from backend.chart.scanners.universal_structure import (
    classify_swings_internal_external,
    get_htf_for_timeframe
)

# Get the HTF reference
htf = get_htf_for_timeframe("1h")  # Returns "1d"

# Classify swings (requires HTF swings to be provided)
swings = classify_swings_internal_external(
    swings=ltf_swings,
    htf_swings=daily_swings,
    timeframe="1h",
    price_tolerance_pct=0.5,  # 0.5% tolerance
    chart_data=chart_data     # Optional: for ATR-based tolerance
)
```

---

### 3. phase_analyzer.py - Market Phase Classification

**Purpose**: Aggregate structural events and classify market phases over time

**Input**: 
- Structural events from swing_resolver.py
- Analysis time window

**Output**: List of phase segments
```python
[
    {
        "segment_id": "1H_uptrend_1703174400",
        "phase": "uptrend",  # or "downtrend", "ranging", "transition"
        "tf": "1H",
        "start_timestamp": 1703174400,
        "end_timestamp": 1703260800,  # None if ongoing
        "confidence": 0.85,
        
        # Supporting metrics
        "bos_count": 5,
        "choch_count": 1,
        "bullish_events": 4,
        "bearish_events": 2,
        
        # Price metrics
        "highest_price": 42500.00,
        "lowest_price": 42000.00
    },
    ...
]
```

**Phase Classification Logic**:

1. **UPTREND**:
   - Bullish BOS dominance (bullish BOS > bearish BOS)
   - Higher highs forming (HH structure)
   - Low CHoCH count (no trend reversal)
   - Confidence: Based on ratio of bullish to total events

2. **DOWNTREND**:
   - Bearish BOS dominance (bearish BOS > bullish BOS)
   - Lower lows forming (LL structure)
   - Low CHoCH count (no trend reversal)
   - Confidence: Based on ratio of bearish to total events

3. **RANGING**:
   - Mixed BOS signals (balanced bullish/bearish)
   - CHoCH events present (multiple reversals)
   - Equal highs and lows (HL and LH structures)
   - Price oscillating within range
   - Confidence: Based on balance and CHoCH frequency

4. **TRANSITION**:
   - Phase is actively changing
   - CHoCH just occurred
   - Event ratio shifting
   - Lower confidence period

**Key Functions**:
- `analyze_events()` - Main analysis function
- `_classify_phase()` - Determine phase from event patterns
- `_calculate_confidence()` - Compute phase confidence
- `_detect_phase_transition()` - Identify phase changes
- `get_current_phase()` - Get active phase for timeframe

**Maintains**:
- Phase history per timeframe
- Transition tracking
- Confidence metrics

---

## Data Flow Example

```python
# 1. Scan for raw swings
from backend.chart.scanners.universal_structure.swing_scanner import detect_swing_structure

chart_data = {...}  # OHLCV data
raw_swings = detect_swing_structure(chart_data, timeframe="1h")
# Output: [{"id": "1H_H_1703174400", "type": "high", "price": 42150.50, ...}, ...]


# 2. Detect structural events
from backend.chart.scanners.universal_structure.event_scanner import EventScanner

scanner = EventScanner()
swings_by_tf = {"1h": raw_swings}
events = scanner.process_scan(swings_by_tf)
# Output: [{"type": "BOS", "direction": "bullish", "new_price": 42150.50, ...}, ...]


# 3. Analyze market phases
from backend.chart.scanners.universal_structure.phase_analyzer import PhaseAnalyzer

analyzer = PhaseAnalyzer()
phases = analyzer.analyze_events(events, timeframe="1h")
# Output: [{"phase": "uptrend", "confidence": 0.85, "bos_count": 5, ...}, ...]

# Get current phase
current_phase = analyzer.get_current_phase("1h")
print(f"Current 1h phase: {current_phase.phase} (confidence: {current_phase.confidence})")
```

---

## Architecture Benefits

1. **Separation of Concerns**: Each module has a single, clear responsibility
2. **Reusability**: Modules can be used independently or together
3. **Testability**: Each stage can be tested in isolation
4. **Flexibility**: Easy to swap implementations or add new analyzers
5. **Stateless Scanner**: swing_scanner.py is pure function, easy to parallelize
6. **Stateful Events**: event_scanner.py maintains history for comparison
7. **Aggregation**: phase_analyzer.py provides high-level market view

---

## Module Dependencies

```
swing_scanner.py
    ↓ (provides raw swings)
event_scanner.py
    ↓ (provides structural events)
phase_analyzer.py
```

**No circular dependencies** - clean unidirectional flow

---

## Configuration

Each module has its own config dataclass:

- `SwingScannerConfig` (swing_scanner.py) - sensitivity, lookback periods
- `EventScannerConfig` (event_scanner.py) - BOS/CHoCH detection rules
- `PhaseAnalyzerConfig` (phase_analyzer.py) - phase classification thresholds

---

## Error Handling

Each module validates its input and returns empty results on error:
- Invalid chart data → empty swing list
- No swings → empty event list
- No events → unknown phase

This prevents cascading failures and allows graceful degradation.
