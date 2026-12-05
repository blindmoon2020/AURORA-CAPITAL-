"""
AURORA Capital - Professional Database Connection Manager
With Connection Pooling, Backup, and Redis Cache
"""
import psycopg2
import psycopg2.pool
import psycopg2.extras
import redis
import logging
import os
import shutil
from datetime import datetime
from typing import Dict, List, Optional, Any
from contextlib import contextmanager

from .config import (
    DATABASE_URL, REDIS_URL, 
    POOL_SIZE, MAX_OVERFLOW, POOL_TIMEOUT, POOL_RECYCLE
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DatabaseConnection:
    def __init__(self, connection_string: str = None):
        self.connection_string = connection_string or DATABASE_URL
        self.pool = None
        self.redis = None
        self._init_pool()
        self._init_redis()

    def _init_pool(self):
        """Initialize connection pool"""
        try:
            self.pool = psycopg2.pool.ThreadedConnectionPool(
                minconn=5,
                maxconn=POOL_SIZE,
                dsn=self.connection_string,
                keepalives=1,
                keepalives_idle=30,
                keepalives_interval=10,
                keepalives_count=5
            )
            logger.info("✅ Connection pool initialized")
        except Exception as e:
            logger.error(f"❌ Connection pool failed: {e}")
            self.pool = None

    def _init_redis(self):
        """Initialize Redis cache"""
        try:
            self.redis = redis.from_url(
                REDIS_URL,
                decode_responses=True,
                socket_timeout=5,
                socket_connect_timeout=5
            )
            self.redis.ping()
            logger.info("✅ Redis cache connected")
        except Exception as e:
            logger.warning(f"⚠️ Redis not available: {e}")
            self.redis = None

    @contextmanager
    def get_connection(self):
        """Get connection from pool"""
        if not self.pool:
            raise ConnectionError("Connection pool not initialized")
        
        conn = self.pool.getconn()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            self.pool.putconn(conn)

    def execute(self, query: str, params: tuple = None) -> Optional[Dict]:
        """Execute single query"""
        with self.get_connection() as conn:
            cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
            try:
                if params:
                    cursor.execute(query, params)
                else:
                    cursor.execute(query)
                return cursor.fetchone()
            except Exception as e:
                logger.error(f"Query failed: {e}")
                raise

    def execute_many(self, query: str, params_list: list):
        """Execute multiple queries"""
        with self.get_connection() as conn:
            cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
            try:
                cursor.executemany(query, params_list)
            except Exception as e:
                logger.error(f"Executemany failed: {e}")
                raise

    def fetch_all(self, query: str, params: tuple = None) -> List[Dict]:
        """Fetch all rows"""
        with self.get_connection() as conn:
            cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
            try:
                if params:
                    cursor.execute(query, params)
                else:
                    cursor.execute(query)
                return cursor.fetchall()
            except Exception as e:
                logger.error(f"Fetchall failed: {e}")
                raise

    def fetch_one(self, query: str, params: tuple = None) -> Optional[Dict]:
        """Fetch single row"""
        with self.get_connection() as conn:
            cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
            try:
                if params:
                    cursor.execute(query, params)
                else:
                    cursor.execute(query)
                return cursor.fetchone()
            except Exception as e:
                logger.error(f"Fetchone failed: {e}")
                raise

    # === Cache Operations ===
    def cache_get(self, key: str) -> Optional[Any]:
        """Get from Redis cache"""
        if not self.redis:
            return None
        try:
            data = self.redis.get(f"aurora:{key}")
            if data:
                return data
        except Exception as e:
            logger.warning(f"Cache get failed: {e}")
        return None

    def cache_set(self, key: str, value: Any, ttl: int = 300):
        """Set in Redis cache"""
        if not self.redis:
            return
        try:
            self.redis.setex(f"aurora:{key}", ttl, str(value))
        except Exception as e:
            logger.warning(f"Cache set failed: {e}")

    def cache_delete(self, key: str):
        """Delete from cache"""
        if not self.redis:
            return
        try:
            self.redis.delete(f"aurora:{key}")
        except Exception as e:
            logger.warning(f"Cache delete failed: {e}")

    # === Backup Operations ===
    def create_backup(self, backup_dir: str = "backups") -> str:
        """Create database backup"""
        os.makedirs(backup_dir, exist_ok=True)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_file = f"{backup_dir}/aurora_backup_{timestamp}.sql"
        
        try:
            with open(backup_file, 'w') as f:
                # Export all tables
                tables = self.get_all_tables()
                for table in tables:
                    data = self.fetch_all(f"SELECT * FROM {table}")
                    if data:
                        f.write(f"--- TABLE: {table} ---\n")
                        for row in data:
                            f.write(str(row) + "\n")
            
            logger.info(f"✅ Backup created: {backup_file}")
            return backup_file
        except Exception as e:
            logger.error(f"❌ Backup failed: {e}")
            raise

    def get_all_tables(self) -> List[str]:
        """Get all table names"""
        query = """
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
        """
        results = self.fetch_all(query)
        return [r['table_name'] for r in results]

    def cleanup_old_backups(self, days: int = 30):
        """Delete old backups"""
        import glob
        pattern = "backups/aurora_backup_*.sql"
        files = glob.glob(pattern)
        for f in files:
            age = datetime.now() - datetime.fromtimestamp(os.path.getmtime(f))
            if age.days > days:
                os.remove(f)
                logger.info(f"🗑️ Deleted old backup: {f}")

    # === Database Operations ===
    def create_all_tables(self):
        """Create all tables from schema"""
        with open('database/schema.sql', 'r') as f:
            schema = f.read()
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            for statement in schema.split(';'):
                if statement.strip():
                    try:
                        cursor.execute(statement)
                    except Exception as e:
                        logger.warning(f"Statement skipped: {e}")

    def insert_user(self, email: str, password_hash: str, first_name: str, last_name: str, phone: str = None) -> int:
        """Insert new user"""
        query = """
            INSERT INTO users (email, password_hash, first_name, last_name, phone)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id
        """
        result = self.execute(query, (email, password_hash, first_name, last_name, phone))
        return result['id']

    def save_assessment(self, user_id: int, risk_profile: str, scores: dict, answers: dict) -> int:
        """Save psychological assessment"""
        query = """
            INSERT INTO psychological_assessments (user_id, risk_profile, scores, answers)
            VALUES (%s, %s, %s, %s)
            RETURNING id
        """
        result = self.execute(query, (user_id, risk_profile, str(scores), str(answers)))
        return result['id']

    def create_portfolio(self, user_id: int, name: str, risk_profile: str, total_value: float, assets: list) -> int:
        """Create portfolio"""
        query = """
            INSERT INTO portfolios (user_id, name, risk_profile, total_value, assets)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id
        """
        result = self.execute(query, (user_id, name, risk_profile, total_value, str(assets)))
        return result['id']

    def close(self):
        """Close all connections"""
        if self.pool:
            self.pool.closeall()
            logger.info("🔌 Connection pool closed")
        if self.redis:
            self.redis.close()
            logger.info("🔌 Redis closed")

# Global instance
db = DatabaseConnection()