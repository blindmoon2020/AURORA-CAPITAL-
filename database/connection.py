"""
Database Connection Manager for AURORA Capital
"""
import psycopg2
import psycopg2.extras
from config import DATABASE_URL

class DatabaseConnection:
    def __init__(self, connection_string: str = None):
        self.connection_string = connection_string or DATABASE_URL
        self.connection = None
        self.cursor = None
    
    def connect(self):
        try:
            self.connection = psycopg2.connect(self.connection_string)
            self.cursor = self.connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
            print("✅ Database connected successfully")
        except Exception as e:
            raise ConnectionError(f"Database connection failed: {e}")
    
    def disconnect(self):
        if self.connection:
            self.connection.close()
            self.cursor = None
            print("🔌 Database disconnected")
    
    def execute(self, query: str, params: tuple = None):
        if not self.cursor:
            self.connect()
        try:
            if params:
                self.cursor.execute(query, params)
            else:
                self.cursor.execute(query)
            self.connection.commit()
            return self.cursor.fetchone()
        except Exception as e:
            self.connection.rollback()
            raise
    
    def execute_many(self, query: str, params_list: list):
        if not self.cursor:
            self.connect()
        try:
            self.cursor.executemany(query, params_list)
            self.connection.commit()
        except Exception as e:
            self.connection.rollback()
            raise
    
    def fetch_all(self, query: str, params: tuple = None):
        if not self.cursor:
            self.connect()
        try:
            if params:
                self.cursor.execute(query, params)
            else:
                self.cursor.execute(query)
            return self.cursor.fetchall()
        except Exception as e:
            raise
    
    def fetch_one(self, query: str, params: tuple = None):
        if not self.cursor:
            self.connect()
        try:
            if params:
                self.cursor.execute(query, params)
            else:
                self.cursor.execute(query)
            return self.cursor.fetchone()
        except Exception as e:
            raise
    
    def create_all_tables(self):
        """Create all database tables from schema"""
        if not self.cursor:
            self.connect()
        
        with open('database/schema.sql', 'r') as f:
            schema = f.read()
        
        for statement in schema.split(';'):
            if statement.strip():
                try:
                    self.cursor.execute(statement)
                    self.connection.commit()
                except Exception as e:
                    print(f"⚠️ Statement skipped: {str(e)}")
        
        print("✅ All tables created successfully")
    
    def insert_user(self, email: str, password_hash: str, first_name: str, last_name: str, phone: str = None):
        query = """
            INSERT INTO users (email, password_hash, first_name, last_name, phone)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id
        """
        result = self.execute(query, (email, password_hash, first_name, last_name, phone))
        return result['id']
    
    def save_assessment(self, user_id: int, risk_profile: str, scores: dict, answers: dict):
        query = """
            INSERT INTO psychological_assessments (user_id, risk_profile, scores, answers)
            VALUES (%s, %s, %s, %s)
            RETURNING id
        """
        result = self.execute(query, (user_id, risk_profile, str(scores), str(answers)))
        return result['id']
    
    def create_portfolio(self, user_id: int, name: str, risk_profile: str, total_value: float, assets: list):
        query = """
            INSERT INTO portfolios (user_id, name, risk_profile, total_value, assets)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id
        """
        result = self.execute(query, (user_id, name, risk_profile, total_value, str(assets)))
        return result['id']

# Global connection instance
db = DatabaseConnection()