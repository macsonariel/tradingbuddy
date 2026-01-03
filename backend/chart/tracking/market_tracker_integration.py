"""
Market Tracker Integration Layer

Connects the Price Proximity Tracker with existing scanner infrastructure.
Automatically populates the MarketStructureRegistry from scanner outputs.

Integration Points:
1. Universal Structure Scanners (swings, events, phases)
2. Key Levels Scanners
3. Supply/Demand Zone Detection
4. Deep Phase Analyzer

Version: 1.0
"""

from typing import Dict, List, Optional, Any
from datetime import datetime
import logging

from .price_proximity_tracker import (
    MarketStructure,
    MarketStructureRegistry,
    PriceProximityTracker,
    AlertGenerator,
    AlertManager,
    StructureType,
    ProximityConfig,
    ProximityAlert,
    AlertPriority
)

logger = logging.getLogger(__name__)


# ============================================================================
# SCANNER ADAPTERS
# ============================================================================

class SwingAdapter:
    """Converts swing scanner output to MarketStructure objects"""

    @staticmethod
    def from_swing_dict(
        swing: Dict[str, Any],
        timeframe: str,
        confidence: float = 0.5
    ) -> MarketStructure:
        """
        Convert swing dict to MarketStructure.

        Expected swing format:
        {
            "id": str,
            "type": "high" | "low",
            "price": float,
            "timestamp": int,
            "structure": "HH" | "HL" | "LH" | "LL",
            "is_protected": bool,
            "swing_class": "internal" | "external",
            "confidence": float (optional, from confidence scorer)
        }
        """
        swing_type = swing.get("type", "")

        # Determine structure type
        if swing.get("is_protected"):
            structure_type = StructureType.PROTECTED_SWING
        elif swing.get("swing_class") == "external":
            structure_type = StructureType.EXTERNAL_SWING
        elif swing_type == "high":
            structure_type = StructureType.SWING_HIGH
        else:
            structure_type = StructureType.SWING_LOW

        # Get confidence from swing or use default
        swing_confidence = swing.get("confidence", confidence)

        # Determine significance based on structure label and protection
        significance = 0.5
        struct_label = swing.get("structure", "")
        if struct_label in ["HH", "LL"]:
            significance = 0.7
        if swing.get("is_protected"):
            significance = 0.9
        if swing.get("swing_class") == "external":
            significance = 0.8

        label = f"{struct_label} {swing_type.title()}" if struct_label else swing_type.title()

        structure = MarketStructure(
            id=swing.get("id", f"swing_{timeframe}_{swing.get('timestamp', 0)}"),
            structure_type=structure_type,
            price=swing.get("price", 0.0),
            timeframe=timeframe,
            timestamp=swing.get("timestamp", 0),
            label=label,
            significance=significance,
            confidence=swing_confidence,
            is_protected=swing.get("is_protected", False)
        )

        logger.debug(f"[ADAPTER] Swing → Structure: {label} @ ${structure.price:.2f} | Sig: {significance:.2f} | Conf: {swing_confidence:.2f}")

        return structure

    @staticmethod
    def from_swing_details(
        swing_details: List[Any],
        timeframe: str
    ) -> List[MarketStructure]:
        """
        Convert SwingDetail objects from deep_phase_analyzer to MarketStructures.

        SwingDetail has:
        - id, swing_type, structure, price, timestamp, confidence
        - classification, is_protected, priority_score
        """
        structures = []

        for detail in swing_details:
            if hasattr(detail, "to_dict"):
                swing_dict = detail.to_dict()
            else:
                swing_dict = detail.__dict__ if hasattr(detail, "__dict__") else detail

            # Determine structure type
            if swing_dict.get("is_protected"):
                structure_type = StructureType.PROTECTED_SWING
            elif swing_dict.get("classification") == "external":
                structure_type = StructureType.EXTERNAL_SWING
            elif swing_dict.get("swing_type") == "high":
                structure_type = StructureType.SWING_HIGH
            else:
                structure_type = StructureType.SWING_LOW

            # Use priority_score as significance if available
            significance = swing_dict.get("priority_score", 0.5)

            structures.append(MarketStructure(
                id=swing_dict.get("id", ""),
                structure_type=structure_type,
                price=swing_dict.get("price", 0.0),
                timeframe=timeframe,
                timestamp=swing_dict.get("timestamp", 0),
                label=swing_dict.get("structure", ""),
                significance=significance,
                confidence=swing_dict.get("confidence", 0.5),
                is_protected=swing_dict.get("is_protected", False)
            ))

        return structures


