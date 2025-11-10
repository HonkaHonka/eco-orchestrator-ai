# In src/simulation/energy_simulator.py

import random
import time
from datetime import datetime

class EnergySimulator:
    def __init__(self):
        """Initialize the energy system simulator."""
        self.household = {
            'solar_zone': {
                'solar_lights': {'consumption': 100, 'state': 'off'},
                'solar_ac': {'consumption': 1500, 'state': 'off'},
                'solar_heater': {'consumption': 2000, 'state': 'off'},
                'solar_computer': {'consumption': 300, 'state': 'off'},
                'solar_fan': {'consumption': 80, 'state': 'off'},
                'consumption': 0 # Initialize consumption key
            },
            'battery_zone': {
                'battery_lights': {'consumption': 100, 'state': 'on'},
                'battery_tv': {'consumption': 250, 'state': 'on'},
                'battery_oven': {'consumption': 1800, 'state': 'off'},
                'battery_fridge': {'consumption': 200, 'state': 'on'},
                'consumption': 0 # Initialize consumption key
            }
        }
        
        self.battery = {
            'capacity': 10000,
            'charge': 8000,
            'max_charge_rate': 1500,
            'max_discharge_rate': 2500,
            'charging': False
        }

        self.solar_farm = {
            'max_power': 5000,
            'current_power': 0,
            'active': False
        }
        
        self.grid = {
            'consumption': 0
        }
        
        self.weather = {
            'condition': 'sunny',
            'temperature': 25
        }
        
        self.force_solar_start_time = None
        self.force_solar_duration = 0

    def _update_weather(self):
        self.weather['condition'] = 'sunny'
        self.weather['temperature'] = random.uniform(20, 30)

    def _update_solar_power(self):
        is_forced = False
        if self.force_solar_start_time:
            elapsed_time = time.time() - self.force_solar_start_time
            if elapsed_time < self.force_solar_duration:
                is_forced = True
            else:
                self.force_solar_start_time = None
        
        if is_forced and self.weather['condition'] == 'sunny':
            self.solar_farm['active'] = True
            self.solar_farm['current_power'] = int(self.solar_farm['max_power'] * random.uniform(0.6, 0.95))
        else:
            self.solar_farm['active'] = False
            self.solar_farm['current_power'] = 0

    # --- FONCTION CORRIGÉE ---
    def _update_consumption(self):
        """Calculate total consumption from active devices without modifying the loop structure."""
        total_consumption = 0
        for zone_data in self.household.values():
            zone_consumption = 0
            # Iterate through all items in the zone dictionary
            for key, value in zone_data.items():
                # Only process items that are devices (i.e., they are dictionaries with a 'state')
                if isinstance(value, dict) and 'state' in value:
                    if value['state'] == 'on':
                        zone_consumption += value['consumption']
            
            # Safely update the consumption for the zone
            zone_data['consumption'] = zone_consumption
            # Correctly add the zone's consumption to the total
            total_consumption += zone_consumption
            
        return total_consumption

    def _update_energy_flow(self, total_consumption):
        solar_power = self.solar_farm['current_power']
        battery_charge = self.battery['charge']
        
        solar_allocated = 0
        battery_allocated = 0
        grid_allocated = 0
        
        remaining_consumption = total_consumption
        
        if solar_power > 0:
            solar_allocated = min(remaining_consumption, solar_power)
            remaining_consumption -= solar_allocated
        
        if remaining_consumption > 0 and battery_charge > 0:
            dischargeable = min(self.battery['max_discharge_rate'], battery_charge)
            battery_allocated = min(remaining_consumption, dischargeable)
            remaining_consumption -= battery_allocated
            self.battery['charge'] -= battery_allocated
            self.battery['charging'] = False
        
        if remaining_consumption > 0:
            grid_allocated = remaining_consumption
        
        excess_solar = solar_power - solar_allocated
        if excess_solar > 0 and self.battery['charge'] < self.battery['capacity']:
            charge_amount = min(excess_solar, self.battery['max_charge_rate'])
            self.battery['charge'] = min(self.battery['capacity'], self.battery['charge'] + charge_amount)
            self.battery['charging'] = True
            solar_allocated += charge_amount
        else:
            self.battery['charging'] = False

        self.grid['consumption'] = grid_allocated
        
        return {
            'solar_allocated': solar_allocated,
            'battery_allocated': battery_allocated,
            'grid_allocated': grid_allocated,
            'solar_wasted': max(0, solar_power - solar_allocated)
        }

    def generate_data(self):
        self._update_weather()
        self._update_solar_power()
        total_consumption = self._update_consumption()
        energy_sources = self._update_energy_flow(total_consumption)
        
        return {
            'timestamp': datetime.now().isoformat(),
            'household': self.household,
            'battery': {
                'charge': (self.battery['charge'] / self.battery['capacity']) * 100,
                'charging': self.battery['charging']
            },
            'solar_farm': {
                'power': self.solar_farm['current_power'],
                'active': self.solar_farm['active']
            },
            'grid': self.grid,
            'weather': self.weather,
            'energy_sources': energy_sources
        }

    def control_device(self, zone, device_name, state):
        if zone in self.household and device_name in self.household[zone]:
            self.household[zone][device_name]['state'] = state
            return f"{device_name} in {zone} turned {state}"
        return f"Device {device_name} or zone {zone} not found"
        
    def force_solar_generation(self, duration_minutes):
        if self.weather['condition'] == 'sunny':
            print(f"☀️ Forcing solar generation for {duration_minutes} minutes.")
            self.force_solar_start_time = time.time()
            self.force_solar_duration = duration_minutes * 60
            return f"Solar generation forced for {duration_minutes} minutes."
        else:
            return "Cannot force solar: weather is not sunny."

    def turn_off_high_power_devices(self):
        high_power_devices = ['solar_ac', 'solar_heater', 'battery_oven']
        for zone_name, zone_devices in self.household.items():
            for device_name in zone_devices:
                if device_name in high_power_devices:
                    self.control_device(zone_name, device_name, 'off')
        print("🛑 Turned off all high-power devices.")

    def stop_solar_generation(self):
        if self.force_solar_start_time:
            print("☀️ AI requested to stop forced solar generation.")
            self.force_solar_start_time = None
            self.force_solar_duration = 0
            self.solar_farm['active'] = False
            self.solar_farm['current_power'] = 0
            return "Forced solar generation stopped."
        return "Forced solar generation was not active."