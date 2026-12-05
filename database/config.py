"""
Database Configuration for AURORA Capital
"""
import os
from dotenv import load_dotenv

load_dotenv()

# PostgreSQL Connection
DATABASE_URL = os.getenv(
    'DATABASE_URL',
    'postgresql://aurora:aurora_secret@localhost:5432/aurora_capital'
)

# Redis Cache
REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379/0')

# Connection Pool Settings
POOL_SIZE = 20
MAX_OVERFLOW = 10
POOL_TIMEOUT = 30
POOL_RECYCLE = 3600  # 1 hour

# Backup Settings
BACKUP_ENABLED = True
BACKUP_SCHEDULE = '0 3 * * *'  # Daily at 3 AM
BACKUP_RETENTION = 30  # days

# Security
DB_ENCRYPTION = 'aes-256-gcm'
DB_SSL = True