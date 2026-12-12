import time
from collections import defaultdict

# In-memory store: { (agent_id, action): [timestamps] }
_rate_limit_store = defaultdict(list)

def check_rate_limit(agent_id: int, action: str, limit: int, window_seconds: int) -> bool:
    """
    Returns True if the action is allowed, False if the limit is exceeded.
    Note: At scale, this should use Redis.
    """
    now = time.time()
    key = (agent_id, action)
    
    # Prune old timestamps
    _rate_limit_store[key] = [t for t in _rate_limit_store[key] if now - t < window_seconds]
    
    if len(_rate_limit_store[key]) >= limit:
        return False
        
    _rate_limit_store[key].append(now)
    return True