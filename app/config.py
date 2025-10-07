############################################################################################

import os
from pathlib import Path

IS_CI = os.getenv('CI', '').lower() == 'true'

# Try to load .env file if python-dotenv is available
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent.parent / '.env'
    if env_path.exists():
        load_dotenv(env_path)
        print(f"📁 Loaded environment from: {env_path}")
except ImportError:
    # python-dotenv not installed, rely on system environment variables
    print(" python-dotenv not available, using system environment variables")

# Always check TESTING environment variable
TESTING = os.getenv('TESTING', '').lower() == 'true'

if TESTING:
    # Test database - use your local credentials
    db_user = os.getenv('TEST_DB_USER', 'patelvanshi')
    db_password = os.getenv('TEST_DB_PASSWORD', '')
    db_name = os.getenv('TEST_DB_NAME', 'test_webapp_db')
    DATABASE_URL = f'postgresql+asyncpg://{db_user}:{db_password}@localhost:5432/{db_name}'
    print(f" TEST MODE: Using {db_name}")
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
            "Set DB_USER, DB_PASSWORD, and DB_NAME environment variables."
        )
    
    DATABASE_URL = f'postgresql+asyncpg://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}'
    print(f"🚀 PRODUCTION MODE: Using {db_name} database")

APP_PORT = int(os.getenv('APP_PORT', '8000'))