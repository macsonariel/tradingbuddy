# Core Engine Architecture

## Overview

The `backend.chart.engines.core` package is the canonical source for market structure analysis.
All other engines (Price Action Engine, SMC Engine) have been deprecated and removed.

## Status

| Package | Status | Notes |
|---------|--------|-------|
| `engines/core/` | ✅ ACTIVE | Main analysis engine |
| `engines/price_action_engine/` | ❌ DELETED | Was redundant with core |
| `engines/smc_engine/` | ❌ DELETED | Was redundant with core |

## Import Examples

### Core Pipeline
```python
from backend.chart.engines.core import (
    detect_swings, score_swings, classify_swings,
    detect_structure_events, run_pipeline,
    SwingPoint, StructureBreak, CharacterChange,
    MarketSnapshot
)
```

### Data Loading
```python
from backend.chart.engines.core.data.binance_adapter import (
    fetch_and_convert,
    async_fetch_and_convert
)
```

## Full Pipeline Example

```python
from backend.chart.engines.core import run_pipeline, Candle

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

## APIs

| API | Purpose |
|-----|---------|
| `core_api.py` | Main Core engine endpoint |
| `narrative_api.py` | AI-powered market analysis |
| `chart_data.py` | Raw chart data fetching |
