# DATABASE_URL="postgresql+asyncpg://postgres:@localhost:5432/healthcheck_db"

# APP_PORT = 8000


import os

# Always check TESTING environment variable
TESTING = os.getenv('TESTING', '').lower() == 'true'

if TESTING:
    DATABASE_URL = 'postgresql+asyncpg://patelvanshi:@localhost:5432/test_webapp_db'
    print("🧪 TEST MODE: Using test_webapp_db")
else:
    DATABASE_URL = os.getenv(
        'DATABASE_URL',
        'postgresql+asyncpg://patelvanshi:@localhost:5432/healthcheck_db'
    )
    print("🚀 PRODUCTION MODE: Using healthcheck_db")

APP_PORT = int(os.getenv('APP_PORT', '8000'))