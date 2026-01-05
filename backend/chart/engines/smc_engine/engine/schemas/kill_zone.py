"""Kill Zone Schema - high-probability trading sessions.

Kill Zones are specific time windows when institutional trading
activity is highest, leading to the most significant price moves.
"""
from dataclasses import dataclass
from typing import Literal, Optional


@dataclass
class KillZone:
    """Kill Zone (trading session) data structure.
    
    Represents a high-probability trading session.
    
    Attributes:
        id: Unique identifier
        name: Session name ('london', 'new_york', 'asia', 'london_close')
        start_hour_utc: Session start hour (UTC)
        end_hour_utc: Session end hour (UTC)
        active: Whether session is currently active
        current_timestamp: Current time being checked
    """
    id: str
    name: Literal['asia', 'london', 'new_york', 'london_close']
    start_hour_utc: int
    end_hour_utc: int
    active: bool = False
    current_timestamp: int = 0
    
    # Standard session times (UTC)
    SESSIONS = {
        'asia': (0, 8),           # 00:00 - 08:00 UTC
        'london': (7, 16),        # 07:00 - 16:00 UTC 
        'new_york': (12, 21),     # 12:00 - 21:00 UTC
        'london_close': (15, 17)  # 15:00 - 17:00 UTC (overlap)
    }
    
    @classmethod
    def get_session_times(cls, session_name: str) -> tuple:
        """Get start/end hours for a session."""
        return cls.SESSIONS.get(session_name, (0, 24))
    
    @property
    def display_name(self) -> str:
        """Get display-friendly session name."""
        names = {
            'asia': 'Asia Session',
            'london': 'London Session',
            'new_york': 'New York Session',
            'london_close': 'London Close'
        }
        return names.get(self.name, self.name)
    
    @property
    def color(self) -> str:
        """Get session color for rendering."""
        colors = {
            'asia': 'rgba(147, 51, 234, 0.1)',   # Purple
            'london': 'rgba(59, 130, 246, 0.1)',  # Blue
            'new_york': 'rgba(34, 197, 94, 0.1)', # Green
            'london_close': 'rgba(249, 115, 22, 0.1)'  # Orange
        }
        return colors.get(self.name, 'rgba(100,100,100,0.1)')
