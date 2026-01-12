# Core Engine - Project Structure Documentation

The **Core Engine** is the universal market structure analysis foundation for TradingBuddy. It provides concept-agnostic technical analysis using neutral terminology that can be interpreted by any trading methodology (SMC, ICT, Price Action, etc.).

## 📁 Directory Overview

```
backend/chart/engines/core/
├── __init__.py              # Package entry point with lazy loading
├── MIGRATION.md             # Migration notes
├── analyzers/               # High-level market analysis logic
├── data/                    # Data fetching and conversion
├── detectors/               # Fact detection algorithms (no interpretation)
├── frontend/                # JavaScript/CSS for chart rendering
├── narrative/               # Human-readable narrative generation
├── pipeline/                # Orchestration and data flow
├── schemas/                 # Data models (dataclasses)
├── trackers/                # Event and state tracking
└── universal_interpreter/   # State machine and interpretation framework
```

---

## 📂 Folder Details

### `schemas/` - Data Models

Contains all dataclass definitions using **neutral terminology**. These are the building blocks that all other modules consume and produce.

| File | Purpose |
|------|---------|
| `candle.py` | `Candle` dataclass - OHLCV data with index and timeframe |
| `swing.py` | `SwingPoint` - Swing high/low with degree (external/internal), classification (HH, HL, LH, LL), and protection status |
| `structure.py` | `StructureBreak` (BOS), `CharacterChange` (CHoCH), `FailedBreak` (FK/fakeout) - Structure events |
| `move.py` | `Move` - Directional market moves with start/end swings and pending CHoCH tracking |
| `leg.py` | `Leg`, `ImpulseLeg`, `CorrectiveLeg` - Price legs between swings |
| `liquidity.py` | `LiquidityPool`, `LiquiditySweep`, `FairValueGap` - Liquidity concepts |
| `range.py` | `PriceRange`, `ProtectedLevel` - Range and level definitions |
| `zone.py` | `SupplyDemandZone`, `ZoneType`, `ZoneStatus` - S/D zone models |
| `sr_zone.py` | `SRZone`, `SRAnalysis` - Support/Resistance zone analysis |
| `direction.py` | `DirectionAnalysis` - Trend direction from alternating swings |
| `range_position.py` | `RangePosition` - Premium/discount/equilibrium positioning |
| `state.py` | `StructuralState`, `TrendingStructure`, `RangingStructure`, etc. - Market state models |
| `snapshot.py` | `MarketSnapshot` - Complete analysis output containing all detected elements |
| `events.py` | `RecentEvent`, `EventType` - Recent market events for "what just happened?" |
| `actionable.py` | `ActionableLevel`, `ActionableContext` - Trading-relevant levels and context |
| `analysis.py` | `MarketAnalysis` - Consolidated market analysis (Q1-Q9 answers) |
| `candlestick_pattern.py` | `CandlestickPattern` - Candlestick pattern definitions |
| `pending_level.py` | `PendingLevel` - Levels awaiting confirmation |

---

### `detectors/` - Fact Detection

All detectors follow a strict contract:
- ✅ **FACT DETECTION ONLY** - No interpretation
- ✅ **NO phase decisions** - Just raw detection
- ✅ **Neutral terminology** - No concept-specific names

