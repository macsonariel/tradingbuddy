"""Tests for liquidity detection."""
import pytest
from ...schemas import Candle, SwingPoint
from ...detectors.liquidity import detect_equal_levels


@pytest.fixture
def equal_highs_swings():
    """Create swings with equal highs."""
    return [
        SwingPoint(id="sw_1", index=5, timestamp=5000, price=100.05, kind="high", degree="external", strength=0.8),
        SwingPoint(id="sw_2", index=15, timestamp=15000, price=100.03, kind="high", degree="external", strength=0.7),
        SwingPoint(id="sw_3", index=25, timestamp=25000, price=100.08, kind="high", degree="external", strength=0.9),
    ]


def test_detect_equal_levels_empty():
    """Test with empty swings."""
    result = detect_equal_levels([], "1h")
    assert result == []


def test_detect_equal_highs(equal_highs_swings):
    """Test equal highs detection."""
    pools = detect_equal_levels(equal_highs_swings, "1h")
    
    # Should find 1 pool of equal highs
    assert len(pools) >= 1
    for pool in pools:
        assert pool.type in ["equal_highs", "equal_lows"]
        assert pool.touch_count >= 2
