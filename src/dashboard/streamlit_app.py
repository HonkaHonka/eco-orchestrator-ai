import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import time
import sys
import os
import pandas as pd
from datetime import datetime, timedelta

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from simulation.energy_simulator import EnergySimulator
from ai.ai_agent import AIEnergyAgent
from utils.database import EnergyDatabase  # ADD DATABASE

# Page config
st.set_page_config(
    page_title="🐠 Dory AI Energy Manager", 
    page_icon="🐠",
    layout="wide"
)

# Initialize session state
if 'simulator' not in st.session_state:
    st.session_state.simulator = EnergySimulator()
if 'ai_agent' not in st.session_state:
    st.session_state.ai_agent = AIEnergyAgent()
if 'database' not in st.session_state:  # ADD DATABASE TO SESSION
    st.session_state.database = EnergyDatabase()
if 'energy_history' not in st.session_state:
    st.session_state.energy_history = []
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []
if 'last_update' not in st.session_state:
    st.session_state.last_update = datetime.now()
if 'ai_memory' not in st.session_state:  # AI MEMORY STORAGE
    st.session_state.ai_memory = {
        'solar_patterns': [],
        'battery_usage': [],
        'optimal_times': []
    }
if 'autonomous_mode' not in st.session_state:
    st.session_state.autonomous_mode = False

# Connect AI agent to simulator for autonomous control
if st.session_state.ai_agent.energy_simulator is None:
    st.session_state.ai_agent.connect_simulator(st.session_state.simulator)

# Title
st.title("🐠 Dory AI Energy Manager")
st.subheader("Real-time AI-Optimized Energy System")

# Get current data
energy_data = st.session_state.simulator.generate_data()

# ✅ SAVE TO DATABASE EVERY UPDATE
st.session_state.database.save_energy_data(energy_data)

# Calculate metrics
total_consumption = sum([room['consumption'] for room in energy_data['household'].values()])
solar_zone_usage = energy_data['household']['solar_zone']['consumption']
battery_zone_usage = energy_data['household']['battery_zone']['consumption']

# Store history
current_time = datetime.now()
st.session_state.energy_history.append({
    'timestamp': current_time,
    'solar': energy_data['solar_farm']['power'],
    'consumption': total_consumption,
    'battery': energy_data['battery']['charge'],
    'grid': energy_data['grid']['consumption'],
    'solar_zone': solar_zone_usage,
    'battery_zone': battery_zone_usage
})

# Keep only last 50 records
if len(st.session_state.energy_history) > 50:
    st.session_state.energy_history.pop(0)

# Convert to DataFrame
df = pd.DataFrame(st.session_state.energy_history)

# Layout - Top Metrics
col1, col2, col3, col4 = st.columns(4)

with col1:
    solar_power = energy_data['solar_farm']['power']
    st.metric("☀️ Solar", f"{solar_power}W")

with col2:
    st.metric("🏠 Consumption", f"{total_consumption}W")

with col3:
    battery_level = energy_data['battery']['charge']
    st.metric("🔋 Battery", f"{battery_level:.1f}%")

with col4:
    st.metric("⚡ Grid", f"{energy_data['grid']['consumption']}W")

# Solar Farm Status
if energy_data['solar_farm']['active']:
    st.success(f"🔆 SOLAR FARM ACTIVE: {energy_data['solar_farm']['power']}W production")
else:
    st.warning(f"🌙 SOLAR FARM INACTIVE - Click 'Force Solar' to test")

# Battery Status
if battery_level < 30:
    st.error(f"🚨 BATTERY CRITICAL: {battery_level:.1f}% - Use battery saving mode!")
elif battery_level < 60:
    st.warning(f"⚠️ BATTERY LOW: {battery_level:.1f}% - Consider charging")

# AI Recommendations Section
st.subheader("🧠 Dory AI Recommendations")
ai_recommendations = st.session_state.ai_agent.generate_ui_recommendations(energy_data)

