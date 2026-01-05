# Price Action Engine

A modular, contract-based price action analysis engine for trading applications.

## Architecture

```
price_action_engine/
├── schemas/          # DATA CONTRACTS (NO LOGIC)
├── data/             # DATA INGESTION & PREP
├── detectors/        # FACT DETECTION ONLY
├── timeframe/        # HTF / LTF SEPARATION
├── aggregation/      # COMBINE FACTS (NO BIAS)
├── orchestration/    # PIPELINE & FLOW
├── utils/            # SHARED HELPERS
├── config/           # TUNABLE PARAMETERS
├── tests/            # UNIT & INTEGRATION TESTS
└── examples/         # USAGE EXAMPLES
```

## Module Contracts

| Module | Can Detect | Can Interpret | Can Decide Phase |
|--------|------------|---------------|------------------|
| detectors/swings | ✅ | ❌ | ❌ |
| detectors/structure | ✅ | ❌ | ❌ |
| detectors/liquidity | ✅ | ❌ | ❌ |
| detectors/ranges | ✅ | ❌ | ❌ |
| aggregation | ❌ | ✅ (combine only) | ❌ |
| orchestration | ❌ | ✅ | ❌ |

## Key Principles

1. **Separation of Concerns**: Each module has a single responsibility
2. **No Logic Bleeding**: Detectors only detect, no interpretation
3. **Pure Data Contracts**: Schemas contain no logic
4. **HTF/LTF Separation**: Clear distinction between timeframes
5. **Aggregation Without Bias**: Facts are combined, not interpreted

## Quick Start

```python
from price_action_engine.schemas import Candle
from price_action_engine.orchestration import analyze

# Create candles
candles = [
    Candle(timestamp=1000, open=100, high=102, low=99, close=101, volume=1000, index=0),
    # ... more candles
]

# Analyze
snapshot = analyze("BTCUSDT", candles, "1h")

# Access results
print(f"Swings: {len(snapshot.swings)}")
print(f"Structure Breaks: {len(snapshot.structure_breaks)}")
print(f"Value Zone: {snapshot.value_zone}")
```

## Multi-Timeframe Analysis

```python
from price_action_engine.orchestration import PriceActionAnalyzer

analyzer = PriceActionAnalyzer("BTCUSDT")

mtf_snapshot = analyzer.analyze_multi_timeframe(
    htf_candles=htf_candles,
    htf_timeframe="4h",
    ltf_candles=ltf_candles,
    ltf_timeframe="15m"
)

print(f"Alignment: {mtf_snapshot.alignment}")
```

## Schemas

### Market
- `Candle` - OHLCV data
- `TimeframeContext` - Timeframe hierarchy

### Structure
- `SwingPoint` - Detected swing high/low
- `StructureBreak` - BOS/CHoCH event
- `ProtectedLevel` - Protected high/low

### Range
- `PriceRange` - Consolidation zone

### Liquidity
- `LiquidityPool` - Equal highs/lows
- `LiquiditySweep` - Sweep event

### Imbalance
- `FairValueGap` - FVG/imbalance

### Snapshot
- `MarketSnapshot` - Complete state
- `MultiTimeframeSnapshot` - HTF + LTF combined
