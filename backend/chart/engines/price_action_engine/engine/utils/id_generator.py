"""ID Generator utilities."""
import uuid
from typing import Optional

_counter = 0


def generate_id(prefix: str = "", use_uuid: bool = False) -> str:
    """Generate a unique ID.
    
    Args:
        prefix: Optional prefix for the ID
        use_uuid: If True, use UUID; otherwise use counter
        
    Returns:
        Unique ID string
    """
    global _counter
    
    if use_uuid:
        uid = str(uuid.uuid4())[:8]
        return f"{prefix}_{uid}" if prefix else uid
    else:
        _counter += 1
        return f"{prefix}_{_counter}" if prefix else str(_counter)


def reset_counter() -> None:
    """Reset the ID counter (useful for testing)."""
    global _counter
    _counter = 0
