```python
# Price Proximity Tracker - Usage Examples

## Basic Setup

```python
from backend.chart.tracking import IntegratedMarketTracker, ProximityConfig

# Create tracker with custom config
config = ProximityConfig(
    critical_threshold=0.5,  # Alert when within 0.5%
    high_threshold=1.0,      # Alert when within 1%
    alert_cooldown=300       # 5 minutes between same alert
)

tracker = IntegratedMarketTracker(config)
```

## Integration with Existing Scanners

### 1. Register Structures from Universal Structure Scanner

```python
from backend.chart.scanners.universal_structure.swing_scanner import detect_swing_structure
from backend.chart.scanners.universal_structure.event_scanner import EventScanner
from backend.chart.analyzer.universal_market_analyzer import UniversalMarketAnalyzer

# Run your existing analysis
analyzer = UniversalMarketAnalyzer()
analysis_result = analyzer.analyze(
    symbol="BTCUSDT",
    base_timeframe="1h",
    chart_data_by_tf=chart_data,
    current_price=50000.0
)

# Register swings from scanner
swings_1h = analysis_result.get("swings_by_tf", {}).get("1h", [])
tracker.register_swings(swings_1h, "1h")

# Register events
events = analysis_result.get("events", [])
tracker.register_events(events, "1h")
```

### 2. Register from Deep Phase Analyzer

```python
from backend.chart.scanners.universal_structure.deep_phase_analyzer import DeepPhaseAnalyzer

# Run deep phase analysis
phase_analyzer = DeepPhaseAnalyzer()
deep_analysis = phase_analyzer.analyze(
    symbol="BTCUSDT",
    base_timeframe="1h",
    current_price=50000.0,
    phases_by_tf=phases,
    swings_by_tf=swings,
    events=events,
    chart_data_by_tf=chart_data
)

# Register all structures from deep analysis
counts = tracker.register_from_deep_analysis(deep_analysis, "1h")
print(f"Registered: {counts}")
# Output: {'swings': 12, 'events': 5, 'levels': 0}
```

### 3. Register Key Levels

```python
# From your key levels scanner
key_levels = [
    {
        "price": 49500.0,
        "type": "support",
        "strength": 0.8,
        "touches": 3
    },
    {
        "price": 50500.0,
        "type": "resistance",
        "strength": 0.9,
        "touches": 4
    }
]

tracker.register_levels(key_levels, "1h")
```

### 4. Register Supply/Demand Zones

```python
# From SMC/supply-demand scanner
zones = [
    {
        "type": "demand",
        "top": 49200.0,
        "bottom": 48800.0,
        "strength": 0.85,
        "touches": 2
    }
]

tracker.register_zones(zones, "4h")
```

## Real-Time Price Updates and Alerts

### Basic Price Update

```python
# Update price - this automatically scans for proximity and generates alerts
current_price = 50100.0
new_alerts = tracker.update_price(current_price)

# Check new alerts
for alert in new_alerts:
    print(f"{alert.title}")
    print(f"  Message: {alert.message}")
    print(f"  Action: {alert.action_suggested}")
    print(f"  Distance: {alert.distance_pct:.2f}%")
    print()
```

### Get Active Alerts by Priority

```python
active_alerts = tracker.get_active_alerts()

# Check critical alerts
critical = active_alerts.get(AlertPriority.CRITICAL, [])
if critical:
    print(f"⚠️ {len(critical)} CRITICAL ALERTS!")
    for alert in critical:
        print(f"  - {alert.title}")
        print(f"    {alert.message}")
        print(f"    Action: {alert.action_suggested}")
```

### Get Only Critical Alerts

```python
critical_alerts = tracker.get_critical_alerts()
if critical_alerts:
    # Send urgent notification
    send_urgent_notification(critical_alerts)
```

## Query Structures

### Get Structures Near Current Price

```python
# Find all structures within 2% of current price
nearby = tracker.get_structures_near_price(
    price=50000.0,
    threshold_pct=2.0,
    timeframe="1h"  # Optional: filter by timeframe
)

print(f"Found {len(nearby)} structures near price:")
for struct in nearby:
    distance = abs((50000.0 - struct.price) / struct.price) * 100
    print(f"  {struct.label} @ ${struct.price:.2f} ({distance:.2f}% away)")
```

### Get Statistics

```python
stats = tracker.get_stats()
print(f"Tracking {stats['registry']['total_structures']} structures")
print(f"Active alerts: {stats['alerts']['active_alerts']}")
print(f"By type: {stats['registry']['by_type']}")
```

## Alert Callbacks (Event Hooks)

```python
def on_new_alert(alert):
    """Called when a new alert is generated"""
    print(f"🔔 New Alert: {alert.title}")

    if alert.priority == AlertPriority.CRITICAL:
        # Send push notification
        send_push_notification(alert)

    # Log to database
    save_alert_to_db(alert)

def on_alert_triggered(alert):
    """Called when price reaches the alerted level"""
    print(f"✅ Alert Triggered: {alert.title}")
    # Send notification that level was hit
    send_trigger_notification(alert)

def on_alert_expired(alert):
    """Called when an alert expires"""
    print(f"⏰ Alert Expired: {alert.title}")