| File | Purpose | Key Functions |
|------|---------|---------------|
| `swing_detector.py` | Detects swing highs and lows using lookback algorithm | `detect_swings()`, `SwingDetector` |
| `swing_strength.py` | Scores swings by volume, size, and context | `score_swings()`, `SwingStrengthScorer` |
| `swing_classifier.py` | Classifies swings as HH/HL/LH/LL and external/internal | `classify_swings()`, `SwingClassifier` |
| `structure_detector.py` | Detects BOS, CHoCH, FK events; tracks moves and protected swings | `detect_structure_events()`, `StructureDetector` |
| `leg_detector.py` | Detects impulse and corrective legs between swings | `detect_legs()`, `LegDetector` |
| `level_tracker.py` | Tracks protected highs/lows and key levels | `track_levels()`, `LevelTracker` |
| `liquidity_detector.py` | Detects liquidity pools, sweeps, and inducement | `analyze_liquidity()`, `detect_sweeps()` |
| `fvg_detector.py` | Detects Fair Value Gaps (imbalances) | `detect_fvgs()`, `FVGDetector` |
| `range_detector.py` | Detects price ranges and range position | `detect_ranges()`, `detect_range_position()` |
| `zone_detector.py` | Detects supply/demand zones | `detect_supply_demand_zones()` |
| `sr_detector.py` | Detects support/resistance zones | `detect_sr_zones()` |
| `pattern_detector.py` | Detects candlestick patterns | `detect_patterns()`, `CandlestickPatternDetector` |
| `direction_detector.py` | Detects trend direction from swing sequence | `detect_direction()` |
| `htf_based_external_classification.md` | Documentation for external swing classification |

---

### `pipeline/` - Orchestration

Orchestrates all detection stages in the correct order and produces a complete `MarketSnapshot`.

| File | Purpose |
|------|---------|
| `__init__.py` | `Pipeline` class and `run_pipeline()` function |

**Stage Order:**
1. **Swings** - Detect, score, classify swings
2. **Structure** - Detect BOS, CHoCH, FK; track moves
3. **Levels** - Track protected levels
4. **Legs** - Detect impulse/corrective legs
5. **Liquidity** - Detect pools, sweeps, inducement
6. **FVGs** - Detect fair value gaps
7. **Ranges** - Detect price ranges
8. **Direction** - Analyze trend direction
9. **Range Position** - Premium/discount analysis
10. **Recent Events** - Collect "what just happened?"
11. **Actionable Context** - "What matters now?"
12. **Market Analysis** - Consolidated Q1-Q9 answers

---

### `analyzers/` - Market Analysis

Higher-level analysis that interprets detected facts.

| File | Purpose | Key Functions |
|------|---------|---------------|
| `market_analyzer.py` | Produces consolidated market analysis (Q1-Q9) | `analyze_market()`, `MarketAnalyzer` |
| `actionable_analyzer.py` | Identifies actionable levels and trading context | `analyze_actionable()`, `ActionableAnalyzer` |
| `leg_analyzer.py` | Analyzes leg characteristics and relationships | `analyze_legs()`, `LegAnalyzer` |

---

### `narrative/` - Human-Readable Output

Transforms raw market data into human-readable narratives and insights.

| File | Purpose | Key Functions |
|------|---------|---------------|
| `scenario_analyzer.py` | Classifies market scenarios (trending, ranging, reversal) | `ScenarioAnalyzer`, `MarketScenario` |
| `narrative_builder.py` | Generates text narratives from scenarios | `build_narrative()`, `NarrativeBuilder` |
| `insight_generator.py` | Produces actionable trading insights | `generate_insights()`, `InsightGenerator` |
| `templates.py` | Narrative text templates | `NarrativeTemplate`, `TEMPLATES` |

---

### `trackers/` - Event Tracking

Tracks market events and state changes over time.

| File | Purpose | Key Functions |
|------|---------|---------------|
| `event_tracker.py` | Collects recent events for "what just happened?" | `collect_recent_events()`, `EventTracker` |

---

### `data/` - Data Adapters (Deprecated)

This folder re-exports functions from the main data fetcher for backward compatibility.
**All new code should import directly from `backend.chart.data.chart_data_fetcher`.**

| File | Purpose |
|------|---------|
| `__init__.py` | Re-exports `fetch_and_convert`, `async_fetch_and_convert` from main fetcher |
| `binance_adapter.py` | **DEPRECATED** - Legacy wrapper, use main fetcher instead |

**Recommended Import:**
```python
from backend.chart.data.chart_data_fetcher import async_fetch_and_convert
```

---

### `frontend/` - Chart Rendering

JavaScript and CSS for rendering Core Engine analysis on the D3.js chart.

