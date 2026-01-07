"""S/R Detector - Detect Support/Resistance Zones.

CONTRACT:
- FACT DETECTION ONLY
- NO interpretation (Price Action engine adds that)

Algorithm:
1. Collect swing highs → potential resistance points
2. Collect swing lows → potential support points
3. Cluster nearby swings within tolerance
4. Calculate zone bounds (min/max of cluster)
5. Score by touch count, swing degree, recency
6. Filter to top N zones
"""
from typing import List, Optional
from dataclasses import dataclass

from backend.chart.engines.core.schemas.swing import SwingPoint
from backend.chart.engines.core.schemas.candle import Candle
from backend.chart.engines.core.schemas.sr_zone import SRZone, SRAnalysis


def generate_id(prefix: str) -> str:
    import time
    import random
    return f"{prefix}_{int(time.time() * 1000) % 1000000}_{random.randint(100, 999)}"


@dataclass
class SRConfig:
    """Configuration for S/R detection."""
    cluster_threshold_pct: float = 0.003   # 0.3% price tolerance for clustering
    min_touches: int = 2                    # Min swings to form a zone
    max_zones: int = 10                     # Max zones per side
    recency_weight: float = 0.2            # Weight for recent zones


class SRDetector:
    """Detect Support/Resistance zones by clustering swing points.
    
    Support zones: Formed from clustered swing lows
    Resistance zones: Formed from clustered swing highs
    """
    
    def __init__(self, config: Optional[SRConfig] = None):
        self.config = config or SRConfig()
    
    def detect(
        self,
        swings: List[SwingPoint],
        candles: List[Candle],
        timeframe: str
    ) -> SRAnalysis:
        """Detect all S/R zones."""
        if not swings:
            return SRAnalysis()
        
        current_price = candles[-1].close if candles else 0.0
        total_candles = len(candles)
        
        # Separate by type
        highs = [s for s in swings if s.kind == "high" and s.valid]
        lows = [s for s in swings if s.kind == "low" and s.valid]
        
        # Cluster into zones
        resistance_zones = self._cluster_swings(
            highs, "resistance", timeframe, current_price, total_candles
        )
        support_zones = self._cluster_swings(
            lows, "support", timeframe, current_price, total_candles
        )
        
        # Check which zones are broken
        resistance_zones = self._check_broken(resistance_zones, candles)
        support_zones = self._check_broken(support_zones, candles)
        
        # Sort by strength and limit
        resistance_zones = sorted(resistance_zones, key=lambda z: z.strength, reverse=True)
        support_zones = sorted(support_zones, key=lambda z: z.strength, reverse=True)
        
        resistance_zones = resistance_zones[:self.config.max_zones]
        support_zones = support_zones[:self.config.max_zones]
        
        # Find nearest to current price
        nearest_support = self._find_nearest(support_zones, current_price, "below")
        nearest_resistance = self._find_nearest(resistance_zones, current_price, "above")
        
        # Combine all zones
        all_zones = resistance_zones + support_zones
        intact = [z for z in all_zones if z.is_intact]
        broken = [z for z in all_zones if z.broken]
        
        return SRAnalysis(
            support_zones=support_zones,
            resistance_zones=resistance_zones,
            all_zones=all_zones,
            nearest_support=nearest_support,
            nearest_resistance=nearest_resistance,
            support_count=len(support_zones),
            resistance_count=len(resistance_zones),
            intact_count=len(intact),
            broken_count=len(broken)
        )
    
    def _cluster_swings(
        self,
        swings: List[SwingPoint],
        zone_type: str,
        timeframe: str,
        current_price: float,
        total_candles: int
    ) -> List[SRZone]:
        """Cluster swings at similar price levels into zones."""
        if not swings:
            return []
        
        zones: List[SRZone] = []
        used_ids = set()
        
        # Sort by price for easier clustering
        sorted_swings = sorted(swings, key=lambda s: s.price)
        
        for swing in sorted_swings:
            if swing.id in used_ids:
                continue
            
            # Find all swings within tolerance of this one
            tolerance = swing.price * self.config.cluster_threshold_pct
            cluster = [swing]
            
            for other in sorted_swings:
                if other.id != swing.id and other.id not in used_ids:
                    if abs(other.price - swing.price) <= tolerance:
                        cluster.append(other)
            
            # Only create zone if meets minimum touches
            if len(cluster) >= self.config.min_touches:
                zone = self._create_zone(
                    cluster, zone_type, timeframe, current_price, total_candles
                )
                zones.append(zone)
                
                # Mark all clustered swings as used
                for s in cluster:
                    used_ids.add(s.id)
        
        return zones
    
    def _create_zone(
        self,
        cluster: List[SwingPoint],
        zone_type: str,
        timeframe: str,
        current_price: float,
        total_candles: int
    ) -> SRZone:
        """Create a zone from a cluster of swings."""
        prices = [s.price for s in cluster]
        zone_high = max(prices)
        zone_low = min(prices)
        midpoint = (zone_high + zone_low) / 2
        
        # Count external swings in cluster
        external_count = sum(1 for s in cluster if getattr(s, 'degree', 'internal') == 'external')
        
        # Timestamps
        timestamps = [s.timestamp for s in cluster]
        oldest_ts = min(timestamps)
        newest_ts = max(timestamps)
        
        # Index
        indices = [s.index for s in cluster]
        avg_index = sum(indices) // len(indices)
        
        # Calculate strength
        strength = self._calculate_strength(
            touch_count=len(cluster),
            external_count=external_count,
            zone_width=zone_high - zone_low,
            current_price=current_price,
            avg_index=avg_index,
            total_candles=total_candles
        )
        
        return SRZone(
            id=generate_id("sr"),
            zone_type=zone_type,
            high=zone_high,
            low=zone_low,
            midpoint=midpoint,
            swing_ids=[s.id for s in cluster],
            touch_count=len(cluster),
            external_count=external_count,
            strength=strength,
            timestamp=oldest_ts,
            last_touch_timestamp=newest_ts,
            index=avg_index,
            timeframe=timeframe
        )
    
    def _calculate_strength(
        self,
        touch_count: int,
        external_count: int,
        zone_width: float,
        current_price: float,
        avg_index: int,
        total_candles: int
    ) -> float:
        """Calculate composite strength score (0-1).
        
        Factors:
        - Touch count (more = stronger, 0.3)
        - External swings (has external = 0.25)
        - Zone width (tighter = stronger, 0.2)
        - Recency (newer = stronger, 0.25)
        """
        strength = 0.0
        
        # Touch factor (0-0.3): More touches = stronger, cap at 5
        touch_score = min(1.0, touch_count / 5)
        strength += touch_score * 0.3
        
        # External factor (0-0.25): Having external swings matters
        if external_count > 0:
            external_score = min(1.0, external_count / 3)
            strength += external_score * 0.25
        
        # Width factor (0-0.2): Tighter zones are stronger
        if current_price > 0:
            width_pct = zone_width / current_price
            # Invert: smaller width = higher score
            width_score = max(0, 1.0 - (width_pct / 0.01))  # 1% max width
            strength += width_score * 0.2
        
        # Recency factor (0-0.25)
        if total_candles > 0:
            age = total_candles - avg_index
            recency = max(0, 1.0 - (age / total_candles))
            strength += recency * 0.25
        
        return min(1.0, strength)
    
    def _check_broken(
        self,
        zones: List[SRZone],
        candles: List[Candle]
    ) -> List[SRZone]:
        """Check if zones have been broken."""
        for zone in zones:
            for candle in candles:
                if candle.timestamp <= zone.last_touch_timestamp:
                    continue
                
                # Support broken if price closes below
                if zone.is_support and candle.close < zone.low:
                    zone.broken = True
                    zone.break_timestamp = candle.timestamp
                    break
                
                # Resistance broken if price closes above
                if zone.is_resistance and candle.close > zone.high:
                    zone.broken = True
                    zone.break_timestamp = candle.timestamp
                    break
        
        return zones
    
    def _find_nearest(
        self,
        zones: List[SRZone],
        current_price: float,
        direction: str
    ) -> Optional[SRZone]:
        """Find nearest intact zone above or below current price."""
        intact = [z for z in zones if z.is_intact]
        
        if direction == "above":
            above = [z for z in intact if z.midpoint > current_price]
            if above:
                return min(above, key=lambda z: z.midpoint)
        else:
            below = [z for z in intact if z.midpoint < current_price]
            if below:
                return max(below, key=lambda z: z.midpoint)
        
        return None


# =============================================================================
# FUNCTIONAL API
# =============================================================================

def detect_sr_zones(
    swings: List[SwingPoint],
    candles: List[Candle],
    timeframe: str,
    config: Optional[SRConfig] = None
) -> SRAnalysis:
    """Detect S/R zones from swing points."""
    detector = SRDetector(config)
    return detector.detect(swings, candles, timeframe)
