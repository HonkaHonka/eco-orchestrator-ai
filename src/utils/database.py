import psycopg2
import os
from datetime import datetime

class EnergyDatabase:
    def __init__(self):
        try:
            self.connection = psycopg2.connect(
                host=os.getenv('DB_HOST', 'localhost'),
                database=os.getenv('DB_NAME', 'eco_orchestrator'),
                user=os.getenv('DB_USER', 'postgres'),
                password=os.getenv('DB_PASSWORD', 'aze123'),
                port=os.getenv('DB_PORT', '5432')
            )
            self._create_tables()
            print("✅ Database connected successfully")
        except Exception as e:
            print(f"❌ Database connection failed: {e}")
            self.connection = None
    
    def _create_tables(self):
        """Create necessary tables if they don't exist"""
        if not self.connection:
            return
            
        cursor = self.connection.cursor()
        
        # Energy production table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS energy_production (
                id SERIAL PRIMARY KEY,
                timestamp TIMESTAMP DEFAULT NOW(),
                solar_production_kw DECIMAL,
                battery_level_percent DECIMAL,
                grid_usage_w DECIMAL,
                solar_utilization_percent DECIMAL
            )
        """)
        
        # AI decisions table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ai_decisions (
                id SERIAL PRIMARY KEY,
                timestamp TIMESTAMP DEFAULT NOW(),
                action_taken VARCHAR(255),
                reason VARCHAR(500),
                solar_before DECIMAL,
                battery_before DECIMAL,
                solar_after DECIMAL,
                battery_after DECIMAL
            )
        """)
        
        # AI recommendations table (for your existing code)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ai_recommendations (
                id SERIAL PRIMARY KEY,
                timestamp TIMESTAMP DEFAULT NOW(),
                recommendation_text TEXT,
                priority VARCHAR(50)
            )
        """)
        
        self.connection.commit()
        print("✅ Database tables created/verified")
    
    def save_energy_data(self, energy_data):
        """Save energy data to database - matches your existing function call"""
        if not self.connection:
            return
            
        try:
            solar_production = energy_data['solar_farm']['power']
            battery_level = energy_data['battery']['charge']
            grid_usage = energy_data['grid']['consumption']
            
            # Calculate solar utilization
            solar_available = solar_production
            solar_used = energy_data.get('energy_sources', {}).get('solar_allocated', 0)
            solar_utilization = (solar_used / solar_available * 100) if solar_available > 0 else 0
            
            cursor = self.connection.cursor()
            cursor.execute("""
                INSERT INTO energy_production 
                (solar_production_kw, battery_level_percent, grid_usage_w, solar_utilization_percent)
                VALUES (%s, %s, %s, %s)
            """, (solar_production, battery_level, grid_usage, solar_utilization))
            self.connection.commit()
        except Exception as e:
            print(f"❌ Error saving energy data: {e}")
    
    def save_ai_recommendation(self, recommendation_text, priority):
        """Save AI recommendations to database - matches your existing function call"""
        if not self.connection:
            return
            
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                INSERT INTO ai_recommendations (recommendation_text, priority)
                VALUES (%s, %s)
            """, (recommendation_text, priority))
            self.connection.commit()
        except Exception as e:
            print(f"❌ Error saving AI recommendation: {e}")
    
    def save_ai_decision(self, action, reason, solar_before, battery_before, solar_after, battery_after):
        """Save AI autonomous decisions to database"""
        if not self.connection:
            return
            
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                INSERT INTO ai_decisions 
                (action_taken, reason, solar_before, battery_before, solar_after, battery_after)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (action, reason, solar_before, battery_before, solar_after, battery_after))
            self.connection.commit()
        except Exception as e:
            print(f"❌ Error saving AI decision: {e}")
    
    def get_recent_decisions(self, limit=5):
        """Get the most recent decisions made by the AI."""
        if not self.connection:
            return []
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                SELECT timestamp, action_taken, reason
                FROM ai_decisions
                ORDER BY timestamp DESC
                LIMIT %s
            """, (limit,))
            return cursor.fetchall()
        except Exception as e:
            print(f"❌ Error getting recent AI decisions: {e}")
            return []

    def get_latest_energy_data(self):
        """Get latest energy data from database - MODIFIED to return a dictionary"""
        if not self.connection:
            return None
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                SELECT timestamp, solar_production_kw, battery_level_percent, grid_usage_w, solar_utilization_percent
                FROM energy_production 
                ORDER BY timestamp DESC LIMIT 1
            """)
            record = cursor.fetchone()
            if record:
                # Return data as a more usable dictionary
                return {
                    "timestamp": record[0],
                    "solar_production": record[1],
                    "battery_level": record[2],
                    "grid_usage": record[3],
                    "solar_utilization": record[4]
                }
            return None
        except Exception as e:
            print(f"❌ Error getting latest energy data: {e}")
            return None