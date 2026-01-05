"""Tests for market snapshots."""
import pytest
from ...schemas import Candle, MarketSnapshot
from ...orchestration import analyze


def test_analyze_single_timeframe():
    """Test single timeframe analysis."""
    candles = [
        Candle(timestamp=i * 60000, open=100 + i * 0.1, high=102 + i * 0.1, low=99 + i * 0.1, close=101 + i * 0.1, volume=1000, index=i)
        for i in range(50)
    ]
    
    snapshot = analyze("BTCUSDT", candles, "1h")
    
    assert isinstance(snapshot, MarketSnapshot)
    assert snapshot.symbol == "BTCUSDT"
    assert snapshot.timeframe == "1h"
    assert snapshot.current_price > 0