# Register callbacks
tracker.on_alert_created(on_new_alert)
tracker.on_alert_triggered(on_alert_triggered)
tracker.on_alert_expired(on_alert_expired)
```

## Integration with FastAPI Endpoint

```python
from fastapi import APIRouter
from typing import Dict, Any

router = APIRouter(prefix="/api/tracking")

# Global tracker instance
market_tracker = IntegratedMarketTracker()

@router.post("/update-price")
async def update_price(data: Dict[str, Any]):
    """Update current price and get alerts"""
    price = data.get("price")
    timeframes = data.get("timeframes", ["1h", "4h"])

    # Update price and get new alerts
    new_alerts = market_tracker.update_price(price, timeframes)

    # Get all active alerts
    active_alerts = market_tracker.get_active_alerts()

    return {
        "current_price": price,
        "new_alerts": [
            {
                "id": alert.id,
                "priority": alert.priority.value,
                "title": alert.title,
                "message": alert.message,
                "action": alert.action_suggested,
                "distance_pct": alert.distance_pct,
                "structure_type": alert.structure.structure_type.value,
                "structure_price": alert.structure.price
            }
            for alert in new_alerts
        ],
        "active_alerts_summary": {
            priority.value: len(alerts)
            for priority, alerts in active_alerts.items()
        },
        "stats": market_tracker.get_stats()
    }

@router.post("/register-structures")
async def register_structures(data: Dict[str, Any]):
    """Register structures from analysis"""
    timeframe = data.get("timeframe", "1h")

    counts = {}

    if "swings" in data:
        counts["swings"] = market_tracker.register_swings(data["swings"], timeframe)

    if "events" in data:
        counts["events"] = market_tracker.register_events(data["events"], timeframe)

    if "levels" in data:
        counts["levels"] = market_tracker.register_levels(data["levels"], timeframe)

    if "zones" in data:
        counts["zones"] = market_tracker.register_zones(data["zones"], timeframe)

    return {
        "registered": counts,
        "total_structures": len(market_tracker.registry.structures)
    }

@router.get("/alerts/active")
async def get_active_alerts():
    """Get all active alerts"""
    active = market_tracker.get_active_alerts()

    return {
        "alerts": {
            priority.value: [
                {
                    "id": alert.id,
                    "title": alert.title,
                    "message": alert.message,
                    "action": alert.action_suggested,
                    "distance_pct": alert.distance_pct,
                    "structure_type": alert.structure.structure_type.value,
                    "structure_price": alert.structure.price,
                    "generated_at": alert.generated_at
                }
                for alert in alerts
            ]
            for priority, alerts in active.items()
        }
    }

@router.get("/structures/nearby")
async def get_nearby_structures(price: float, threshold: float = 2.0):
    """Get structures near a price"""
    nearby = market_tracker.get_structures_near_price(price, threshold)

    return {
        "price": price,
        "threshold_pct": threshold,
        "structures": [
            {
                "id": struct.id,
                "type": struct.structure_type.value,
                "price": struct.price,
                "label": struct.label,
                "timeframe": struct.timeframe,
                "significance": struct.significance,
                "confidence": struct.confidence,
                "distance_pct": abs((price - struct.price) / struct.price) * 100
            }
            for struct in nearby
        ]
    }
```

## Advanced: Continuous Monitoring Loop

```python
import asyncio
from datetime import datetime

async def continuous_price_monitoring():
    """
    Continuously monitor price and generate alerts.
    This would run in the background as a separate task.
    """
    tracker = IntegratedMarketTracker()

    # Setup callbacks
    tracker.on_alert_created(lambda alert: print(f"🔔 {alert.title}"))

    while True:
        try:
            # Get current price from exchange/data source
            current_price = await fetch_current_price("BTCUSDT")

            # Update tracker and get alerts
            new_alerts = tracker.update_price(current_price)

            # Handle critical alerts immediately
            critical = [a for a in new_alerts if a.priority == AlertPriority.CRITICAL]
            if critical:
                await send_urgent_notifications(critical)

            # Wait before next check (e.g., every 5 seconds)
            await asyncio.sleep(5)

        except Exception as e:
            print(f"Error in monitoring loop: {e}")
            await asyncio.sleep(10)

# Start monitoring
asyncio.run(continuous_price_monitoring())
```

## Custom Configuration Examples

### Conservative Alerts (Only Very Close Levels)

```python
conservative_config = ProximityConfig(
    critical_threshold=0.2,   # <0.2% = CRITICAL
    high_threshold=0.5,       # 0.2-0.5% = HIGH
    medium_threshold=1.0,     # 0.5-1% = MEDIUM
    alert_cooldown=600,       # 10 minutes between alerts
    max_alerts_per_structure=2
)

tracker = IntegratedMarketTracker(conservative_config)
```

### Aggressive Alerts (Early Warning System)

```python
aggressive_config = ProximityConfig(
    critical_threshold=1.0,   # <1% = CRITICAL
    high_threshold=2.0,       # 1-2% = HIGH
    medium_threshold=5.0,     # 2-5% = MEDIUM
    low_threshold=10.0,       # 5-10% = LOW
    alert_cooldown=60,        # 1 minute between alerts
    max_alerts_per_structure=5
)

tracker = IntegratedMarketTracker(aggressive_config)
```