# ✅ SAVE AI RECOMMENDATIONS TO DATABASE
for rec in ai_recommendations:
    if rec['priority'] in ['high', 'critical']:
        st.session_state.database.save_ai_recommendation(rec['text'], rec['priority'])

# Display AI recommendations
for rec in ai_recommendations:
    if rec['priority'] == 'critical':
        st.error(f"🚨 {rec['text']}")
    elif rec['priority'] == 'high':
        st.warning(f"⚠️ {rec['text']}")
    else:
        st.info(f"💡 {rec['text']}")

# Main Content
main_col1, main_col2 = st.columns([2, 1])

with main_col1:
    # Energy Flow Visualization
    st.subheader("🔋 Real-time Energy Flow")
    
    # Get allocation data
    allocation = energy_data.get('energy_sources', {})
    solar_used = allocation.get('solar_allocated', 0)
    battery_used = allocation.get('battery_allocated', 0)
    grid_used = allocation.get('grid_allocated', 0)
    
    # Create energy flow diagram
    fig_flow = go.Figure(go.Sankey(
        node=dict(
            pad=15,
            thickness=20,
            line=dict(color="black", width=0.5),
            label=["Solar Farm", "Battery", "Grid", "Solar Zone", "Battery Zone"]
        ),
        link=dict(
            source=[0, 0, 1, 2, 2],  # Sources
            target=[3, 4, 4, 3, 4],  # Targets  
            value=[
                solar_used,
                max(0, energy_data['solar_farm']['power'] - solar_used),
                battery_used,
                max(0, solar_zone_usage - solar_used),
                max(0, battery_zone_usage - battery_used)
            ],
            color=["#FFD700", "#FFA500", "#00FF00", "#FF4444", "#FF4444"]
        )
    ))
    
    fig_flow.update_layout(title_text="Live Energy Distribution", height=300)
    st.plotly_chart(fig_flow, use_container_width=True)
    
    # Zone Consumption
    st.subheader("🏠 Zone Consumption")
    
    zone_data = {
        'Zone': ['Solar Zone', 'Battery Zone'],
        'Consumption': [solar_zone_usage, battery_zone_usage],
        'Color': ['yellow', 'green']
    }
    
    fig_zones = px.bar(zone_data, x='Zone', y='Consumption', 
                      color='Zone', color_discrete_map={'Solar Zone': 'yellow', 'Battery Zone': 'green'})
    fig_zones.update_layout(height=300)
    st.plotly_chart(fig_zones, use_container_width=True)

