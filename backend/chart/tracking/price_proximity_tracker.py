"""
Price Proximity Tracker - Real-time Price Proximity Monitoring and Alert System

This module tracks the current price in relation to significant market structures
and generates alerts when price approaches key levels, swings, or events.

Architecture:
1. MarketStructureRegistry: Centralized storage of all significant structures
2. PriceProximityTracker: Monitors price and calculates proximity to structures
3. AlertGenerator: Creates prioritized alerts based on proximity and significance
4. AlertManager: Manages alert state and prevents spam

Key Features:
- Tracks swings, events, key levels, supply/demand zones
- Calculates proximity scores with distance thresholds
- Generates tiered alerts (CRITICAL, HIGH, MEDIUM, LOW)
- Prevents duplicate/spam alerts with cooldown system
- Integrates with existing scanners via registry pattern
- Real-time updates on price changes

Version: 1.0
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Set, Callable
from enum import Enum
from datetime import datetime, timedelta
import logging
from collections import defaultdict

logger = logging.getLogger(__name__)


# ============================================================================
# ENUMS
# ============================================================================

class StructureType(str, Enum):
    """Types of market structures to track"""
    SWING_HIGH = "swing_high"
    SWING_LOW = "swing_low"
    KEY_LEVEL = "key_level"
    SUPPORT = "support"
    RESISTANCE = "resistance"
    EVENT_BOS = "event_bos"
    EVENT_CHOCH = "event_choch"
    SUPPLY_ZONE = "supply_zone"
    DEMAND_ZONE = "demand_zone"
    PROTECTED_SWING = "protected_swing"
    EXTERNAL_SWING = "external_swing"


class AlertPriority(str, Enum):
    """Alert priority levels"""
    CRITICAL = "critical"      # Very close (<0.5%), immediate attention
    HIGH = "high"              # Close (0.5-1%), watch closely
    MEDIUM = "medium"          # Approaching (1-2%), prepare
    LOW = "low"                # Distant (2-5%), awareness
    INFO = "info"              # Far (>5%), informational


class ProximityDirection(str, Enum):
    """Direction of price relative to structure"""
    APPROACHING_FROM_BELOW = "approaching_from_below"
    APPROACHING_FROM_ABOVE = "approaching_from_above"
    AT_LEVEL = "at_level"
    MOVING_AWAY = "moving_away"


# ============================================================================
# DATA MODELS
# ============================================================================

@dataclass
class MarketStructure:
    """Represents a tracked market structure (swing, level, event, zone)"""
    id: str
    structure_type: StructureType
    price: float                    # Primary price level
    price_high: Optional[float] = None  # For zones (upper bound)
    price_low: Optional[float] = None   # For zones (lower bound)

    # Metadata
    timeframe: str = "1h"
    timestamp: int = 0
    label: str = ""

    # Significance scoring (from confidence scorer or manual)
    significance: float = 0.5       # 0-1, how important this structure is
    confidence: float = 0.5         # 0-1, reliability of this structure

    # Contextual data
    direction: Optional[str] = None  # "bullish" or "bearish"
    is_protected: bool = False
    is_broken: bool = False

    # Related structures
    related_ids: List[str] = field(default_factory=list)

    # Tracking metadata
    created_at: float = field(default_factory=lambda: datetime.now().timestamp())
    last_alerted_at: Optional[float] = None
    alert_count: int = 0


@dataclass
class ProximityAlert:
    """Alert generated when price approaches a structure"""
    id: str
    priority: AlertPriority
    structure: MarketStructure

    # Proximity data
    current_price: float
    distance_pct: float             # Percentage distance from structure
    distance_abs: float             # Absolute price distance
    proximity_direction: ProximityDirection

    # Alert metadata
    title: str
    message: str
    action_suggested: str
    implications: List[str] = field(default_factory=list)

    # Timing
    generated_at: float = field(default_factory=lambda: datetime.now().timestamp())
    expires_at: Optional[float] = None

    # State
    is_active: bool = True
    was_triggered: bool = False     # True if price actually reached the level


@dataclass
class ProximityConfig:
    """Configuration for proximity tracking"""
    # Distance thresholds (percentage)
    critical_threshold: float = 0.5    # <0.5% = CRITICAL
    high_threshold: float = 1.0        # 0.5-1% = HIGH
    medium_threshold: float = 2.0      # 1-2% = MEDIUM
    low_threshold: float = 5.0         # 2-5% = LOW

    # Alert cooldown (seconds between same alert)
    alert_cooldown: int = 300          # 5 minutes

    # Structure priority weights
    protected_swing_weight: float = 1.5
    external_swing_weight: float = 1.3
    event_weight: float = 1.2
    key_level_weight: float = 1.0

    # Auto-cleanup
    max_structure_age_hours: int = 168  # 7 days
    cleanup_broken_structures: bool = True

    # Alert limits
    max_active_alerts: int = 10
    max_alerts_per_structure: int = 3


# ============================================================================
# MARKET STRUCTURE REGISTRY
# ============================================================================

class MarketStructureRegistry:
    """
    Centralized registry of all significant market structures.
    Acts as a single source of truth for swings, levels, events, zones.
    """

    def __init__(self, config: Optional[ProximityConfig] = None):
        self.config = config or ProximityConfig()
        self.structures: Dict[str, MarketStructure] = {}
        self.by_type: Dict[StructureType, List[str]] = defaultdict(list)
        self.by_timeframe: Dict[str, List[str]] = defaultdict(list)

        logger.info("MarketStructureRegistry initialized")

    def register_structure(self, structure: MarketStructure) -> None:
        """Add or update a market structure"""
        if structure.id in self.structures:
            # Update existing
            old_struct = self.structures[structure.id]
            if old_struct.structure_type != structure.structure_type:
                self.by_type[old_struct.structure_type].remove(structure.id)
            if old_struct.timeframe != structure.timeframe:
                self.by_timeframe[old_struct.timeframe].remove(structure.id)

        self.structures[structure.id] = structure

        if structure.id not in self.by_type[structure.structure_type]:
            self.by_type[structure.structure_type].append(structure.id)

        if structure.id not in self.by_timeframe[structure.timeframe]:
            self.by_timeframe[structure.timeframe].append(structure.id)

        logger.debug(f"Registered structure: {structure.id} ({structure.structure_type})")

    def bulk_register(self, structures: List[MarketStructure]) -> int:
        """Register multiple structures at once"""
        for struct in structures:
            self.register_structure(struct)
        return len(structures)

    def get_structure(self, structure_id: str) -> Optional[MarketStructure]:
        """Get a structure by ID"""
        return self.structures.get(structure_id)

    def get_by_type(self, structure_type: StructureType) -> List[MarketStructure]:
        """Get all structures of a specific type"""
        ids = self.by_type.get(structure_type, [])
        return [self.structures[sid] for sid in ids if sid in self.structures]

    def get_by_timeframe(self, timeframe: str) -> List[MarketStructure]:
        """Get all structures for a specific timeframe"""
        ids = self.by_timeframe.get(timeframe, [])
        return [self.structures[sid] for sid in ids if sid in self.structures]

    def remove_structure(self, structure_id: str) -> bool:
        """Remove a structure from registry"""
        if structure_id not in self.structures:
            return False

        struct = self.structures[structure_id]

        if structure_id in self.by_type[struct.structure_type]:
            self.by_type[struct.structure_type].remove(structure_id)

        if structure_id in self.by_timeframe[struct.timeframe]:
            self.by_timeframe[struct.timeframe].remove(structure_id)

        del self.structures[structure_id]
        logger.debug(f"Removed structure: {structure_id}")
        return True

    def mark_broken(self, structure_id: str) -> bool:
        """Mark a structure as broken (price has crossed it)"""
        struct = self.get_structure(structure_id)
        if struct:
            struct.is_broken = True
            logger.info(f"Marked structure as broken: {structure_id}")
            return True
        return False

    def cleanup_old_structures(self) -> int:
        """Remove old or broken structures"""
        now = datetime.now().timestamp()
        max_age_seconds = self.config.max_structure_age_hours * 3600

        to_remove = []

        for sid, struct in self.structures.items():
            age = now - struct.created_at

            # Remove if too old
            if age > max_age_seconds:
                to_remove.append(sid)
                continue

            # Remove if broken and cleanup enabled
            if self.config.cleanup_broken_structures and struct.is_broken:
                to_remove.append(sid)
                continue

        for sid in to_remove:
            self.remove_structure(sid)

        if to_remove:
            logger.info(f"Cleaned up {len(to_remove)} old/broken structures")

        return len(to_remove)

    def get_stats(self) -> Dict[str, Any]:
        """Get registry statistics"""
        return {
            "total_structures": len(self.structures),
            "by_type": {str(stype): len(ids) for stype, ids in self.by_type.items()},
            "by_timeframe": {tf: len(ids) for tf, ids in self.by_timeframe.items()},
            "broken_count": sum(1 for s in self.structures.values() if s.is_broken)
        }


# ============================================================================
# PRICE PROXIMITY TRACKER
# ============================================================================

class PriceProximityTracker:
    """
    Monitors price proximity to registered market structures.
    Calculates distances, directions, and generates proximity scores.
    """

    def __init__(
        self,
        registry: MarketStructureRegistry,
        config: Optional[ProximityConfig] = None
    ):
        self.registry = registry
        self.config = config or ProximityConfig()
        self.current_price: float = 0.0
        self.previous_price: float = 0.0

        logger.info("PriceProximityTracker initialized")

    def update_price(self, price: float) -> None:
        """Update current price"""
        self.previous_price = self.current_price
        self.current_price = price

    def calculate_proximity(
        self,
        structure: MarketStructure
    ) -> Tuple[float, float, ProximityDirection]:
        """
        Calculate proximity metrics for a structure.

        Returns:
            (distance_pct, distance_abs, direction)
        """
        # Handle zones with high/low bounds
        if structure.price_high is not None and structure.price_low is not None:
            # Zone structure - calculate distance to nearest edge
            if self.current_price > structure.price_high:
                distance_abs = self.current_price - structure.price_high
                target_price = structure.price_high
                is_above = True
            elif self.current_price < structure.price_low:
                distance_abs = structure.price_low - self.current_price
                target_price = structure.price_low
                is_above = False
            else:
                # Inside the zone
                distance_abs = 0.0
                target_price = structure.price
                distance_pct = 0.0
                return distance_pct, distance_abs, ProximityDirection.AT_LEVEL
        else:
            # Single price structure
            target_price = structure.price
            distance_abs = abs(self.current_price - target_price)
            is_above = self.current_price > target_price

        # Calculate percentage distance
        distance_pct = (distance_abs / target_price) * 100 if target_price > 0 else 0.0

        # Determine direction
        if distance_pct < 0.1:  # Very close, consider "at level"
            direction = ProximityDirection.AT_LEVEL
        else:
            # Check if approaching or moving away
            prev_distance = abs(self.previous_price - target_price)
            curr_distance = abs(self.current_price - target_price)

            if curr_distance < prev_distance:
                # Getting closer
                if is_above:
                    direction = ProximityDirection.APPROACHING_FROM_ABOVE
                else:
                    direction = ProximityDirection.APPROACHING_FROM_BELOW
            else:
                direction = ProximityDirection.MOVING_AWAY

        return distance_pct, distance_abs, direction

    def calculate_priority(
        self,
        distance_pct: float,
        structure: MarketStructure,
        direction: ProximityDirection
    ) -> AlertPriority:
        """
        Determine alert priority based on distance and structure significance.

        Priority formula:
        1. Base priority from distance thresholds
        2. Adjust for structure significance/confidence
        3. Boost for protected/external swings and events
        """
        # Base priority from distance
        if distance_pct < self.config.critical_threshold:
            base_priority = AlertPriority.CRITICAL
        elif distance_pct < self.config.high_threshold:
            base_priority = AlertPriority.HIGH
        elif distance_pct < self.config.medium_threshold:
            base_priority = AlertPriority.MEDIUM
        elif distance_pct < self.config.low_threshold:
            base_priority = AlertPriority.LOW
        else:
            base_priority = AlertPriority.INFO

        # Don't alert if moving away (unless at level)
        if direction == ProximityDirection.MOVING_AWAY:
            return AlertPriority.INFO

        # Apply significance boost
        sig_multiplier = structure.significance * structure.confidence

        # Apply type-specific weights
        if structure.is_protected:
            sig_multiplier *= self.config.protected_swing_weight
        elif structure.structure_type == StructureType.EXTERNAL_SWING:
            sig_multiplier *= self.config.external_swing_weight
        elif "event" in structure.structure_type.value:
            sig_multiplier *= self.config.event_weight
        elif "level" in structure.structure_type.value:
            sig_multiplier *= self.config.key_level_weight

        # Upgrade priority if significance is very high
        if sig_multiplier > 1.2:
            if base_priority == AlertPriority.LOW:
                return AlertPriority.MEDIUM
            elif base_priority == AlertPriority.MEDIUM:
                return AlertPriority.HIGH
            elif base_priority == AlertPriority.HIGH:
                return AlertPriority.CRITICAL

        return base_priority

    def scan_proximity(
        self,
        timeframes: Optional[List[str]] = None
    ) -> Dict[AlertPriority, List[Tuple[MarketStructure, float, ProximityDirection]]]:
        """
        Scan all registered structures for proximity to current price.

        Returns:
            Dict mapping priority to list of (structure, distance_pct, direction) tuples
        """
        results: Dict[AlertPriority, List[Tuple[MarketStructure, float, ProximityDirection]]] = defaultdict(list)

        # Get structures to scan
        if timeframes:
            structures_to_scan = []
            for tf in timeframes:
                structures_to_scan.extend(self.registry.get_by_timeframe(tf))
        else:
            structures_to_scan = list(self.registry.structures.values())

        # Scan each structure
        for struct in structures_to_scan:
            # Skip broken structures
            if struct.is_broken:
                continue

            # Calculate proximity
            distance_pct, distance_abs, direction = self.calculate_proximity(struct)

            # Calculate priority
            priority = self.calculate_priority(distance_pct, struct, direction)

            # Only include if not INFO level (or if at level)
            if priority != AlertPriority.INFO or direction == ProximityDirection.AT_LEVEL:
                results[priority].append((struct, distance_pct, direction))

        return results


# ============================================================================
# ALERT GENERATOR
# ============================================================================

class AlertGenerator:
    """
    Generates ProximityAlert objects from proximity scan results.
    Creates human-readable messages with actionable suggestions.
    """

    def __init__(self, config: Optional[ProximityConfig] = None):
        self.config = config or ProximityConfig()

    def generate_alert(
        self,
        structure: MarketStructure,
        distance_pct: float,
        direction: ProximityDirection,
        priority: AlertPriority,
        current_price: float
    ) -> ProximityAlert:
        """Generate a proximity alert for a structure"""

        # Create alert ID
        alert_id = f"alert_{structure.id}_{int(datetime.now().timestamp())}"

        # Generate title
        title = self._generate_title(structure, direction, priority)

        # Generate message
        message = self._generate_message(structure, distance_pct, direction, current_price)

        # Generate action suggestion
        action = self._generate_action(structure, direction, priority)

        # Generate implications
        implications = self._generate_implications(structure, direction)

        # Calculate distance
        distance_abs = abs(current_price - structure.price)

        # Set expiration (alerts expire after moving away or after cooldown)
        expires_at = datetime.now().timestamp() + self.config.alert_cooldown

        return ProximityAlert(
            id=alert_id,
            priority=priority,
            structure=structure,
            current_price=current_price,
            distance_pct=distance_pct,
            distance_abs=distance_abs,
            proximity_direction=direction,
            title=title,
            message=message,
            action_suggested=action,
            implications=implications,
            expires_at=expires_at
        )

    def _generate_title(
        self,
        structure: MarketStructure,
        direction: ProximityDirection,
        priority: AlertPriority
    ) -> str:
        """Generate alert title"""
        priority_prefix = {
            AlertPriority.CRITICAL: "🔴 CRITICAL",
            AlertPriority.HIGH: "🟠 IMPORTANT",
            AlertPriority.MEDIUM: "🟡 WATCH",
            AlertPriority.LOW: "🔵 NOTICE"
        }.get(priority, "ℹ️ INFO")

        structure_name = structure.label or structure.structure_type.value.replace("_", " ").title()

        if direction == ProximityDirection.AT_LEVEL:
            return f"{priority_prefix}: Price at {structure_name}"
        elif direction == ProximityDirection.APPROACHING_FROM_BELOW:
            return f"{priority_prefix}: Approaching {structure_name} from below"
        else:
            return f"{priority_prefix}: Approaching {structure_name} from above"

    def _generate_message(
        self,
        structure: MarketStructure,
        distance_pct: float,
        direction: ProximityDirection,
        current_price: float
    ) -> str:
        """Generate detailed alert message"""
        struct_price = structure.price

        if direction == ProximityDirection.AT_LEVEL:
            return f"Price is currently at ${struct_price:.2f} ({structure.structure_type.value})"
        else:
            return (f"Price ${current_price:.2f} is {distance_pct:.2f}% away from "
                   f"{structure.structure_type.value} at ${struct_price:.2f} "
                   f"on {structure.timeframe}")

    def _generate_action(
        self,
        structure: MarketStructure,
        direction: ProximityDirection,
        priority: AlertPriority
    ) -> str:
        """Generate actionable suggestion"""
        if priority == AlertPriority.CRITICAL:
            if structure.structure_type in [StructureType.SUPPORT, StructureType.DEMAND_ZONE]:
                return "Watch for bullish reaction or breakdown. Prepare for quick decision."
            elif structure.structure_type in [StructureType.RESISTANCE, StructureType.SUPPLY_ZONE]:
                return "Watch for bearish reaction or breakout. Prepare for quick decision."
            else:
                return "Monitor closely for price action at this level. High-probability area."

        elif priority == AlertPriority.HIGH:
            return "Prepare to enter/exit positions. Set alerts for tighter proximity."

        elif priority == AlertPriority.MEDIUM:
            return "Monitor price action. Consider preparing entry/exit strategy."

        else:
            return "Awareness: Keep this level in mind for future reference."

    def _generate_implications(
        self,
        structure: MarketStructure,
        direction: ProximityDirection
    ) -> List[str]:
        """Generate list of implications"""
        implications = []

        # Type-specific implications
        if structure.structure_type in [StructureType.PROTECTED_SWING, StructureType.SWING_LOW]:
            if direction == ProximityDirection.APPROACHING_FROM_ABOVE:
                implications.append("Potential bounce area if respected")
                implications.append("Breakdown could signal trend change")

        elif structure.structure_type in [StructureType.SWING_HIGH]:
            if direction == ProximityDirection.APPROACHING_FROM_BELOW:
                implications.append("Potential rejection area if respected")
                implications.append("Breakout could signal continuation")

        elif structure.structure_type == StructureType.EVENT_CHOCH:
            implications.append("Change of Character level - trend reversal point")
            implications.append("Retest could provide entry opportunity")

        elif structure.structure_type == StructureType.EVENT_BOS:
            implications.append("Break of Structure - trend continuation confirmation")
            implications.append("Pullback to this area could be high-probability entry")

        # Add significance-based implication
        if structure.confidence > 0.7:
            implications.append(f"High confidence structure ({int(structure.confidence*100)}%)")

        return implications


# ============================================================================
# ALERT MANAGER
# ============================================================================

class AlertManager:
    """
    Manages active alerts, prevents spam, tracks alert history.
    """

    def __init__(self, config: Optional[ProximityConfig] = None):
        self.config = config or ProximityConfig()
        self.active_alerts: Dict[str, ProximityAlert] = {}
        self.alert_history: List[ProximityAlert] = []
        self.structure_alert_counts: Dict[str, int] = defaultdict(int)

        # Callbacks for alert events
        self.on_new_alert: Optional[Callable[[ProximityAlert], None]] = None
        self.on_alert_triggered: Optional[Callable[[ProximityAlert], None]] = None
        self.on_alert_expired: Optional[Callable[[ProximityAlert], None]] = None

        logger.info("AlertManager initialized")

    def should_alert(self, structure_id: str, current_time: float) -> bool:
        """Check if we should generate an alert for this structure"""
        # Check max alerts per structure
        if self.structure_alert_counts[structure_id] >= self.config.max_alerts_per_structure:
            return False

        # Check if there's a recent alert for this structure
        for alert in self.active_alerts.values():
            if alert.structure.id == structure_id:
                time_since_alert = current_time - alert.generated_at
                if time_since_alert < self.config.alert_cooldown:
                    return False

        # Check max active alerts
        if len(self.active_alerts) >= self.config.max_active_alerts:
            return False

        return True

    def add_alert(self, alert: ProximityAlert) -> bool:
        """Add a new alert"""
        current_time = datetime.now().timestamp()

        if not self.should_alert(alert.structure.id, current_time):
            return False

        self.active_alerts[alert.id] = alert
        self.structure_alert_counts[alert.structure.id] += 1
        self.alert_history.append(alert)

        # Update structure's last alerted time
        alert.structure.last_alerted_at = current_time
        alert.structure.alert_count += 1

        # Trigger callback
        if self.on_new_alert:
            self.on_new_alert(alert)

        logger.info(f"New alert added: {alert.title}")
        return True

    def mark_triggered(self, alert_id: str) -> bool:
        """Mark an alert as triggered (price reached the level)"""
        if alert_id not in self.active_alerts:
            return False

        alert = self.active_alerts[alert_id]
        alert.was_triggered = True

        # Trigger callback
        if self.on_alert_triggered:
            self.on_alert_triggered(alert)

        logger.info(f"Alert triggered: {alert.title}")
        return True

    def expire_alert(self, alert_id: str) -> bool:
        """Remove an expired alert"""
        if alert_id not in self.active_alerts:
            return False

        alert = self.active_alerts[alert_id]
        alert.is_active = False

        # Trigger callback
        if self.on_alert_expired:
            self.on_alert_expired(alert)

        del self.active_alerts[alert_id]
        logger.debug(f"Alert expired: {alert.title}")
        return True

    def cleanup_expired(self) -> int:
        """Remove expired alerts"""
        current_time = datetime.now().timestamp()
        to_expire = []

        for alert_id, alert in self.active_alerts.items():
            if alert.expires_at and current_time > alert.expires_at:
                to_expire.append(alert_id)

        for alert_id in to_expire:
            self.expire_alert(alert_id)

        return len(to_expire)

    def get_active_by_priority(self) -> Dict[AlertPriority, List[ProximityAlert]]:
        """Get active alerts grouped by priority"""
        result: Dict[AlertPriority, List[ProximityAlert]] = defaultdict(list)

        for alert in self.active_alerts.values():
            if alert.is_active:
                result[alert.priority].append(alert)

        return result

    def clear_all(self) -> None:
        """Clear all active alerts"""
        self.active_alerts.clear()
        self.structure_alert_counts.clear()
        logger.info("All alerts cleared")
