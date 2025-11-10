# shared_state.py
import threading
import time
import sys
import os

# Add the src directory to the Python path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from simulation.energy_simulator import EnergySimulator

class SharedState:
    _instance = None
    _lock = threading.Lock()
    
    def __init__(self):
        self.simulator = EnergySimulator()
        self.current_data = None
        self.running = True
        self.update_thread = threading.Thread(target=self._update_loop)
        self.update_thread.daemon = True
        self.update_thread.start()
    
    def _update_loop(self):
        while self.running:
            self.current_data = self.simulator.generate_data()
            time.sleep(5)  # Update every 5 seconds
    
    def get_current_data(self):
        return self.current_data
    
    def stop(self):
        self.running = False
        if self.update_thread.is_alive():
            self.update_thread.join()
    
    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = SharedState()
        return cls._instance