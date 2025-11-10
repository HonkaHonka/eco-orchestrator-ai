import os
from dataclasses import dataclass

@dataclass
class Config:
    UPDATE_INTERVAL: float = 2.0
    SOLAR_CAPACITY: int = 5000
    BATTERY_CAPACITY: int = 100
    
    PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    DATA_PATH = os.path.join(PROJECT_ROOT, 'data')
    
    # Create data directory
    os.makedirs(DATA_PATH, exist_ok=True)