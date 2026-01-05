"""Kill Zone Detector - detect high-probability trading sessions.

Kill Zones are specific time windows when institutional activity
is highest: London, New York, Asia sessions.
"""
from datetime import datetime, timezone
from typing import List
from backend.chart.engines.price_action_engine.engine.schemas import Candle
from backend.chart.engines.smc_engine.engine.schemas import KillZone


# Session definitions (UTC hours)
SESSIONS = {
    'asia': {'start': 0, 'end': 8, 'name': 'Asia Session'},
    'london': {'start': 7, 'end': 16, 'name': 'London Session'},
    'new_york': {'start': 12, 'end': 21, 'name': 'New York Session'},
    'london_close': {'start': 15, 'end': 17, 'name': 'London Close'}
}


def detect_kill_zones(
    candles: List[Candle],
    current_timestamp: int = 0
) -> List[KillZone]:
    """Detect which Kill Zones are active for given candles.
    
    Args:
        candles: List of Candle objects
        current_timestamp: Current unix timestamp (ms) to check active session
        
    Returns:
        List of KillZone objects for visible sessions
    """
    if not candles:
        return []
    
    kill_zones: List[KillZone] = []
    
    # Get current hour (UTC) to determine active session
    if current_timestamp:
        current_dt = datetime.fromtimestamp(current_timestamp / 1000, tz=timezone.utc)
    else:
        current_dt = datetime.now(timezone.utc)
    
    current_hour = current_dt.hour
    
    for session_id, session_info in SESSIONS.items():
        start_hour = session_info['start']
        end_hour = session_info['end']
        
        # Check if current time is in this session
        active = _is_in_session(current_hour, start_hour, end_hour)
        
        kill_zone = KillZone(
            id=f"kz_{session_id}",
            name=session_id,
            start_hour_utc=start_hour,
            end_hour_utc=end_hour,
            active=active,
            current_timestamp=current_timestamp
        )
        
        kill_zones.append(kill_zone)
    
    return kill_zones


def get_active_kill_zone(current_timestamp: int = 0) -> KillZone:
    """Get the currently active Kill Zone, if any.
    
    Args:
        current_timestamp: Unix timestamp (ms) to check
        
    Returns:
        Active KillZone or None
    """
    zones = detect_kill_zones([], current_timestamp)
    active_zones = [z for z in zones if z.active]
    
    # Return most significant session (NY > London > Asia)
    priority = ['new_york', 'london', 'london_close', 'asia']
    for session in priority:
        for zone in active_zones:
            if zone.name == session:
                return zone
    
    return None


def _is_in_session(current_hour: int, start: int, end: int) -> bool:
    """Check if hour is within session range."""
    if start <= end:
        return start <= current_hour < end
    else:
        # Session crosses midnight
        return current_hour >= start or current_hour < end


def get_session_candles(
    candles: List[Candle],
    session_name: str
) -> List[tuple]:
    """Get candle ranges that fall within a specific session.
    
    Returns list of (start_index, end_index) tuples for each session occurrence.
    """
    if session_name not in SESSIONS or not candles:
        return []
    
    session = SESSIONS[session_name]
    start_hour = session['start']
    end_hour = session['end']
    
    ranges = []
    current_range_start = None
    
    for i, candle in enumerate(candles):
        dt = datetime.fromtimestamp(candle.timestamp / 1000, tz=timezone.utc)
        in_session = _is_in_session(dt.hour, start_hour, end_hour)
        
        if in_session and current_range_start is None:
            current_range_start = i
        elif not in_session and current_range_start is not None:
            ranges.append((current_range_start, i - 1))
            current_range_start = None
    
    # Close final range if still open
    if current_range_start is not None:
        ranges.append((current_range_start, len(candles) - 1))
    
    return ranges