| File | Purpose |
|------|---------|
| `core-engine.js` | Main rendering module - swings, structure events (BOS, CHoCH, FK), levels, moves |
| `core-engine-api.js` | API client for fetching Core Engine data |
| `core-engine.css` | Styles for Core Engine chart elements |
| `console-print.js` | Debug logging utilities |

**Key Features:**
- Toggle layers: swings, structure, levels, moves
- Debug commands: `CoreEngine.debugSwings()`, `CoreEngine.debugStructure()`, `CoreEngine.debugMoves()`
- Protected swing rendering (purple with shield icon)
- Fakeout (FK) labels alongside BOS and CHoCH

---

### `universal_interpreter/` - State Machine Framework

Concept-agnostic market interpretation framework. Concept interpreters inherit from this.

| File | Purpose |
|------|---------|
| `universal_interpreter.py` | Main orchestrator for market interpretation |
| `state_machine.py` | Market state definitions (`MarketState`, `MarketBias`, `MarketPhase`) |
| `transitions.py` | Allowed state transition rules |
| `confidence.py` | Confidence scoring engine |
| `context.py` | Market context awareness (session, volatility) |
| `narrative.py` | Narrative step building |
| `utils.py` | Shared helper functions |

---

## 🔑 Key Concepts

### Neutral Terminology

The Core Engine uses concept-agnostic terms:

| Core Term | SMC/ICT Equivalent |
|-----------|-------------------|
| `SwingPoint` | Swing High/Low |
| `StructureBreak` | BOS (Break of Structure) |
| `CharacterChange` | CHoCH (Change of Character) |
| `FailedBreak` | Fakeout / Failed Break |
| `External` degree | Macro / HTF swing |
| `Internal` degree | Micro / LTF swing |
| `ImpulseLeg` | Displacement |
| `CorrectiveLeg` | Pullback / Retracement |

### Data Flow

```
Binance/Yahoo API → backend/chart/data/chart_data_fetcher.py → List[Candle]
                              ↓
                      pipeline/Pipeline.run()
                              ↓
                  detectors/* (fact detection)
                              ↓
                  analyzers/* (interpretation)
                              ↓
                  narrative/* (human-readable)
                              ↓
                       MarketSnapshot
                              ↓
              frontend/core-engine.js (rendering)
```

### Lazy Loading

The package uses lazy loading to avoid circular imports:

```python
# In __init__.py
def detect_swings(*args, **kwargs):
    return _get_detectors().detect_swings(*args, **kwargs)
```

---

## 🚀 Usage Example

```python
from backend.chart.engines.core.pipeline import run_pipeline
from backend.chart.data.chart_data_fetcher import async_fetch_and_convert

# Fetch data (use main fetcher, not engine-specific adapter)
candles = await async_fetch_and_convert("BTCUSDT", "1h", 400)

# Run analysis
snapshot = run_pipeline(candles, "BTCUSDT", "1h")

# Access results
print(f"Swings: {len(snapshot.swings)}")
print(f"BOS events: {len(snapshot.structure_breaks)}")
print(f"CHoCH events: {len(snapshot.character_changes)}")
print(f"FK events: {len(snapshot.failed_breaks)}")
print(f"Bias: {snapshot.bias}")
```

---

## 📊 API Endpoints

The Core Engine is exposed via `/api/core/`:

| Endpoint | Description |
|----------|-------------|
| `GET /api/core/summary` | Full analysis snapshot |
| `GET /api/core/structure` | Structure events only |
| `GET /api/core/swings` | Swing points only |
| `GET /api/core/narrative` | Human-readable narrative |

---

## 🔧 Debug Commands (Browser Console)

```javascript
// Get all cached data
CoreEngine.getData()

// Debug swings (shows protected, external, classifications)
CoreEngine.debugSwings()

// Debug structure events (BOS, CHoCH, FK)
CoreEngine.debugStructure()

// Debug moves (directional moves with pending CHoCH)
CoreEngine.debugMoves()
```
