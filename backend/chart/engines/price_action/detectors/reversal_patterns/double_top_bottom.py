"""
Double Top/Bottom Pattern Detector

Detects Double Top and Double Bottom reversal patterns.

Double Top:
- Two similar price peaks with a trough between
- Bearish reversal signal

Double Bottom:
- Two similar price troughs with a peak between
- Bullish reversal signal
"""

from typing import List
from ..pattern_schemas import (
    PatternType, PatternStatus, PatternPoint, ChartPattern
)


class DoublePatternDetector:
    """Detects double top and double bottom patterns"""
    
    def __init__(
        self,
        price_tolerance: float = 0.004,
        min_pattern_bars: int = 10,
        max_pattern_bars: int = 100,
    ):
        self.price_tolerance = price_tolerance
        self.min_pattern_bars = min_pattern_bars
        self.max_pattern_bars = max_pattern_bars
        self.patterns: List[ChartPattern] = []
    
    def _prices_similar(self, p1: float, p2: float) -> bool:
        """Check if two prices are within tolerance"""
        if p1 == 0:
            return p2 == 0
        return abs(p1 - p2) / p1 < self.price_tolerance
    
    def _has_mitigating_swings(
        self,
        all_swings: List[dict],
        idx1: int,
        idx2: int,
        price1: float,
        price2: float,
        pattern_type: str,
    ) -> bool:
        """
        Check if there are intermediate swing points that would invalidate a double pattern.
        
        Returns True if pattern is INVALID, False if pattern is VALID.
        """
        peak_price = max(price1, price2)
        trough_price = min(price1, price2)
        
        for swing in all_swings:
            swing_idx = swing.get('index', 0)
            swing_price = swing.get('price', 0)
            swing_kind = swing.get('kind', '')
            swing_broken = swing.get('broken', False)
            
            if swing_idx <= idx1 or swing_idx >= idx2:
                continue
            
            if swing_broken:
                if pattern_type == "double_top" and swing_kind == 'high':
                    return True
                if pattern_type == "double_bottom" and swing_kind == 'low':
                    return True
            
            if pattern_type == "double_top":
                if swing_kind == 'high' and swing_price > peak_price * 1.001:
                    return True
            elif pattern_type == "double_bottom":
                if swing_kind == 'low' and swing_price < trough_price * 0.999:
                    return True
        
        return False
    
    def detect(
        self,
        swing_highs: List[dict],
        swing_lows: List[dict],
        all_swings: List[dict],
        candles: List[dict],
        current_index: int,
        current_price: float,
    ) -> List[ChartPattern]:
        """Detect all double and triple patterns and return list of patterns."""
        self.patterns = []
        self._detect_double_tops(swing_highs, all_swings, candles, current_index, current_price)
        self._detect_double_bottoms(swing_lows, all_swings, candles, current_index, current_price)
        self._detect_triple_tops(swing_highs, all_swings, candles, current_index, current_price)
        self._detect_triple_bottoms(swing_lows, all_swings, candles, current_index, current_price)
        return self.patterns
    
    def _detect_double_tops(
        self,
        swing_highs: List[dict],
        all_swings: List[dict],
        candles: List[dict],
        current_index: int,
        current_price: float,
    ):
        """Detect double top patterns.
        
        Scans ALL swing high pairs (not just consecutive) for price matches.
        Invalidates patterns when there's a mitigation between the two peaks.
        """
        if len(swing_highs) < 2:
            return
        
        # Track used swing indices to avoid duplicate patterns
        used_pairs = set()
        
        # Compare ALL pairs of swing highs (nested loop)
        for i in range(len(swing_highs)):
            h1 = swing_highs[i]
            idx1 = h1.get('index', 0)
            price1 = h1.get('price', 0)
            
            # Look at all subsequent swings (not just the next one)
            for j in range(i + 1, len(swing_highs)):
                h2 = swing_highs[j]
                idx2 = h2.get('index', 0)
                price2 = h2.get('price', 0)
                
                # Skip if we've already used this pair
                pair_key = (idx1, idx2)
                if pair_key in used_pairs:
                    continue
                
                # Check pattern is within reasonable range
                pattern_bars = idx2 - idx1
                if pattern_bars < self.min_pattern_bars or pattern_bars > self.max_pattern_bars:
                    continue
                
                # Check if peaks are at similar price level
                if not self._prices_similar(price1, price2):
                    continue
                
                # Check for mitigating swing points between the two peaks
                # This invalidates patterns where price broke through
                if self._has_mitigating_swings(all_swings, idx1, idx2, price1, price2, "double_top"):
                    continue  # Pattern invalidated by higher high or broken swing between peaks
                
                # Find the trough between peaks (neckline)
                trough_price = float('inf')
                trough_index = idx1
                for k in range(idx1, idx2 + 1):
                    if k < len(candles):
                        low = candles[k].get('low', float('inf'))
                        if low < trough_price:
                            trough_price = low
                            trough_index = k
                
                if trough_price == float('inf'):
                    continue
                
                peak_avg = (price1 + price2) / 2
                pattern_height = peak_avg - trough_price
                target_price = trough_price - pattern_height
                
                status = PatternStatus.COMPLETE
                
                pattern = ChartPattern(
                    id=f"double_top_{h1.get('timestamp', idx1)}",
                    pattern_type=PatternType.DOUBLE_TOP,
                    status=status,
                    signal="bearish",
                    points=[
                        PatternPoint(idx1, h1.get('timestamp', 0), price1, "peak"),
                        PatternPoint(trough_index, 0, trough_price, "trough"),
                        PatternPoint(idx2, h2.get('timestamp', 0), price2, "peak"),
                    ],
                    start_index=idx1,
                    end_index=idx2,
                    start_timestamp=h1.get('timestamp', 0),
                    end_timestamp=h2.get('timestamp', 0),
                    neckline_price=trough_price,
                    breakout_level=trough_price,
                    breakout_direction="down",
                    target_price=target_price,
                    pattern_height=pattern_height,
                    validity_score=0.7 if self._prices_similar(price1, price2) else 0.5,
                )
                
                self.patterns.append(pattern)
                used_pairs.add(pair_key)
    
    def _detect_double_bottoms(
        self,
        swing_lows: List[dict],
        all_swings: List[dict],
        candles: List[dict],
        current_index: int,
        current_price: float,
    ):
        """Detect double bottom patterns.
        
        Scans ALL swing low pairs (not just consecutive) for price matches.
        Invalidates patterns when there's a mitigation between the two troughs.
        """
        if len(swing_lows) < 2:
            return
        
        # Track used swing indices to avoid duplicate patterns
        used_pairs = set()
        
        # Compare ALL pairs of swing lows (nested loop)
        for i in range(len(swing_lows)):
            l1 = swing_lows[i]
            idx1 = l1.get('index', 0)
            price1 = l1.get('price', 0)
            
            # Look at all subsequent swings (not just the next one)
            for j in range(i + 1, len(swing_lows)):
                l2 = swing_lows[j]
                idx2 = l2.get('index', 0)
                price2 = l2.get('price', 0)
                
                # Skip if we've already used this pair
                pair_key = (idx1, idx2)
                if pair_key in used_pairs:
                    continue
                
                # Check pattern is within reasonable range
                pattern_bars = idx2 - idx1
                if pattern_bars < self.min_pattern_bars or pattern_bars > self.max_pattern_bars:
                    continue
                
                # Check if troughs are at similar price level
                if not self._prices_similar(price1, price2):
                    continue
                
                # Check for mitigating swing points between the two troughs
                # This invalidates patterns where price broke through
                if self._has_mitigating_swings(all_swings, idx1, idx2, price1, price2, "double_bottom"):
                    continue  # Pattern invalidated by lower low or broken swing between troughs
                
                # Find the peak between troughs (neckline)
                peak_price = 0
                peak_index = idx1
                for k in range(idx1, idx2 + 1):
                    if k < len(candles):
                        high = candles[k].get('high', 0)
                        if high > peak_price:
                            peak_price = high
                            peak_index = k
                
                if peak_price == 0:
                    continue
                
                trough_avg = (price1 + price2) / 2
                pattern_height = peak_price - trough_avg
                target_price = peak_price + pattern_height
                
                status = PatternStatus.COMPLETE
                
                pattern = ChartPattern(
                    id=f"double_bottom_{l1.get('timestamp', idx1)}",
                    pattern_type=PatternType.DOUBLE_BOTTOM,
                    status=status,
                    signal="bullish",
                    points=[
                        PatternPoint(idx1, l1.get('timestamp', 0), price1, "trough"),
                        PatternPoint(peak_index, 0, peak_price, "peak"),
                        PatternPoint(idx2, l2.get('timestamp', 0), price2, "trough"),
                    ],
                    start_index=idx1,
                    end_index=idx2,
                    start_timestamp=l1.get('timestamp', 0),
                    end_timestamp=l2.get('timestamp', 0),
                    neckline_price=peak_price,
                    breakout_level=peak_price,
                    breakout_direction="up",
                    target_price=target_price,
                    pattern_height=pattern_height,
                    validity_score=0.7 if self._prices_similar(price1, price2) else 0.5,
                )
                
                self.patterns.append(pattern)
                used_pairs.add(pair_key)

    def _detect_triple_tops(
        self,
        swing_highs: List[dict],
        all_swings: List[dict],
        candles: List[dict],
        current_index: int,
        current_price: float,
    ):
        """Detect triple top patterns.
        
        Scans for 3 swing highs at similar price levels.
        Invalidates patterns when there's a higher high or mitigation between them.
        """
        if len(swing_highs) < 3:
            return
        
        used_triplets = set()
        
        for i in range(len(swing_highs)):
            h1 = swing_highs[i]
            idx1 = h1.get('index', 0)
            price1 = h1.get('price', 0)
            
            for j in range(i + 1, len(swing_highs)):
                h2 = swing_highs[j]
                idx2 = h2.get('index', 0)
                price2 = h2.get('price', 0)
                
                # First two peaks must be similar
                if not self._prices_similar(price1, price2):
                    continue
                
                # Check for mitigation between first two
                if self._has_mitigating_swings(all_swings, idx1, idx2, price1, price2, "double_top"):
                    continue
                
                # Look for third peak
                for k in range(j + 1, len(swing_highs)):
                    h3 = swing_highs[k]
                    idx3 = h3.get('index', 0)
                    price3 = h3.get('price', 0)
                    
                    triplet_key = (idx1, idx2, idx3)
                    if triplet_key in used_triplets:
                        continue
                    
                    # Total pattern must be within range
                    pattern_bars = idx3 - idx1
                    if pattern_bars < self.min_pattern_bars or pattern_bars > self.max_pattern_bars * 1.5:
                        continue
                    
                    # Third peak must be similar to first two
                    if not self._prices_similar(price1, price3) or not self._prices_similar(price2, price3):
                        continue
                    
                    # Check for mitigation between second and third
                    if self._has_mitigating_swings(all_swings, idx2, idx3, price2, price3, "double_top"):
                        continue
                    
                    # Find lowest trough between all peaks (neckline)
                    trough_price = float('inf')
                    trough_index = idx1
                    for m in range(idx1, idx3 + 1):
                        if m < len(candles):
                            low = candles[m].get('low', float('inf'))
                            if low < trough_price:
                                trough_price = low
                                trough_index = m
                    
                    if trough_price == float('inf'):
                        continue
                    
                    peak_avg = (price1 + price2 + price3) / 3
                    pattern_height = peak_avg - trough_price
                    target_price = trough_price - pattern_height
                    
                    pattern = ChartPattern(
                        id=f"triple_top_{h1.get('timestamp', idx1)}",
                        pattern_type=PatternType.TRIPLE_TOP,
                        status=PatternStatus.COMPLETE,
                        signal="bearish",
                        points=[
                            PatternPoint(idx1, h1.get('timestamp', 0), price1, "peak"),
                            PatternPoint(trough_index, 0, trough_price, "trough"),
                            PatternPoint(idx2, h2.get('timestamp', 0), price2, "peak"),
                            PatternPoint(idx3, h3.get('timestamp', 0), price3, "peak"),
                        ],
                        start_index=idx1,
                        end_index=idx3,
                        start_timestamp=h1.get('timestamp', 0),
                        end_timestamp=h3.get('timestamp', 0),
                        neckline_price=trough_price,
                        breakout_level=trough_price,
                        breakout_direction="down",
                        target_price=target_price,
                        pattern_height=pattern_height,
                        validity_score=0.8,
                    )
                    
                    self.patterns.append(pattern)
                    used_triplets.add(triplet_key)

    def _detect_triple_bottoms(
        self,
        swing_lows: List[dict],
        all_swings: List[dict],
        candles: List[dict],
        current_index: int,
        current_price: float,
    ):
        """Detect triple bottom patterns.
        
        Scans for 3 swing lows at similar price levels.
        Invalidates patterns when there's a lower low or mitigation between them.
        """
        if len(swing_lows) < 3:
            return
        
        used_triplets = set()
        
        for i in range(len(swing_lows)):
            l1 = swing_lows[i]
            idx1 = l1.get('index', 0)
            price1 = l1.get('price', 0)
            
            for j in range(i + 1, len(swing_lows)):
                l2 = swing_lows[j]
                idx2 = l2.get('index', 0)
                price2 = l2.get('price', 0)
                
                # First two troughs must be similar
                if not self._prices_similar(price1, price2):
                    continue
                
                # Check for mitigation between first two
                if self._has_mitigating_swings(all_swings, idx1, idx2, price1, price2, "double_bottom"):
                    continue
                
                # Look for third trough
                for k in range(j + 1, len(swing_lows)):
                    l3 = swing_lows[k]
                    idx3 = l3.get('index', 0)
                    price3 = l3.get('price', 0)
                    
                    triplet_key = (idx1, idx2, idx3)
                    if triplet_key in used_triplets:
                        continue
                    
                    # Total pattern must be within range
                    pattern_bars = idx3 - idx1
                    if pattern_bars < self.min_pattern_bars or pattern_bars > self.max_pattern_bars * 1.5:
                        continue
                    
                    # Third trough must be similar to first two
                    if not self._prices_similar(price1, price3) or not self._prices_similar(price2, price3):
                        continue
                    
                    # Check for mitigation between second and third
                    if self._has_mitigating_swings(all_swings, idx2, idx3, price2, price3, "double_bottom"):
                        continue
                    
                    # Find highest peak between all troughs (neckline)
                    peak_price = 0
                    peak_index = idx1
                    for m in range(idx1, idx3 + 1):
                        if m < len(candles):
                            high = candles[m].get('high', 0)
                            if high > peak_price:
                                peak_price = high
                                peak_index = m
                    
                    if peak_price == 0:
                        continue
                    
                    trough_avg = (price1 + price2 + price3) / 3
                    pattern_height = peak_price - trough_avg
                    target_price = peak_price + pattern_height
                    
                    pattern = ChartPattern(
                        id=f"triple_bottom_{l1.get('timestamp', idx1)}",
                        pattern_type=PatternType.TRIPLE_BOTTOM,
                        status=PatternStatus.COMPLETE,
                        signal="bullish",
                        points=[
                            PatternPoint(idx1, l1.get('timestamp', 0), price1, "trough"),
                            PatternPoint(peak_index, 0, peak_price, "peak"),
                            PatternPoint(idx2, l2.get('timestamp', 0), price2, "trough"),
                            PatternPoint(idx3, l3.get('timestamp', 0), price3, "trough"),
                        ],
                        start_index=idx1,
                        end_index=idx3,
                        start_timestamp=l1.get('timestamp', 0),
                        end_timestamp=l3.get('timestamp', 0),
                        neckline_price=peak_price,
                        breakout_level=peak_price,
                        breakout_direction="up",
                        target_price=target_price,
                        pattern_height=pattern_height,
                        validity_score=0.8,
                    )
                    
                    self.patterns.append(pattern)
                    used_triplets.add(triplet_key)
