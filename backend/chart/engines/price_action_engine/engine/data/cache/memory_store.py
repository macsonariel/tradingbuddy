"""Memory Store - in-memory cache for candle data."""
from typing import Dict, List, Optional
from ...schemas import Candle


class MemoryStore:
    """In-memory cache for candle data."""
    
    def __init__(self, max_size: int = 10000):
        self.max_size = max_size
        self._cache: Dict[str, List[Candle]] = {}
    
    def _make_key(self, symbol: str, timeframe: str) -> str:
        return f"{symbol}:{timeframe}"
    
    def get(
        self, 
        symbol: str, 
        timeframe: str
    ) -> Optional[List[Candle]]:
        """Get cached candles."""
        key = self._make_key(symbol, timeframe)
        return self._cache.get(key)
    
    def set(
        self, 
        symbol: str, 
        timeframe: str, 
        candles: List[Candle]
    ) -> None:
        """Cache candles."""
        key = self._make_key(symbol, timeframe)
        self._cache[key] = candles[-self.max_size:]
    
    def clear(self, symbol: Optional[str] = None) -> None:
        """Clear cache."""
        if symbol:
            keys_to_delete = [k for k in self._cache if k.startswith(symbol)]
            for key in keys_to_delete:
                del self._cache[key]
        else:
            self._cache.clear()
