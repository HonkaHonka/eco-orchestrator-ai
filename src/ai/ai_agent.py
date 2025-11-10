# In ai/ai_agent.py
import time
import threading
import requests
import json
from utils.database import EnergyDatabase

class AIEnergyAgent:
    def __init__(self, energy_simulator=None):
        self.energy_simulator = energy_simulator
        self.db = EnergyDatabase()
        self.is_autonomous = False
        self.agent_thread = None
        self.ollama_api_url = "http://localhost:11434/api/generate"

    # --- MÉTHODE MANQUANTE RÉINTÉGRÉE ---
    def connect_simulator(self, simulator):
        """Connect AI to energy simulator."""
        self.energy_simulator = simulator
        print("✅ AI connected to energy simulator")

    def generate_ui_recommendations(self, energy_data):
        # Cette fonction reste la même et est utile pour l'interface
        recommendations = []
        solar_power = energy_data['solar_farm']['power']
        battery_level = energy_data['battery']['charge']
        
        if battery_level < 30:
            recommendations.append({
                'text': f'Battery critically low ({battery_level:.1f}%). AI should start solar farming.',
                'priority': 'critical'
            })
        elif battery_level > 95 and solar_power > 100:
             recommendations.append({
                'text': 'Battery is full. AI should stop solar farming and switch to battery.',
                'priority': 'medium'
            })
        elif not recommendations:
            recommendations.append({'text': 'System stable. AI is monitoring.', 'priority': 'low'})
        
        return recommendations

    def _create_llm_prompt(self, energy_data):
        """Creates the new simulation-driven prompt for Llama3."""
        
        weather_condition = energy_data['weather']['condition']

        prompt = f"""
You are an expert Autonomous Energy System Orchestrator for a simulation. Your goal is to manage a home's solar panels and battery with maximum efficiency by following a strict, cyclical logic.

**SIMULATION CONSTRAINTS:**
1.  Solar power can ONLY be generated if the Weather Condition is 'sunny'.
2.  The action `force_solar` WILL FAIL if the weather is not 'sunny'.

**CURRENT SYSTEM STATE:**
- Weather Condition: '{weather_condition}'
- Solar Production: {energy_data['solar_farm']['power']}W
- Battery Level: {energy_data['battery']['charge']:.1f}%

**YOUR DECISION LOGIC (Follow this exact order):**

1.  **EMERGENCY: BATTERY CRITICAL (< 30%)**
    - IF the Weather is 'sunny' AND Solar Production is 0W, your ONLY choice is to start generation. Action: `force_solar`.
    - IF Solar Production is > 0W, continue charging. Action: `charge_battery_use_solar`.

2.  **WASTE PREVENTION: BATTERY FULL (> 95%)**
    - IF Solar Production is > 0W, you are wasting energy. You MUST stop solar generation and switch to battery power. Action: `stop_solar_and_use_battery`.

3.  **DEFAULT STATE (Battery is healthy and discharging):**
    - IF Solar Production is 0W and the battery is not critical, the correct action is to continue using the battery. Action: `use_battery_again`.

4.  **STABLE CHARGING STATE:**
    - If solar is running and the battery is charging normally (between 30% and 95%), continue the process. Action: `do_nothing`.

Based strictly on the logic flow above, what is the single correct action to take now?
Your response must be ONLY the chosen action name in quotes.

**VALID ACTIONS:**
["force_solar", "charge_battery_use_solar", "stop_solar_and_use_battery", "use_battery_again", "do_nothing"]

Example: "force_solar"
"""
        return prompt

    def get_llm_decision(self, energy_data):
        """Gets a decision from Llama3 based on the current simulation state."""
        prompt = self._create_llm_prompt(energy_data)
        
        try:
            payload = {"model": "llama3", "prompt": prompt, "stream": False, "format": "json"}
            response = requests.post(self.ollama_api_url, json=payload, timeout=10)
            response.raise_for_status()
            
            response_json = json.loads(response.text)
            decision_text = response_json.get('response', '').strip()

            if '"' in decision_text:
                action = decision_text.split('"')[1]
                valid_actions = ["force_solar", "charge_battery_use_solar", "stop_solar_and_use_battery", "use_battery_again", "do_nothing"]
                if action in valid_actions:
                    reason = f"LLM Logic: Weather={energy_data['weather']['condition']}, Solar={energy_data['solar_farm']['power']}W, Batt={energy_data['battery']['charge']:.1f}%"
                    return action, reason
            
            return "do_nothing", "LLM response was not a valid action."

        except requests.exceptions.RequestException as e:
            print(f"❌ Could not connect to Ollama: {e}")
            return "do_nothing", "Ollama connection failed."
        except Exception as e:
            print(f"❌ An error occurred during LLM decision: {e}")
            return "do_nothing", "Error processing LLM response."

    def execute_autonomous_decision(self):
        """Fetches a decision from the LLM and executes it."""
        if not self.is_autonomous or not self.energy_simulator: return
        
        current_energy_data = self.energy_simulator.generate_data()
        action, reason = self.get_llm_decision(current_energy_data)
        
        print(f"🤖 Llama3 decided to '{action}' because: {reason}")
        
        if action == "do_nothing": return

        solar_before = current_energy_data['solar_farm']['power']
        battery_before = current_energy_data['battery']['charge']

        if action == "force_solar":
            self.energy_simulator.force_solar_generation(10) # Force for 10 virtual minutes
        
        elif action == "charge_battery_use_solar":
            # This action ensures solar devices are on to consume power
            solar_devices = ['solar_lights', 'solar_ac', 'solar_heater', 'solar_computer', 'solar_fan']
            for device in solar_devices: self.energy_simulator.control_device('solar_zone', device, "on")

        elif action == "stop_solar_and_use_battery":
            # This is a two-part action: stop generation AND switch to battery
            self.energy_simulator.stop_solar_generation()
            solar_devices = ['solar_lights', 'solar_ac', 'solar_heater', 'solar_computer', 'solar_fan']
            for device in solar_devices: self.energy_simulator.control_device('solar_zone', device, "off")
            battery_devices = ['battery_lights', 'battery_tv', 'battery_oven', 'battery_fridge']
            for device in battery_devices: self.energy_simulator.control_device('battery_zone', device, "on")

        elif action == "use_battery_again":
            # This action ensures we are primarily using battery devices
            solar_devices = ['solar_lights', 'solar_ac', 'solar_heater', 'solar_computer', 'solar_fan']
            for device in solar_devices: self.energy_simulator.control_device('solar_zone', device, "off")
            battery_devices = ['battery_lights', 'battery_tv', 'battery_oven', 'battery_fridge']
            for device in battery_devices: self.energy_simulator.control_device('battery_zone', device, "on")
        
        time.sleep(1)
        
        energy_data_after = self.energy_simulator.generate_data()
        solar_after = energy_data_after['solar_farm']['power']
        battery_after = energy_data_after['battery']['charge']
        
        self.db.save_ai_decision(action, reason, solar_before, battery_before, solar_after, battery_after)

    def start_autonomous_mode(self):
        if not self.energy_simulator: return
        self.is_autonomous = True
        self.agent_thread = threading.Thread(target=self._autonomous_loop, daemon=True)
        self.agent_thread.start()
        print("🟢 AI Autonomous Mode (Simulation Logic): ACTIVATED")
    
    def stop_autonomous_mode(self):
        self.is_autonomous = False
        print("🔴 AI Autonomous Mode (Simulation Logic): DEACTIVATED")
    
    def _autonomous_loop(self):
        while self.is_autonomous:
            self.execute_autonomous_decision()
            time.sleep(10)