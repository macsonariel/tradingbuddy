# Price Proximity Tracker - Architecture Documentation

## Overview

The Price Proximity Tracker is a modular system designed to monitor price proximity to significant market structures and generate intelligent alerts. It integrates seamlessly with your existing scanner infrastructure.

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    EXISTING SCANNERS                             │
├─────────────────────────────────────────────────────────────────┤
│  • Swing Scanner                                                │
│  • Event Scanner (BOS/CHoCH)                                    │
│  • Phase Analyzer                                               │
│  • Deep Phase Analyzer                                          │
│  • Key Levels Scanner                                           │
│  • Supply/Demand Zone Detector                                 │
└────────────┬────────────────────────────────────────────────────┘
             │
             │ Outputs (swings, events, levels, zones)
             ▼
┌─────────────────────────────────────────────────────────────────┐
│              ADAPTER LAYER (Integration)                        │
├─────────────────────────────────────────────────────────────────┤
│  • SwingAdapter: swings → MarketStructure                      │
│  • EventAdapter: events → MarketStructure                      │
│  • KeyLevelAdapter: levels → MarketStructure                   │
│  • ZoneAdapter: zones → MarketStructure                        │
└────────────┬────────────────────────────────────────────────────┘
             │
             │ MarketStructure objects
             ▼
┌─────────────────────────────────────────────────────────────────┐
│           MARKET STRUCTURE REGISTRY                             │
├─────────────────────────────────────────────────────────────────┤
│  • Centralized storage of all structures                       │
│  • Indexed by type, timeframe, ID                              │
│  • Manages lifecycle (creation, updates, cleanup)              │
│  • Tracks broken/invalidated structures                        │
└────────────┬────────────────────────────────────────────────────┘
             │
             │ Query structures
             ▼
┌─────────────────────────────────────────────────────────────────┐
│          PRICE PROXIMITY TRACKER                                │
├─────────────────────────────────────────────────────────────────┤
│  • Monitors current price                                       │
│  • Calculates distances to structures                          │
│  • Determines proximity direction (approaching/moving away)    │
│  • Scores priority based on distance + significance            │
└────────────┬────────────────────────────────────────────────────┘
             │
             │ Proximity scan results
             ▼
┌─────────────────────────────────────────────────────────────────┐
│              ALERT GENERATOR                                    │
├─────────────────────────────────────────────────────────────────┤
│  • Creates ProximityAlert objects                              │
│  • Generates human-readable messages                           │
│  • Suggests actions based on context                           │
│  • Provides implications analysis                              │
└────────────┬────────────────────────────────────────────────────┘
             │
             │ Generated alerts
             ▼
┌─────────────────────────────────────────────────────────────────┐
│              ALERT MANAGER                                      │
├─────────────────────────────────────────────────────────────────┤
│  • Manages active alerts                                        │
│  • Prevents duplicate/spam alerts (cooldown)                   │
│  • Tracks alert history                                         │
│  • Handles alert expiration                                    │
│  • Provides callbacks for events                               │
└────────────┬────────────────────────────────────────────────────┘
             │
             │ Active alerts
             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    CONSUMERS                                    │
├─────────────────────────────────────────────────────────────────┤
│  • FastAPI endpoints (REST API)                                │
│  • WebSocket server (real-time push)                           │
│  • UI components (chart narrator)                              │
│  • Notification systems (email, SMS, push)                     │
│  • Logging/Analytics systems                                   │
└─────────────────────────────────────────────────────────────────┘
```

## Core Components

### 1. MarketStructure (Data Model)

Represents any significant market structure to track:

```python
@dataclass
class MarketStructure:
    id: str                     # Unique identifier
    structure_type: StructureType  # Type of structure
    price: float                # Primary price level
    price_high/low: Optional[float]  # For zones

    # Metadata
    timeframe: str
    timestamp: int
    label: str

    # Scoring
    significance: float (0-1)   # Importance
    confidence: float (0-1)     # Reliability

    # Context
    direction: Optional[str]
    is_protected: bool
    is_broken: bool
```

**Structure Types:**
- `SWING_HIGH`, `SWING_LOW`
- `PROTECTED_SWING`, `EXTERNAL_SWING`
- `EVENT_BOS`, `EVENT_CHOCH`
- `KEY_LEVEL`, `SUPPORT`, `RESISTANCE`
- `SUPPLY_ZONE`, `DEMAND_ZONE`

### 2. MarketStructureRegistry

**Purpose:** Single source of truth for all tracked structures

**Responsibilities:**
- Register/update structures
- Index by type, timeframe, ID for fast queries
- Cleanup old/broken structures
- Provide statistics

**Key Methods:**
```python
register_structure(structure: MarketStructure)
bulk_register(structures: List[MarketStructure]) -> int
get_by_type(type: StructureType) -> List[MarketStructure]
get_by_timeframe(tf: str) -> List[MarketStructure]
mark_broken(structure_id: str)
cleanup_old_structures() -> int
```

### 3. PriceProximityTracker

**Purpose:** Monitor price proximity to structures

**Responsibilities:**
- Track current and previous price
- Calculate distance metrics (% and absolute)
- Determine proximity direction
- Calculate alert priority

**Key Methods:**
```python
update_price(price: float)
calculate_proximity(structure) -> (distance_pct, distance_abs, direction)
calculate_priority(distance, structure, direction) -> AlertPriority
scan_proximity(timeframes) -> Dict[AlertPriority, List[Tuple]]
```

**Priority Calculation Logic:**
```
Base Priority (from distance thresholds):
  < 0.5%  → CRITICAL
  0.5-1%  → HIGH
  1-2%    → MEDIUM
  2-5%    → LOW
  > 5%    → INFO