class EventAdapter:
    """Converts event scanner output to MarketStructure objects"""

    @staticmethod
    def from_event_dict(
        event: Dict[str, Any],
        timeframe: str,
        confidence: float = 0.5
    ) -> MarketStructure:
        """
        Convert event dict to MarketStructure.

        Expected event format:
        {
            "id": str,
            "type": "BOS" | "CHoCH",
            "direction": "bullish" | "bearish",
            "timestamp": int,
            "trigger_price": float,
            "broken_price": float,
            "confidence": float (optional)
        }
        """
        event_type = event.get("type", event.get("event_type", "BOS"))

        # Determine structure type
        if event_type == "CHoCH":
            structure_type = StructureType.EVENT_CHOCH
        else:
            structure_type = StructureType.EVENT_BOS

        # Events are highly significant
        significance = 0.8 if event_type == "CHoCH" else 0.7

        # Use trigger price as the level to watch, fall back to broken_price/broken_level
        price = event.get("trigger_price") or event.get("broken_price") or event.get("broken_level") or event.get("price", 0.0)
        
        # Skip events with no valid price
        if not price or price == 0.0:
            logger.warning(f"Event {event.get('id')} has no valid price, skipping")
            return None

        label = f"{event_type} {event.get('direction', '')}".strip()

        return MarketStructure(
            id=event.get("id", f"event_{timeframe}_{event.get('timestamp', 0)}"),
            structure_type=structure_type,
            price=price,
            timeframe=timeframe,
            timestamp=event.get("timestamp", 0),
            label=label,
            significance=significance,
            confidence=event.get("confidence", confidence),
            direction=event.get("direction")
        )

    @staticmethod
    def from_event_details(
        event_details: List[Any],
        timeframe: str
    ) -> List[MarketStructure]:
        """Convert EventDetail objects to MarketStructures"""
        structures = []

        for detail in event_details:
            if hasattr(detail, "to_dict"):
                event_dict = detail.to_dict()
            else:
                event_dict = detail.__dict__ if hasattr(detail, "__dict__") else detail

            # Determine structure type
            event_type = event_dict.get("event_type", "BOS")
            if event_type == "CHoCH":
                structure_type = StructureType.EVENT_CHOCH
            else:
                structure_type = StructureType.EVENT_BOS

            # Use priority_score as significance
            significance = event_dict.get("priority_score", 0.7)

            # Use trigger_price or fallback to price
            price = event_dict.get("trigger_price") or event_dict.get("price", 0.0)

            structures.append(MarketStructure(
                id=event_dict.get("id", ""),
                structure_type=structure_type,
                price=price,
                timeframe=timeframe,
                timestamp=event_dict.get("timestamp", 0),
                label=f"{event_type} {event_dict.get('direction', '')}".strip(),
                significance=significance,
                confidence=event_dict.get("confidence", 0.5),
                direction=event_dict.get("direction")
            ))

        return structures


class KeyLevelAdapter:
    """Converts key level data to MarketStructure objects"""

    @staticmethod
    def from_level_dict(
        level: Dict[str, Any],
        timeframe: str,
        level_type: str = "level"
    ) -> MarketStructure:
        """
        Convert key level dict to MarketStructure.

        Expected format:
        {
            "price": float,
            "type": "support" | "resistance" | "level",
            "strength": float (0-1),
            "touches": int
        }
        """
        # Determine structure type
        type_str = level.get("type", level_type).lower()
        if type_str == "support":
            structure_type = StructureType.SUPPORT
        elif type_str == "resistance":
            structure_type = StructureType.RESISTANCE
        else:
            structure_type = StructureType.KEY_LEVEL

        # Significance based on strength and touches
        strength = level.get("strength", 0.5)
        touches = level.get("touches", 1)
        significance = min(1.0, strength * (1 + touches * 0.1))

        price = level.get("price", 0.0)
        level_id = level.get("id", f"level_{timeframe}_{int(price)}")

        return MarketStructure(
            id=level_id,
            structure_type=structure_type,
            price=price,
            timeframe=timeframe,
            timestamp=level.get("timestamp", int(datetime.now().timestamp() * 1000)),
            label=f"{type_str.title()} @ {price:.2f}",
            significance=significance,
            confidence=strength
        )


class ZoneAdapter:
    """Converts supply/demand zones to MarketStructure objects"""

    @staticmethod
    def from_zone_dict(
        zone: Dict[str, Any],
        timeframe: str
    ) -> MarketStructure:
        """
        Convert supply/demand zone to MarketStructure.

        Expected format:
        {
            "type": "supply" | "demand",
            "top": float,
            "bottom": float,
            "strength": float,
            "touches": int
        }
        """
        zone_type = zone.get("type", "").lower()

        if zone_type == "supply":
            structure_type = StructureType.SUPPLY_ZONE
        else:
            structure_type = StructureType.DEMAND_ZONE

        top = zone.get("top", 0.0)
        bottom = zone.get("bottom", 0.0)
        mid = (top + bottom) / 2

        strength = zone.get("strength", 0.5)
        touches = zone.get("touches", 1)
        significance = min(1.0, strength * (1 + touches * 0.1))

        zone_id = zone.get("id", f"zone_{timeframe}_{zone_type}_{int(mid)}")

        return MarketStructure(
            id=zone_id,
            structure_type=structure_type,
            price=mid,
            price_high=top,
            price_low=bottom,
            timeframe=timeframe,
            timestamp=zone.get("timestamp", int(datetime.now().timestamp() * 1000)),
            label=f"{zone_type.title()} Zone {bottom:.2f}-{top:.2f}",
            significance=significance,
            confidence=strength
        )


