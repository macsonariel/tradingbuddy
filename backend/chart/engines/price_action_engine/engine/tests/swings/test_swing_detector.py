"""Tests for swing detection."""
import pytest
from ...schemas import Candle
from ...detectors.swings import detect_swings, classify_swings, score_swings
from ...utils import reset_counter


@pytest.fixture
def sample_candles():
    """Create sample candle data."""
    reset_counter()
    return [
        Candle(timestamp=i * 60000, open=100 + i, high=102 + i, low=99 + i, close=101 + i, volume=1000, index=i)
        for i in range(20)
    ]


def test_detect_swings_empty():
    """Test with empty candles."""
    result = detect_swings([], "1h")
    assert result == []


def test_detect_swings_minimum():
    """Test with minimum candles."""
    candles = [
        Candle(timestamp=i * 60000, open=100, high=102, low=99, close=101, volume=1000, index=i)
        for i in range(5)
    ]
    result = detect_swings(candles, "1h")
    assert isinstance(result, list)


def test_swing_classification(sample_candles):
    """Test swing classification."""
    swings = detect_swings(sample_candles, "1h")
    classified = classify_swings(swings)
    
    for swing in classified:
        if swing.label:
            assert swing.label in ["HH", "HL", "LH", "LL"]


def test_swing_scoring(sample_candles):
    """Test swing strength scoring."""
    swings = detect_swings(sample_candles, "1h")
    scored = score_swings(sample_candles, swings)
    
    for swing in scored:
        assert 0 <= swing.strength <= 1
        assert swing.degree in ["internal", "external"]
