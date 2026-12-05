"""
AURORA Capital - Database Connection
"""
import psycopg2
import os
from datetime import datetime

# Database config (from environment or defaults)
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'port': os.getenv('DB_PORT', '5432'),
    'database': os.getenv('DB_NAME', 'aurora_capital'),
    'user': os.getenv('DB_USER', 'postgres'),
    'password': os.getenv('DB_PASSWORD', 'aurora123')
}

class DatabaseConnection:
    """Database connection manager with connection pooling"""
    
    @classmethod
    def get_connection(cls):
        """Get a database connection"""
        try:
            conn = psycopg2.connect(**DB_CONFIG)
            return conn
        except Exception as e:
            raise ConnectionError(f"Failed to connect to database: {e}")
    
    @classmethod
    def create_table(cls, table_sql: str):
        """Create a single table"""
        conn = cls.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(table_sql)
            conn.commit()
            print(f"✅ Table created successfully")
        except Exception as e:
            conn.rollback()
            raise Exception(f"Failed to create table: {e}")
        finally:
            conn.close()
    
    @classmethod
    def create_all_tables(cls):
        """Create all tables from schema.sql"""
        schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')
        with open(schema_path, 'r') as f:
            schema_sql = f.read()
        
        conn = cls.get_connection()
        try:
            cursor = conn.cursor()
            for statement in schema_sql.split(';'):
                if statement.strip():
                    cursor.execute(statement)
            conn.commit()
            print("✅ All tables created successfully")
        except Exception as e:
            conn.rollback()
            raise Exception(f"Failed to create tables: {e}")
        finally:
            conn.close()
    
    @classmethod
    def insert_user(cls, email, password_hash, first_name, last_name):
        """Insert a new user"""
        conn = cls.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO users (email, password_hash, first_name, last_name)
                VALUES (%s, %s, %s, %s)
                RETURNING id
            """, (email, password_hash, first_name, last_name))
            user_id = cursor.fetchone()[0]
            conn.commit()
            return user_id
        except Exception as e:
            conn.rollback()
            raise Exception(f"Failed to insert user: {e}")
        finally:
            conn.close()
    
    @classmethod
    def save_assessment(cls, user_id, risk_profile, scores):
        """Save psychological assessment results"""
        conn = cls.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO psychological_assessments 
                (user_id, risk_profile, cognitive_bias_scores, big_five_scores,
                 risk_tolerance_score, social_influence_score, 
                 investment_profile_score, life_stage, investor_archetype, answers)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (user_id, risk_profile, scores.get('cognitive_bias'),
                  scores.get('big_five'), scores.get('risk_tolerance'),
                  scores.get('social_influence'), scores.get('investment_profile'),
                  scores.get('life_stage'), scores.get('archetype'), scores.get('answers')))
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise Exception(f"Failed to save assessment: {e}")
        finally:
            conn.close()
    
    @classmethod
    def create_portfolio(cls, user_id, name, risk_profile, total_value):
        """Create a new portfolio"""
        conn = cls.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO portfolios (user_id, name, risk_profile, total_value)
                VALUES (%s, %s, %s, %s)
                RETURNING id
            """, (user_id, name, risk_profile, total_value))
            portfolio_id = cursor.fetchone()[0]
            conn.commit()
            return portfolio_id
        except Exception as e:
            conn.rollback()
            raise Exception(f"Failed to create portfolio: {e}")
        finally:
            conn.close()

# Test connection
if __name__ == '__main__':
    try:
        DatabaseConnection.create_all_tables()
    except Exception as e:
        print(f"Database connection error: {e}")
        print("Make sure PostgreSQL is running and database 'aurora_capital' exists")
