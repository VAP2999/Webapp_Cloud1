import os

TEST_DATABASE_URL = os.getenv('TEST_DATABASE_URL', 'postgresql+asyncpg://patelvanshi:@localhost:5432/test_webapp_db')
APP_PORT = int(os.getenv('APP_PORT', '8000'))

if 'pytest' in os.environ.get('_', '') or os.environ.get('TESTING') == 'true':
    DATABASE_URL = TEST_DATABASE_URL
else:
    DATABASE_URL = os.getenv('DATABASE_URL', 'postgresql+asyncpg://patelvanshi:@localhost:5432/healthcheck_db')