"""Tests for structure detection."""
import pytest
from ...schemas import Candle, SwingPoint
from ...detectors.structure import detect_structure_breaks, track_protected_levels


@pytest.fixture
def sample_swings():
    """Create sample swing data."""
    return [
        SwingPoint(id="sw_1", index=5, timestamp=5000, price=100.0, kind="high", degree="external", strength=0.8),
        SwingPoint(id="sw_2", index=10, timestamp=10000, price=98.0, kind="low", degree="external", strength=0.7),
        SwingPoint(id="sw_3", index=15, timestamp=15000, price=102.0, kind="high", degree="external", strength=0.9),
        SwingPoint(id="sw_4", index=20, timestamp=20000, price=99.0, kind="low", degree="external", strength=0.6),
    ]


def test_detect_structure_breaks_empty():
    """Test with empty swings."""
    result = detect_structure_breaks([], [], "1h")
    assert result == []


def test_detect_structure_breaks(sample_swings):
    """Test structure break detection."""
    candles = [
        Candle(timestamp=i * 1000, open=100, high=102, low=98, close=101, volume=1000, index=i)
        for i in range(25)
    ]
    
    breaks = detect_structure_breaks(candles, sample_swings, "1h")
    
    for brk in breaks:
        assert brk.type in ["BOS", "CHoCH"]
        assert brk.direction in ["up", "down"]


def test_protected_levels(sample_swings):
    """Test protected level tracking."""
    breaks = []  # No breaks
    levels = track_protected_levels(sample_swings, breaks, "1h")
    
    assert len(levels) == len(sample_swings)
    for level in levels:
        assert level.kind in ["high", "low"]
        assert not level.broken
