"""Debug script to trace CHoCH error."""
import asyncio
import traceback

async def main():
    from backend.chart.engines.price_action_engine.engine.data.loaders.binance_adapter import fetch_and_convert
    from backend.chart.engines.price_action_engine.engine.orchestration import PriceActionAnalyzer
    from backend.chart.engines.price_action_engine.engine.visualization import build_annotations

    try:
        # Fetch data
        candles = await fetch_and_convert('BTCUSDT', '1h', 100)
        print(f'Got {len(candles)} candles')

        # Analyze
        analyzer = PriceActionAnalyzer('BTCUSDT')
        snapshot = analyzer.analyze_timeframe(candles, '1h', is_htf=False)
        print(f'Got snapshot with {len(snapshot.structure_breaks)} breaks')
        
        # Build annotations
        annotations = build_annotations(snapshot)
        print('Success!')
        
    except Exception as e:
        tb = traceback.format_exc()
        print(tb)
        with open('error_trace.txt', 'w') as f:
            f.write(tb)
        print('Full traceback saved to error_trace.txt')

if __name__ == "__main__":
    asyncio.run(main())
