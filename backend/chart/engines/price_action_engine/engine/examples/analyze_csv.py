"""Example: Analyze CSV data."""
from pathlib import Path
import csv

from ..schemas import Candle
from ..orchestration import analyze


def load_csv(filepath: str) -> list[Candle]:
    """Load candles from CSV file."""
    candles = []
    
    with open(filepath, 'r') as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader):
            candles.append(Candle(
                timestamp=int(row['timestamp']),
                open=float(row['open']),
                high=float(row['high']),
                low=float(row['low']),
                close=float(row['close']),
                volume=float(row.get('volume', 0)),
                index=i
            ))
    
    return candles


def main():
    """Main example function."""
    # Example usage (update path as needed)
    filepath = "data/btc_1h.csv"
    
    if not Path(filepath).exists():
        print(f"Please create a CSV file at {filepath}")
        print("Expected columns: timestamp, open, high, low, close, volume")
        return
    
    candles = load_csv(filepath)
    print(f"Loaded {len(candles)} candles")
    
    # Analyze
    snapshot = analyze("BTCUSDT", candles, "1h")
    
    # Print results
    print(f"\n=== Market Snapshot ===")
    print(f"Symbol: {snapshot.symbol}")
    print(f"Timeframe: {snapshot.timeframe}")
    print(f"Current Price: {snapshot.current_price}")
    print(f"Swings: {len(snapshot.swings)}")
    print(f"Structure Breaks: {len(snapshot.structure_breaks)}")
    print(f"Protected Levels: {len(snapshot.protected_levels)}")
    print(f"Ranges: {len(snapshot.ranges)}")
    print(f"Liquidity Pools: {len(snapshot.liquidity_pools)}")
    print(f"FVGs: {len(snapshot.fair_value_gaps)}")
    print(f"In Range: {snapshot.in_range}")
    print(f"Value Zone: {snapshot.value_zone}")
    print(f"Volatility State: {snapshot.volatility_state}")


if __name__ == "__main__":
    main()
