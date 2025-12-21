# Universal Structure Architecture

## Overview

This package implements a three-stage pipeline for market structure analysis:

```
Raw Candles → swing_scanner.py → Raw Swings
                      ↓
              event_scanner.py → Structural Events (BOS/CHoCH)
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

**Output**: List of raw swing points
```python
[
    {
        "id": "1H_H_1703174400",
        "type": "high",  # or "low"
        "price": 42150.50,
        "timestamp": 1703174400,
        "structure": "HH"  # or "HL", "LH", "LL"
    },
    ...
]
```

**Key Functions**:
- `detect_swing_structure()` - Main detection function
- `detect_swings()` - Raw swing detection logic
- `filter_alternating_swings()` - Ensure highs/lows alternate
- `determine_market_structure()` - Classify swing structure (HH, HL, LH, LL)

**Does NOT**:
- Detect BOS/CHoCH
- Determine phases
- Maintain state between scans

---

### 2. event_scanner.py - Structural Event Detection

**Purpose**: Analyze swing sequences and detect structural breakouts (BOS) and changes (CHoCH)

**Input**: 
- Raw swings from swing_scanner.py (current and historical)
- Timeframe

**Output**: List of structural events
```python
[
    {
        "event_id": "1H_BOS_1703174400_1H_H_1703174400",
        "type": "BOS",  # or "CHoCH"
        "tf": "1H",
        "timestamp": 1703174400,
        "direction": "bullish",  # or "bearish"
        "broken_swing_id": "1H_H_1703170800",
        "new_swing_id": "1H_H_1703174400",
        "broken_price": 42100.00,
        "new_price": 42150.50
    },
    ...
]
```

**Key Logic**:
- **BOS (Break of Structure)**:
  - Bullish BOS: New high > Previous high (continuation upward)
  - Bearish BOS: New low < Previous low (continuation downward)
  
- **CHoCH (Change of Character)**:
  - Bullish CHoCH: New low > Previous high (reversal from down to up)
  - Bearish CHoCH: New high < Previous low (reversal from up to down)

**Key Functions**:
- `process_scan()` - Main processing function
- `_detect_structure_changes()` - Compare current vs previous swings
- `_check_bos()` - Detect break of structure
- `_check_choch()` - Detect change of character

**Maintains**:
- Historical swing state per timeframe
- Event history with deduplication
- Event timestamps

**Does NOT**:
- Classify market phases
- Aggregate events over time
- Make trading decisions

---

### 3. phase_analyzer.py - Market Phase Classification

**Purpose**: Aggregate structural events and classify market phases over time

**Input**: 
- Structural events from event_scanner.py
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
