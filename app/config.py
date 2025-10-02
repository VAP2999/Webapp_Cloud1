# # DATABASE_URL="postgresql+asyncpg://postgres:@localhost:5432/healthcheck_db"

# # APP_PORT = 8000


# import os

# # Always check TESTING environment variable
# TESTING = os.getenv('TESTING', '').lower() == 'true'

# if TESTING:
#     DATABASE_URL = 'postgresql+asyncpg://patelvanshi:@localhost:5432/test_webapp_db'
#     print("🧪 TEST MODE: Using test_webapp_db")
# else:
#     DATABASE_URL = os.getenv(
#         'DATABASE_URL',
#         'postgresql+asyncpg://patelvanshi:@localhost:5432/healthcheck_db'
#     )
#     print(" PRODUCTION MODE: Using healthcheck_db")

# APP_PORT = int(os.getenv('APP_PORT', '8000'))


import os

# Environment detection
TESTING = os.getenv('TESTING', '').lower() == 'true'
CI = os.getenv('CI', '').lower() == 'true'
GITHUB_ACTIONS = os.getenv('GITHUB_ACTIONS', '').lower() == 'true'

# If DATABASE_URL is explicitly set, use it (highest priority)
if os.getenv('DATABASE_URL'):
    DATABASE_URL = os.getenv('DATABASE_URL')
    print(f"🔧 Using explicit DATABASE_URL from environment")
# If in testing mode, use test database
elif TESTING:
    DATABASE_URL = 'postgresql+asyncpg://patelvanshi:@localhost:5432/test_webapp_db'
    print("🧪 TEST MODE: Using test_webapp_db")
# If in CI but not testing mode (for database failure tests)
elif CI or GITHUB_ACTIONS:
    DATABASE_URL = os.getenv(
        'DATABASE_URL',
        'postgresql+asyncpg://patelvanshi:@localhost:5432/healthcheck_db'
    )
    print("🔨 CI MODE: Using healthcheck_db")
# Production/local development
else:
    DATABASE_URL = 'postgresql+asyncpg://patelvanshi:@localhost:5432/healthcheck_db'
    print("📦 PRODUCTION MODE: Using healthcheck_db")

APP_PORT = int(os.getenv('APP_PORT', '8000'))

# Debug info (remove in production if sensitive)
if os.getenv('DEBUG_CONFIG', '').lower() == 'true':
    print(f"Debug Config:")
    print(f"  TESTING: {TESTING}")
    print(f"  CI: {CI}")
    print(f"  GITHUB_ACTIONS: {GITHUB_ACTIONS}")
    print(f"  DATABASE_URL: {DATABASE_URL}")
    print(f"  APP_PORT: {APP_PORT}")