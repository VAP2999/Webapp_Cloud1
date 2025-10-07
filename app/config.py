############################################################################################

import os
from pathlib import Path

# Try to load .env file if python-dotenv is available
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent.parent / '.env'
    if env_path.exists():
        load_dotenv(env_path)
        print(f"📁 Loaded environment from: {env_path}")
except ImportError:
    print("python-dotenv not available, using system environment variables")

# Always check TESTING environment variable
TESTING = os.getenv('TESTING', '').lower() == 'true'

if TESTING:
    # Test database - use environment variables (no hardcoded defaults!)
    db_user = os.getenv('TEST_DB_USER')
    db_password = os.getenv('TEST_DB_PASSWORD', '')
    db_name = os.getenv('TEST_DB_NAME')
    
    if not all([db_user, db_name]):
        raise ValueError(
            "Missing required test database credentials. "
            "Set TEST_DB_USER and TEST_DB_NAME in .env file."
        )
    
    DATABASE_URL = f'postgresql+asyncpg://{db_user}:{db_password}@localhost:5432/{db_name}'
    print(f"TEST MODE: Using {db_name}")
else:
    # Production database - must use environment variables
    db_user = os.getenv('DB_USER')
    db_password = os.getenv('DB_PASSWORD')
    db_host = os.getenv('DB_HOST', 'localhost')
    db_port = os.getenv('DB_PORT', '5432')
    db_name = os.getenv('DB_NAME')
    
    if not all([db_user, db_password, db_name]):
        raise ValueError(
            "Missing required database credentials. "
            "Set DB_USER, DB_PASSWORD, and DB_NAME in .env file."
        )
    
    DATABASE_URL = f'postgresql+asyncpg://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}'
    print(f"PRODUCTION MODE: Using {db_name}")

APP_PORT = int(os.getenv('APP_PORT', '8000'))