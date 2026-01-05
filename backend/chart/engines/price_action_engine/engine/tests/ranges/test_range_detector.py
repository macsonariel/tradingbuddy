"""Tests for range detection."""
import pytest
from ...schemas import Candle
from ...detectors.ranges import detect_ranges


def test_detect_ranges_empty():
    """Test with empty candles."""
    result = detect_ranges([], "1h")
    assert result == []


def test_detect_ranges_minimum():
    """Test with minimum data."""
    candles = [
        Candle(timestamp=i * 60000, open=100, high=101, low=99, close=100.5, volume=1000, index=i)
        for i in range(10)
    ]
    
    ranges = detect_ranges(candles, "1h")
    
    for r in ranges:
        assert r.high >= r.low
        assert r.equilibrium == (r.high + r.low) / 2
        assert 0 <= r.compression <= 1