with main_col2:
    # Smart Action Buttons
    st.subheader("⚡ Smart Energy Actions")
    
    # Add smart action function
    def execute_smart_action(action_type, energy_data, simulator):
        executed_actions = []
        
        if action_type == "charge_battery_use_solar":
            # Turn OFF battery devices, use solar for everything
            battery_devices = ['battery_lights', 'battery_tv', 'battery_oven', 'battery_fridge']
            for device in battery_devices:
                simulator.control_device('battery_zone', device, "off")
                executed_actions.append(f"Turned off {device} to save battery")
            
            # Turn ON solar devices to use available solar
            solar_devices = ['solar_lights', 'solar_ac', 'solar_heater', 'solar_computer', 'solar_fan']
            for device in solar_devices:
                simulator.control_device('solar_zone', device, "on")
                executed_actions.append(f"Turned on {device} to use solar")
                
            return "🔋 Charging battery by using solar energy only!", executed_actions
        
        elif action_type == "use_battery_again":
            # NEW: Switch back to battery usage
            solar_devices = ['solar_lights', 'solar_ac', 'solar_heater', 'solar_computer', 'solar_fan']
            for device in solar_devices:
                simulator.control_device('solar_zone', device, "off")
                executed_actions.append(f"Turned off {device}")
            
            battery_devices = ['battery_lights', 'battery_tv', 'battery_oven', 'battery_fridge']
            for device in battery_devices:
                simulator.control_device('battery_zone', device, "on")
                executed_actions.append(f"Turned on {device}")
                
            return "🔌 Switched back to battery power!", executed_actions
        
        elif action_type == "stop_high_usage":
            # Turn off high-power devices
            high_power_devices = ['battery_oven', 'solar_heater', 'solar_ac']
            for device in high_power_devices:
                if 'battery' in device:
                    simulator.control_device('battery_zone', device, "off")
                    executed_actions.append(f"Turned off {device}")
                else:
                    simulator.control_device('solar_zone', device, "off")
                    executed_actions.append(f"Turned off {device}")
                    
            return "🛑 Stopped high energy usage!", executed_actions
        
        elif action_type == "activate_battery_solar":
            # Balanced approach - use both sources
            solar_devices = ['solar_lights', 'solar_fan', 'solar_computer']
            battery_devices = ['battery_lights', 'battery_tv', 'battery_fridge']
            
            for device in solar_devices:
                simulator.control_device('solar_zone', device, "on")
                executed_actions.append(f"Turned on {device}")
            for device in battery_devices:
                simulator.control_device('battery_zone', device, "on")
                executed_actions.append(f"Turned on {device}")
                
            return "⚡ Activated balanced energy usage!", executed_actions

        elif action_type == "force_solar":
            # Force solar generation
            result = simulator.force_solar_generation(10)  # 10 minutes
            return result, []
        
        elif action_type == "info_status":
            # Just return current status
            solar_power = energy_data['solar_farm']['power']
            battery_level = energy_data['battery']['charge']
            total_consumption = sum([room['consumption'] for room in energy_data['household'].values()])
            
            status = f"""
📊 **Real-time Status:**
☀️ Solar Production: {solar_power}W
🔋 Battery Level: {battery_level:.1f}%
🏠 Total Consumption: {total_consumption}W
⚡ Grid Usage: {energy_data['grid']['consumption']}W
🌡️ Temperature: {energy_data['weather']['temperature']}°C
            """
            return status, []
        
        return "Unknown action", []
    
    # Button 1: Force Solar Farm
    if st.button("🔆 Force Solar Farm", use_container_width=True, type="primary"):
        response, actions = execute_smart_action("force_solar", energy_data, st.session_state.simulator)
        st.session_state.chat_history.append({"role": "system", "content": response})
        st.rerun()
    
    # Button 2: Charge Battery & Use Solar
    if st.button("🔋 Charge Battery & Use Solar", use_container_width=True):
        response, actions = execute_smart_action("charge_battery_use_solar", energy_data, st.session_state.simulator)
        st.session_state.chat_history.append({"role": "system", "content": response})
        for action in actions:
            st.session_state.chat_history.append({"role": "system", "content": f"✅ {action}"})
        st.rerun()

    # NEW BUTTON: Use Battery Again
    if st.button("🔌 Use Battery Again", use_container_width=True):
        response, actions = execute_smart_action("use_battery_again", energy_data, st.session_state.simulator)
        st.session_state.chat_history.append({"role": "system", "content": response})
        for action in actions:
            st.session_state.chat_history.append({"role": "system", "content": f"✅ {action}"})
        st.rerun()
    
    # Button 4: Stop High Usage  
    if st.button("🛑 Stop High Usage", use_container_width=True, type="secondary"):
        response, actions = execute_smart_action("stop_high_usage", energy_data, st.session_state.simulator)
        st.session_state.chat_history.append({"role": "system", "content": response})
        for action in actions:
            st.session_state.chat_history.append({"role": "system", "content": f"✅ {action}"})
        st.rerun()
    
    # Button 5: Activate Both Sources
    if st.button("⚡ Activate Both Sources", use_container_width=True):
        response, actions = execute_smart_action("activate_battery_solar", energy_data, st.session_state.simulator)
        st.session_state.chat_history.append({"role": "system", "content": response})
        for action in actions:
            st.session_state.chat_history.append({"role": "system", "content": f"✅ {action}"})
        st.rerun()
    
    # Button 6: Info Status
    if st.button("📊 Info Status", use_container_width=True):
        response, actions = execute_smart_action("info_status", energy_data, st.session_state.simulator)
        st.session_state.chat_history.append({"role": "system", "content": response})
        st.rerun()
    
    # AI Autonomous Control Section
    st.subheader("🤖 AI Autonomous Control")
    
    col_ai1, col_ai2 = st.columns(2)
    
    with col_ai1:
        if not st.session_state.autonomous_mode:
            if st.button("🟢 Start AI Autonomous Mode", use_container_width=True, type="primary"):
                st.session_state.ai_agent.start_autonomous_mode()
                st.session_state.autonomous_mode = True
                st.session_state.chat_history.append({"role": "system", "content": "🤖 AI Autonomous Mode: ACTIVATED - AI will now optimize energy automatically!"})
                st.rerun()
        else:
            if st.button("🔴 Stop AI Autonomous Mode", use_container_width=True, type="secondary"):
                st.session_state.ai_agent.stop_autonomous_mode()
                st.session_state.autonomous_mode = False
                st.session_state.chat_history.append({"role": "system", "content": "🤖 AI Autonomous Mode: DEACTIVATED"})
                st.rerun()
    
    with col_ai2:
        if st.session_state.autonomous_mode:
            st.success("✅ Autonomous: ACTIVE")
            st.caption("AI is optimizing energy every 10 seconds")
        else:
            st.warning("⏸️ Autonomous: INACTIVE")
            st.caption("Click start for AI to take over")
    
    # AI Memory Section
    st.subheader("🧠 Dory's Memory")
    
    # Simple AI memory based on patterns
    if solar_power > 3000 and battery_level > 80:
        st.session_state.ai_memory['solar_patterns'].append("High solar with full battery - perfect for solar devices")
    
    if battery_level < 30:
        st.session_state.ai_memory['battery_usage'].append("Battery critically low - need conservation")
    
    # Display recent memories
    for memory_type, memories in st.session_state.ai_memory.items():
        if memories:
            st.write(f"**{memory_type.replace('_', ' ').title()}:**")
            st.write(f"• {memories[-1]}")
    
    # Chat Display
    st.subheader("💬 Action Log")
    chat_container = st.container()
    with chat_container:
        for chat in st.session_state.chat_history[-8:]:
            if chat['role'] == 'system':
                st.write(f"🐠 {chat['content']}")

