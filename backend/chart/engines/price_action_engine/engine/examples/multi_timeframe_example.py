"""Example: Multi-timeframe analysis."""
from ..schemas import Candle
from ..orchestration import PriceActionAnalyzer


def generate_sample_candles(count: int, base_price: float = 100.0) -> list[Candle]:
    """Generate sample candle data for testing."""
    candles = []
    price = base_price
    
    for i in range(count):
        # Simple random walk
        change = (i % 5 - 2) * 0.5  # Oscillating
        price += change
        
        candles.append(Candle(
            timestamp=i * 60000,
            open=price,
            high=price + 1,
            low=price - 1,
            close=price + 0.5,
            volume=1000,
            index=i
        ))
    
    return candles


def main():
    """Main example function."""
    # Create analyzer
    analyzer = PriceActionAnalyzer("BTCUSDT")
    
    # Generate sample data
    htf_candles = generate_sample_candles(100, 45000)  # 4h candles
    ltf_candles = generate_sample_candles(400, 45000)  # 15m candles
    
    # Analyze multiple timeframes
    mtf_snapshot = analyzer.analyze_multi_timeframe(
        htf_candles=htf_candles,
        htf_timeframe="4h",
        ltf_candles=ltf_candles,
        ltf_timeframe="15m"
    )
    
    # Print results
    print("=== Multi-Timeframe Analysis ===")
    print(f"\nHTF ({mtf_snapshot.htf.timeframe}):")
    print(f"  Swings: {len(mtf_snapshot.htf.swings)}")
    print(f"  Structure Breaks: {len(mtf_snapshot.htf.structure_breaks)}")
    print(f"  Ranges: {len(mtf_snapshot.htf.ranges)}")
    
    print(f"\nLTF ({mtf_snapshot.ltf.timeframe}):")
    print(f"  Swings: {len(mtf_snapshot.ltf.swings)}")
    print(f"  Structure Breaks: {len(mtf_snapshot.ltf.structure_breaks)}")
    print(f"  Liquidity Pools: {len(mtf_snapshot.ltf.liquidity_pools)}")
    
    print(f"\nAlignment: {mtf_snapshot.alignment}")


if __name__ == "__main__":
    main()
