print("🚀 Eco-Orchestrator AI - Installation Test")

try:
    import streamlit
    import plotly
    import pandas
    print("✅ All dependencies installed!")
except ImportError as e:
    print(f"❌ Missing: {e}")