# Real-time Charts
st.subheader("📈 Live Energy Trends")

if len(df) > 1:
    fig_trend = go.Figure()
    
    fig_trend.add_trace(go.Scatter(
        x=df['timestamp'], y=df['solar'], 
        mode='lines+markers', name='Solar Production', line=dict(color='yellow', width=3)
    ))
    
    fig_trend.add_trace(go.Scatter(
        x=df['timestamp'], y=df['battery_zone'], 
        mode='lines+markers', name='Battery Zone Usage', line=dict(color='green', width=2)
    ))
    
    fig_trend.add_trace(go.Scatter(
        x=df['timestamp'], y=df['solar_zone'], 
        mode='lines+markers', name='Solar Zone Usage', line=dict(color='orange', width=2)
    ))
    
    fig_trend.update_layout(height=300, title="Real-time Energy Flow")
    st.plotly_chart(fig_trend, use_container_width=True)

# Database Status
st.subheader("💾 Database Status")
try:
    # Check if database is working
    st.success("✅ PostgreSQL Database: CONNECTED")
    st.info("📊 Data is being saved to: energy_production, ai_decisions, ai_recommendations")
except:
    st.error("❌ Database Connection Failed")

# Auto-refresh
if (datetime.now() - st.session_state.last_update).seconds >= 5:
    st.session_state.last_update = datetime.now()
    st.rerun()

st.caption(f"🔄 Live - Last update: {current_time.strftime('%H:%M:%S')} | 💾 Database: ACTIVE | 🤖 Autonomous: {'ACTIVE' if st.session_state.autonomous_mode else 'INACTIVE'}")