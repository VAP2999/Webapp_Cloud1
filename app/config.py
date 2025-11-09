import os
from pathlib import Path

# SystemD already loads EnvironmentFile, but we'll also try dotenv for local dev
try:
    from dotenv import load_dotenv
    # Try multiple possible .env locations
    possible_paths = [
        Path('/opt/csye6225/webapp/.env'),  # SystemD/Production location
        Path(__file__).parent.parent / '.env',  # Relative to config.py
        Path.cwd() / '.env',  # Current working directory
    ]
    
    for env_path in possible_paths:
        if env_path.exists():
            load_dotenv(env_path)
            print(f"🔧 Loaded environment from: {env_path}")
            break
    else:
        print("No .env file found, using system environment variables")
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
    db_host = os.getenv('DB_HOST')  # NO DEFAULT - must be set!
    db_port = os.getenv('DB_PORT', '5432')
    db_name = os.getenv('DB_NAME')
    
    # Debug output
    print(f"DEBUG: DB_HOST = {db_host}")
    print(f"DEBUG: DB_NAME = {db_name}")
    print(f"DEBUG: DB_USER = {db_user}")
    
    if not all([db_user, db_password, db_name, db_host]):
        raise ValueError(
            "Missing required database credentials. "
            f"DB_USER={db_user}, DB_NAME={db_name}, DB_HOST={db_host}. "
            "All must be set in environment or .env file."
        )
    # Add SSL for remote databases (RDS), not localhost
    ssl_param = "" if db_host in ["localhost", "127.0.0.1"] else "?ssl=require"
    DATABASE_URL = f'postgresql+asyncpg://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}{ssl_param}'
    print(f"PRODUCTION MODE: Using {db_name} at {db_host}")

# Application settings
APP_PORT = int(os.getenv('APP_PORT', '3000'))

# S3 Configuration
S3_ENABLED = os.getenv('S3_ENABLED', 'true').lower() == 'true'
S3_BUCKET_NAME = os.getenv('S3_BUCKET_NAME', '')

if S3_ENABLED and not S3_BUCKET_NAME and not TESTING:
    print(" WARNING: S3 is enabled but S3_BUCKET_NAME is not set")


# Existing imports and config...

# StatsD Configuration for CloudWatch Metrics
STATSD_HOST = os.getenv("STATSD_HOST", "localhost")
STATSD_PORT = int(os.getenv("STATSD_PORT", "8125"))
STATSD_PREFIX = os.getenv("STATSD_PREFIX", "webapp")

# Logging Configuration
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE = os.getenv("LOG_FILE", "/var/log/webapp/app.log")


# NEW: SNS Configuration for Assignment 9
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
SNS_TOPIC_ARN = os.getenv("SNS_TOPIC_ARN", "")

print(f"📧 SNS Configuration:")
print(f"   AWS_REGION: {AWS_REGION}")
print(f"   SNS_TOPIC_ARN: {'SET' if SNS_TOPIC_ARN else 'NOT SET'}")