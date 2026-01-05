"""Session Splitter - split candles by trading session."""
from typing import List, Dict
from ...schemas import Candle, SessionType


class SessionSplitter:
    """Split candles by trading session."""
    
    # Session hours (UTC)
    SESSIONS = {
        SessionType.ASIA: (0, 8),       # 00:00 - 08:00 UTC
        SessionType.LONDON: (8, 16),    # 08:00 - 16:00 UTC  
        SessionType.NEW_YORK: (13, 21), # 13:00 - 21:00 UTC
    }
    
    def split_by_session(
        self, 
        candles: List[Candle]
    ) -> Dict[SessionType, List[Candle]]:
        """Split candles by trading session.
        
        Args:
            candles: Input candles
            
        Returns:
            Dict mapping session type to candles
        """
        result = {
            SessionType.ASIA: [],
            SessionType.LONDON: [],
            SessionType.NEW_YORK: [],
        }
        
        for candle in candles:
            # Convert timestamp to hour (assuming milliseconds)
            hour = (candle.timestamp // 1000 // 3600) % 24
            
            for session, (start, end) in self.SESSIONS.items():
                if start <= hour < end:
                    result[session].append(candle)
        
        return result
