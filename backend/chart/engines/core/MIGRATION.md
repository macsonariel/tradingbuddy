# Migration Guide: Old Packages to Core

## Overview

The `backend.chart.core` package is the new canonical source for market structure analysis.
Old packages should be migrated to use core.

## Status

| Old Package | Status | Migration Priority |
|-------------|--------|-------------------|
| `engines/price_action_engine/` | ⚠️ MIGRATE | High - update to use core |
| `scanners/universal_structure/` | ⚠️ DEPRECATED | Medium - unique features remain |
| `analyzer/universal_market_analyzer.py` | ❌ DEPRECATED | Low - bloated, use core |
| `engines/core/universal_interpreter/` | ✅ KEEP | Move to chart/core/interpreter |

## Import Changes

### Old (Deprecated)
```python
from backend.chart.scanners.universal_structure import detect_swing_structure
from backend.chart.engines.price_action_engine.engine.schemas import SwingPoint
from backend.chart.analyzer.universal_market_analyzer import UniversalMarketAnalyzer
```

### New (Use This)
```python
from backend.chart.core import (
    detect_swings, score_swings, classify_swings,
    detect_structure_events, run_pipeline,
    SwingPoint, StructureBreak, CharacterChange,
    MarketSnapshot
)
```

## Full Pipeline Example

```python
from backend.chart.core import run_pipeline, Candle

# Get candles somehow
candles = [Candle(...), ...]

# Run full analysis
snapshot = run_pipeline(candles, "BTCUSDT", "1h")

# Access results
print(f"Bias: {snapshot.bias}")
print(f"External High: {snapshot.external_high.price}")
print(f"External Low: {snapshot.external_low.price}")
print(f"Swings: {len(snapshot.swings)}")
print(f"Structure Breaks: {len(snapshot.structure_breaks)}")
print(f"Character Changes: {len(snapshot.character_changes)}")
print(f"Legs: {len(snapshot.legs)}")
print(f"FVGs: {len(snapshot.fair_value_gaps)}")
```

## Files to Update

### High Priority
1. `backend/api/price_action_api.py` - Use core pipeline
2. `backend/chart/engines/price_action_engine/` - Point to core

### Medium Priority  
3. `backend/api/indicators_api.py` - Gradual migration
4. `backend/chart/scanners/market_analysis.py` - Use core

### Low Priority
5. Scripts in `scripts/` folder
6. Documentation files