# ============================================================================
# INTEGRATED MARKET TRACKER
# ============================================================================

class IntegratedMarketTracker:
    """
    Complete market tracking system that integrates all components.

    Usage:
        tracker = IntegratedMarketTracker()

        # Register structures from scanners
        tracker.register_swings(swings, "1h")
        tracker.register_events(events, "1h")
        tracker.register_levels(levels, "1h")

        # Update price and get alerts
        alerts = tracker.update_price(50000.0, timeframes=["1h", "4h"])

        # Get all active alerts
        active = tracker.get_active_alerts()
    """

    def __init__(self, config: Optional[ProximityConfig] = None):
        self.config = config or ProximityConfig()

        # Initialize components
        self.registry = MarketStructureRegistry(self.config)
        self.tracker = PriceProximityTracker(self.registry, self.config)
        self.alert_gen = AlertGenerator(self.config)
        self.alert_mgr = AlertManager(self.config)

        logger.info("=" * 60)
        logger.info("🚀 IntegratedMarketTracker initialized")
        logger.info(f"📊 Config: Critical={self.config.critical_threshold}%, High={self.config.high_threshold}%, Medium={self.config.medium_threshold}%")
        logger.info(f"⏱️ Cooldown: {self.config.alert_cooldown}s | Max alerts: {self.config.max_active_alerts}")
        logger.info("=" * 60)

    # Registration methods
    def register_swings(
        self,
        swings: List[Dict[str, Any]],
        timeframe: str
    ) -> int:
        """Register swings from scanner"""
        logger.info(f"[TRACKER] Registering {len(swings)} swings for {timeframe}")
        structures = [
            SwingAdapter.from_swing_dict(s, timeframe)
            for s in swings
        ]
        count = self.registry.bulk_register(structures)
        logger.info(f"[TRACKER] ✅ Registered {count} swing structures for {timeframe}")
        return count

    def register_swing_details(
        self,
        swing_details: List[Any],
        timeframe: str
    ) -> int:
        """Register SwingDetail objects from deep phase analyzer"""
        structures = SwingAdapter.from_swing_details(swing_details, timeframe)
        return self.registry.bulk_register(structures)

    def register_events(
        self,
        events: List[Dict[str, Any]],
        timeframe: str
    ) -> int:
        """Register events from scanner"""
        logger.info(f"[TRACKER] Registering {len(events)} events for {timeframe}")
        structures = []
        for e in events:
            struct = EventAdapter.from_event_dict(e, timeframe)
            if struct is not None:
                structures.append(struct)
        
        if len(structures) < len(events):
            logger.info(f"[TRACKER] ⚠️ {len(events) - len(structures)} events skipped (no valid price)")
        
        count = self.registry.bulk_register(structures)
        logger.info(f"[TRACKER] ✅ Registered {count} event structures for {timeframe}")
        return count

    def register_event_details(
        self,
        event_details: List[Any],
        timeframe: str
    ) -> int:
        """Register EventDetail objects from deep phase analyzer"""
        structures = EventAdapter.from_event_details(event_details, timeframe)
        return self.registry.bulk_register(structures)

    def register_levels(
        self,
        levels: List[Dict[str, Any]],
        timeframe: str
    ) -> int:
        """Register key levels"""
        structures = [
            KeyLevelAdapter.from_level_dict(level, timeframe)
            for level in levels
        ]
        return self.registry.bulk_register(structures)

    def register_zones(
        self,
        zones: List[Dict[str, Any]],
        timeframe: str
    ) -> int:
        """Register supply/demand zones"""
        structures = [
            ZoneAdapter.from_zone_dict(zone, timeframe)
            for zone in zones
        ]
        return self.registry.bulk_register(structures)

    def register_from_deep_analysis(
        self,
        deep_analysis: Any,
        timeframe: str
    ) -> Dict[str, int]:
        """
        Register all structures from a DeepPhaseAnalysis object.

        Returns:
            Dict with counts of registered structures by type
        """
        counts = {
            "swings": 0,
            "events": 0,
            "levels": 0
        }

        # Extract current phase
        if hasattr(deep_analysis, "current_phase") and deep_analysis.current_phase:
            phase = deep_analysis.current_phase

            # Register swings
            if hasattr(phase, "swings_in_phase"):
                counts["swings"] += self.register_swing_details(
                    phase.swings_in_phase,
                    timeframe
                )

            # Register events
            if hasattr(phase, "events_in_phase"):
                counts["events"] += self.register_event_details(
                    phase.events_in_phase,
                    timeframe
                )

        return counts

    # Price tracking
    def update_price(
        self,
        price: float,
        timeframes: Optional[List[str]] = None
    ) -> List[ProximityAlert]:
        """
        Update current price and generate alerts.

        Returns:
            List of newly generated alerts
        """
        logger.info(f"[TRACKER] 💰 Price update: ${price:.2f} | Timeframes: {timeframes or 'all'}")

        # Update price in tracker
        self.tracker.update_price(price)

        # Scan for proximity
        proximity_results = self.tracker.scan_proximity(timeframes)

        # Log proximity scan results
        total_proximity = sum(len(results) for results in proximity_results.values())
        logger.info(f"[TRACKER] 📊 Proximity scan found {total_proximity} structures near price:")
        for priority, results in proximity_results.items():
            if results:
                logger.info(f"[TRACKER]   - {priority.value.upper()}: {len(results)} structures")

        # Generate alerts
        new_alerts = []
        current_time = datetime.now().timestamp()

        for priority, results in proximity_results.items():
            for struct, distance_pct, direction in results:
                # Check if we should generate an alert
                if not self.alert_mgr.should_alert(struct.id, current_time):
                    logger.debug(f"[TRACKER] ⏭️ Skipping alert for {struct.label} (cooldown)")
                    continue

                # Generate alert
                alert = self.alert_gen.generate_alert(
                    struct, distance_pct, direction, priority, price
                )

                # Add to alert manager
                if self.alert_mgr.add_alert(alert):
                    new_alerts.append(alert)
                    logger.info(f"[TRACKER] 🔔 NEW ALERT: [{priority.value.upper()}] {alert.title} | Distance: {distance_pct:.2f}%")

        logger.info(f"[TRACKER] ✅ Generated {len(new_alerts)} new alerts")

        # Cleanup expired alerts
        expired_count = self.alert_mgr.cleanup_expired()
        if expired_count > 0:
            logger.info(f"[TRACKER] 🗑️ Cleaned up {expired_count} expired alerts")

        # Cleanup old structures
        if len(self.registry.structures) > 1000:  # Arbitrary threshold
            cleaned = self.registry.cleanup_old_structures()
            logger.info(f"[TRACKER] 🗑️ Cleaned up {cleaned} old structures")

        return new_alerts

    # Query methods
    def get_active_alerts(self) -> Dict[AlertPriority, List[ProximityAlert]]:
        """Get all active alerts grouped by priority"""
        return self.alert_mgr.get_active_by_priority()

    def get_critical_alerts(self) -> List[ProximityAlert]:
        """Get only critical alerts"""
        all_alerts = self.get_active_alerts()
        return all_alerts.get(AlertPriority.CRITICAL, [])

    def get_structures_near_price(
        self,
        price: float,
        threshold_pct: float = 2.0,
        timeframe: Optional[str] = None
    ) -> List[MarketStructure]:
        """Get structures within threshold percentage of price"""
        if timeframe:
            structures = self.registry.get_by_timeframe(timeframe)
        else:
            structures = list(self.registry.structures.values())

        nearby = []
        for struct in structures:
            if struct.is_broken:
                continue

            distance_pct = abs((price - struct.price) / struct.price) * 100
            if distance_pct <= threshold_pct:
                nearby.append(struct)

        return nearby

    def get_stats(self) -> Dict[str, Any]:
        """Get comprehensive tracking statistics"""
        registry_stats = self.registry.get_stats()
        alert_stats = {
            "active_alerts": len(self.alert_mgr.active_alerts),
            "alert_history_count": len(self.alert_mgr.alert_history),
            "by_priority": {
                str(p): len(alerts)
                for p, alerts in self.alert_mgr.get_active_by_priority().items()
            }
        }

        stats = {
            "registry": registry_stats,
            "alerts": alert_stats,
            "current_price": self.tracker.current_price
        }

        logger.info(f"[TRACKER] 📈 Stats: {registry_stats['total_structures']} structures | {alert_stats['active_alerts']} active alerts | Price: ${self.tracker.current_price:.2f}")

        return stats

    # Callback registration
    def on_alert_created(self, callback: callable):
        """Register callback for new alerts"""
        self.alert_mgr.on_new_alert = callback

    def on_alert_triggered(self, callback: callable):
        """Register callback for triggered alerts"""
        self.alert_mgr.on_alert_triggered = callback

    def on_alert_expired(self, callback: callable):
        """Register callback for expired alerts"""
        self.alert_mgr.on_alert_expired = callback
