"""Resampler - aggregate candles to higher timeframes."""
from typing import List
from ...schemas import Candle


class Resampler:
    """Resample candles to different timeframes."""
    
    # Timeframe to minutes mapping
    TF_MINUTES = {
        "1m": 1,
        "5m": 5,
        "15m": 15,
        "30m": 30,
        "1h": 60,
        "4h": 240,
        "1d": 1440,
        "1w": 10080,
    }
    
    def resample(
        self, 
        candles: List[Candle], 
        source_tf: str, 
        target_tf: str
    ) -> List[Candle]:
        """Resample candles from source to target timeframe.
        
        Args:
            candles: Source candles
            source_tf: Source timeframe (e.g., "1m")
            target_tf: Target timeframe (e.g., "5m")
            
        Returns:
            Resampled candles
        """
        source_mins = self.TF_MINUTES.get(source_tf, 1)
        target_mins = self.TF_MINUTES.get(target_tf, 1)
        
        if target_mins <= source_mins:
            return candles  # Can't resample to lower timeframe
        
        ratio = target_mins // source_mins
        result: List[Candle] = []
        
        for i in range(0, len(candles), ratio):
            chunk = candles[i:i + ratio]
            if not chunk:
                continue
            
            aggregated = Candle(
                timestamp=chunk[0].timestamp,
                open=chunk[0].open,
                high=max(c.high for c in chunk),
                low=min(c.low for c in chunk),
                close=chunk[-1].close,
                volume=sum(c.volume for c in chunk),
                index=len(result)
            )
            result.append(aggregated)
        
        return result
