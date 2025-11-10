import asyncio
import time
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from simulation.energy_simulator import EnergySimulator
from utils.database import EnergyDatabase  # ADD THIS

class TerminalDisplay:
    def __init__(self):
        self.simulator = EnergySimulator()
        self.database = EnergyDatabase()  # ADD THIS
        print("🐠 Dory Real-time Energy Monitor Started!")
        print("🏠 4 Battery Devices | ☀️ 5 Solar Devices")
        print("💾 Database Recording: ACTIVE")
        print("-" * 60)
    
    async def run_display(self):
        """Display real-time data in terminal and save to database"""
        while True:
            energy_data = self.simulator.generate_data()
            
            total_consumption = sum([room['consumption'] for room in energy_data['household'].values()])
            solar_zone = energy_data['household']['solar_zone']['consumption']
            battery_zone = energy_data['household']['battery_zone']['consumption']
            
            # Display identical to Streamlit
            print(f"⏰ {time.strftime('%H:%M:%S')} | "
                  f"☀️ Solar: {energy_data['solar_farm']['power']}W | "
                  f"🏠 Consumption: {total_consumption}W | "
                  f"🔋 Battery: {energy_data['battery']['charge']:.1f}% | "
                  f"⚡ Grid: {energy_data['grid']['consumption']}W")
            
            print(f"📊 Zones: Solar: {solar_zone}W | Battery: {battery_zone}W")
            
            if energy_data['solar_farm']['active']:
                print(f"🔆 SOLAR FARM ACTIVE: {energy_data['solar_farm']['power']}W production")
            else:
                print(f"🌙 SOLAR FARM INACTIVE")
            
            # SAVE TO DATABASE - ADD THIS
            self.database.save_energy_data(energy_data)
            
            # Get AI recommendations and save them too
            from ai.llm_agent import AIEnergyAgent
            ai_agent = AIEnergyAgent()
            recommendations = ai_agent.analyze_energy_data(energy_data)
            
            for rec in recommendations:
                if rec['priority'] in ['high', 'critical']:
                    self.database.save_ai_recommendation(rec['text'], rec['priority'])
                    print(f"🐠 Dory: 'I recommended: {rec['text']}'")
            
            print("-" * 60)
            
            await asyncio.sleep(5)

if __name__ == "__main__":
    display = TerminalDisplay()
    asyncio.run(display.run_display())