Adjustments:
  × Protected swing weight (1.5x)
  × External swing weight (1.3x)
  × Event weight (1.2x)
  × Significance × Confidence

  → May upgrade priority tier if multiplier > 1.2
```

### 4. AlertGenerator

**Purpose:** Convert proximity data into actionable alerts

**Responsibilities:**
- Generate alert messages
- Create action suggestions
- Identify implications
- Format for human consumption

**Message Generation:**
- **Title:** Priority emoji + structure type + direction
- **Message:** Current price, distance, structure details
- **Action:** Contextual suggestion based on priority and type
- **Implications:** List of potential market scenarios

### 5. AlertManager

**Purpose:** Manage alert lifecycle and prevent spam

**Responsibilities:**
- Track active alerts
- Enforce cooldown periods
- Limit alerts per structure
- Manage alert history
- Provide event callbacks

**Spam Prevention:**
- Cooldown period between same-structure alerts (default 5 min)
- Max alerts per structure (default 3)
- Max total active alerts (default 10)

**Lifecycle:**
```
Alert Created → Active → Triggered OR Expired → Archived
```

## Data Flow

### Registration Flow

```
Scanner Output
    ↓
Adapter (converts to MarketStructure)
    ↓
Registry (stores & indexes)
    ↓
Ready for proximity tracking
```

### Alert Generation Flow

```
Price Update
    ↓
Proximity Tracker calculates distances
    ↓
Structures within thresholds identified
    ↓
Priorities calculated
    ↓
Alert Generator creates alerts
    ↓
Alert Manager filters & stores
    ↓
Callbacks triggered
    ↓
Consumers notified
```

## Integration Points

### 1. With Existing Scanners

**Universal Structure Scanner:**
```python
# After running scanner
swings = detect_swing_structure(...)
tracker.register_swings(swings, "1h")

events = event_scanner.process_scan(...)
tracker.register_events(events, "1h")
```

**Deep Phase Analyzer:**
```python
deep_analysis = phase_analyzer.analyze(...)
tracker.register_from_deep_analysis(deep_analysis, "1h")
```

**Key Levels:**
```python
levels = detect_key_levels(...)
tracker.register_levels(levels, "1h")
```

### 2. With Frontend (Chart Narrator)

**Via API:**
```javascript
// Update price on every candle
fetch('/api/tracking/update-price', {
    method: 'POST',
    body: JSON.stringify({
        price: currentPrice,
        timeframes: ['1h', '4h']
    })
})
.then(res => res.json())
.then(data => {
    // Display new alerts in UI
    data.new_alerts.forEach(alert => {
        showAlertNotification(alert);
    });
});
```

### 3. With WebSocket (Real-time)

```python
# In WebSocket handler
@app.websocket("/ws/alerts")
async def alerts_websocket(websocket: WebSocket):
    await websocket.accept()

    # Callback sends alerts via WebSocket
    def send_alert(alert):
        asyncio.create_task(
            websocket.send_json({
                "type": "proximity_alert",
                "alert": serialize_alert(alert)
            })
        )

    tracker.on_alert_created(send_alert)

    # Keep connection alive
    while True:
        await asyncio.sleep(1)
```

## Configuration

### ProximityConfig

```python
@dataclass
class ProximityConfig:
    # Distance thresholds (percentage)
    critical_threshold: float = 0.5
    high_threshold: float = 1.0
    medium_threshold: float = 2.0
    low_threshold: float = 5.0

    # Alert management
    alert_cooldown: int = 300  # seconds
    max_active_alerts: int = 10
    max_alerts_per_structure: int = 3

    # Structure priority weights
    protected_swing_weight: float = 1.5
    external_swing_weight: float = 1.3
    event_weight: float = 1.2
    key_level_weight: float = 1.0

    # Cleanup
    max_structure_age_hours: int = 168  # 7 days
    cleanup_broken_structures: bool = True
```

## Performance Considerations

### Memory Management

- **Automatic Cleanup:** Structures older than 7 days removed
- **Broken Structures:** Optionally removed when invalidated
- **Alert History:** Consider archiving old alerts to database

### Optimization

- **Indexed Queries:** Registry maintains indexes by type/timeframe
- **Lazy Evaluation:** Only scans specified timeframes
- **Cooldown System:** Prevents redundant calculations

### Scalability

- **Batch Registration:** Use `bulk_register()` for efficiency
- **Async Updates:** Price updates can be batched
- **Database Backend:** Can swap registry storage to DB for persistence

## Error Handling

```python
try:
    tracker.update_price(price)
except Exception as e:
    logger.error(f"Price update failed: {e}")
    # Fallback: continue with stale data
```

**Graceful Degradation:**
- Missing confidence scores → defaults to 0.5
- Invalid structures → logged and skipped
- Alert generation failure → logged, doesn't block price updates

## Testing Strategy

```python
# Unit tests
test_proximity_calculation()
test_priority_scoring()
test_alert_generation()
test_cooldown_enforcement()

# Integration tests
test_swing_registration()
test_end_to_end_alert_flow()
test_cleanup_mechanisms()

# Performance tests
test_registry_with_1000_structures()
test_proximity_scan_performance()
```

## Future Enhancements

1. **Persistence:** Save registry to database for restart recovery
2. **Historical Analysis:** Track alert effectiveness over time
3. **Machine Learning:** Learn optimal thresholds from user feedback
4. **Multi-Symbol:** Track multiple instruments simultaneously
5. **Alert Aggregation:** Group related alerts intelligently
6. **Backtesting:** Replay historical price data for strategy testing
