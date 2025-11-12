import pytest
import requests
import os
import random
import string
from typing import Dict, Any, Tuple
import time
import logging
import psycopg2

# Configure logging for tests
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Test configuration
BASE_URL = os.getenv('API_BASE_URL', 'http://localhost:8000')
API_TIMEOUT = int(os.getenv('API_TIMEOUT', '10'))
MAX_RETRIES = int(os.getenv('MAX_RETRIES', '3'))

# Database configuration - handle both local and CI environments
DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_PORT = os.getenv('DB_PORT', '5432')
DB_USER = os.getenv('DB_USER', 'patelvanshi')
DB_PASSWORD = os.getenv('DB_PASSWORD', '')  # Empty for local, 'postgres' for CI
DB_NAME = os.getenv('DB_NAME', 'test_webapp_db')

# API endpoints
ENDPOINTS = {
    'health': '/healthz',
    'user': '/v1/user',
    'product': '/v1/product'
}

# Database cleanup fixture - runs once for entire test session
@pytest.fixture(scope="session", autouse=True)
def setup_test_database():
    """Setup and teardown test database - runs automatically"""
    logger.info("=" * 60)
    logger.info("TEST SESSION STARTING")
    logger.info("=" * 60)
    
    # Before all tests
    yield
    
    # After all tests - cleanup
    logger.info("=" * 60)
    logger.info("CLEANING UP TEST DATABASE")
    logger.info("=" * 60)
    try:
        # Connect with password if provided (for CI), without if empty (for local)
        if DB_PASSWORD:
            conn = psycopg2.connect(
                host=DB_HOST,
                port=DB_PORT,
                database=DB_NAME,
                user=DB_USER,
                password=DB_PASSWORD
            )
        else:
            conn = psycopg2.connect(
                host=DB_HOST,
                port=DB_PORT,
                database=DB_NAME,
                user=DB_USER
            )
        
        conn.autocommit = True
        cursor = conn.cursor()
        
        # Truncate all tables in correct order (respecting foreign keys)
        cursor.execute("TRUNCATE TABLE products CASCADE;")
        cursor.execute("TRUNCATE TABLE users CASCADE;")
        cursor.execute("TRUNCATE TABLE health_checks CASCADE;")
        
        # Show final counts
        cursor.execute("SELECT COUNT(*) FROM users")
        user_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM products")
        product_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM health_checks")
        health_count = cursor.fetchone()[0]
        
        logger.info(f"Final counts - Users: {user_count}, Products: {product_count}, Health checks: {health_count}")
        logger.info("Test database cleaned successfully")
        
        cursor.close()
        conn.close()
    except Exception as e:
        logger.warning(f"Could not clean test database (this is OK in CI): {e}")

# Test data generators
def generate_random_email() -> str:
    """Generate a random valid email address for testing"""
    username = ''.join(random.choices(string.ascii_lowercase + string.digits, k=8))
    return f"test.{username}@example.com"

def generate_valid_password() -> str:
    """Generate a valid password meeting all requirements"""
    # Password must have: uppercase, lowercase, digit, special char, min 8 chars
    password = (
        random.choice(string.ascii_uppercase) +
        random.choice(string.ascii_lowercase) +
        random.choice(string.digits) +
        random.choice('!@#$%^&*(),.?":{}|<>') +
        ''.join(random.choices(string.ascii_letters + string.digits, k=4))
    )
    return password

def generate_valid_name() -> str:
    """Generate a valid name (letters, hyphens, apostrophes only)"""
    base_name = ''.join(random.choices(string.ascii_letters, k=random.randint(3, 10)))
    return base_name.capitalize()

def generate_random_sku() -> str:
    """Generate a random SKU for products"""
    return f"SKU-{random.choice(string.ascii_uppercase)}-{''.join(random.choices(string.ascii_uppercase + string.digits, k=6))}"

def generate_random_string(length: int = 10) -> str:
    """Generate random alphanumeric string"""
    return ''.join(random.choices(string.ascii_letters + string.digits, k=length))

# Pytest fixtures

@pytest.fixture(scope="session")
def base_url():
    """Base URL for the API"""
    return BASE_URL

@pytest.fixture(scope="session")
def api_client():
    """HTTP client with default configuration"""
    session = requests.Session()
    session.timeout = API_TIMEOUT
    session.headers.update({
        'Content-Type': 'application/json',
        'Accept': 'application/json'
    })
    return session

@pytest.fixture
def valid_user_data() -> Dict[str, Any]:
    """Generate valid user data for testing"""
    return {
        "username": generate_random_email(),
        "password": generate_valid_password(),
        "first_name": generate_valid_name(),
        "last_name": generate_valid_name()
    }

@pytest.fixture
def valid_product_data() -> Dict[str, Any]:
    """Generate valid product data for testing"""
    return {
        "name": f"Test Product {generate_random_string(5)}",
        "description": "Test product description for integration testing",
        "sku": generate_random_sku(),
        "manufacturer": "Test Manufacturer Inc.",
        "quantity": random.randint(1, 100)
    }

@pytest.fixture
def created_user(api_client, base_url, valid_user_data) -> Dict[str, Any]:
    """Create a test user and return user data with credentials"""
    response = api_client.post(f"{base_url}{ENDPOINTS['user']}", json=valid_user_data)
    assert response.status_code == 201
    
    user_info = response.json()
    user_info.update({
        'password': valid_user_data['password']  # Add password for auth
    })
    
    # ⭐ NEW: Auto-verify user in test environment
    try:
        if DB_PASSWORD:
            conn = psycopg2.connect(
                host=DB_HOST,
                port=DB_PORT,
                database=DB_NAME,
                user=DB_USER,
                password=DB_PASSWORD
            )
        else:
            conn = psycopg2.connect(
                host=DB_HOST,
                port=DB_PORT,
                database=DB_NAME,
                user=DB_USER
            )
        
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE users SET email_verified = 'true', verification_token = NULL, verification_token_expiry = NULL WHERE email = %s",
            (user_info['username'],)
        )
        conn.commit()
        cursor.close()
        conn.close()
        
        logger.info(f"✅ Auto-verified test user: {user_info['username']}")
    except Exception as e:
        logger.warning(f"⚠️ Could not auto-verify user (tests may fail): {e}")
    
    yield user_info

@pytest.fixture
def another_user(api_client, base_url) -> Dict[str, Any]:
    """Create another test user for authorization tests"""
    user_data = {
        "username": generate_random_email(),
        "password": generate_valid_password(),
        "first_name": generate_valid_name(),
        "last_name": generate_valid_name()
    }
    
    response = api_client.post(f"{base_url}{ENDPOINTS['user']}", json=user_data)
    assert response.status_code == 201
    
    user_info = response.json()
    user_info.update({
        'password': user_data['password']
    })
    
    # ⭐ NEW: Auto-verify this user too
    try:
        if DB_PASSWORD:
            conn = psycopg2.connect(
                host=DB_HOST,
                port=DB_PORT,
                database=DB_NAME,
                user=DB_USER,
                password=DB_PASSWORD
            )
        else:
            conn = psycopg2.connect(
                host=DB_HOST,
                port=DB_PORT,
                database=DB_NAME,
                user=DB_USER
            )
        
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE users SET email_verified = 'true', verification_token = NULL, verification_token_expiry = NULL WHERE email = %s",
            (user_info['username'],)
        )
        conn.commit()
        cursor.close()
        conn.close()
        
        logger.info(f"✅ Auto-verified test user: {user_info['username']}")
    except Exception as e:
        logger.warning(f"⚠️ Could not auto-verify user: {e}")
    
    return user_info

@pytest.fixture
def user_auth(created_user) -> Tuple[str, str]:
    """Return authentication credentials for created user"""
    return (created_user['username'], created_user['password'])

@pytest.fixture
def authenticated_client(api_client, user_auth):
    """HTTP client with authentication"""
    username, password = user_auth
    api_client.auth = (username, password)
    yield api_client
    api_client.auth = None  # Clean up auth

@pytest.fixture
def created_product(authenticated_client, base_url, valid_product_data, created_user) -> Dict[str, Any]:
    """Create a test product and return product data"""
    response = authenticated_client.post(f"{base_url}{ENDPOINTS['product']}", json=valid_product_data)
    assert response.status_code == 201
    
    product_info = response.json()
    yield product_info
    
    # Cleanup: delete the product (best effort)
    try:
        authenticated_client.delete(f"{base_url}{ENDPOINTS['product']}/{product_info['id']}")
    except Exception as e:
        logger.warning(f"Failed to cleanup product {product_info['id']}: {e}")

# Test utilities

def wait_for_response(func, *args, max_retries=MAX_RETRIES, delay=1, **kwargs):
    """Retry a function call with exponential backoff"""
    for attempt in range(max_retries):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            if attempt == max_retries - 1:
                raise
            logger.warning(f"Attempt {attempt + 1} failed: {e}. Retrying in {delay} seconds...")
            time.sleep(delay)
            delay *= 2

def assert_response_time(response, max_time_seconds=5):
    """Assert that response time is within acceptable limits"""
    response_time = response.elapsed.total_seconds()
    assert response_time < max_time_seconds, f"Response time {response_time}s exceeded {max_time_seconds}s"

def assert_json_structure(data, expected_keys, optional_keys=None):
    """Assert that JSON response has expected structure"""
    optional_keys = optional_keys or []
    
    # Check required keys are present
    for key in expected_keys:
        assert key in data, f"Required key '{key}' missing from response"
    
    # Check no unexpected keys (unless they're in optional)
    all_expected = set(expected_keys + optional_keys)
    actual_keys = set(data.keys())
    unexpected = actual_keys - all_expected
    
    assert not unexpected, f"Unexpected keys in response: {unexpected}"

def assert_user_response_structure(data):
    """Assert user response has correct structure"""
    # ⭐ UPDATED: Added 'email_verified' to required keys
    required_keys = ['id', 'username', 'first_name', 'last_name', 
                     'account_created', 'account_updated', 'email_verified']
    forbidden_keys = ['password', 'verification_token', 'verification_token_expiry']  # Should never be in response
    
    assert_json_structure(data, required_keys)
    
    for key in forbidden_keys:
        assert key not in data, f"Forbidden key '{key}' found in user response"

def assert_product_response_structure(data):
    """Assert product response has correct structure"""
    required_keys = ['id', 'name', 'description', 'sku', 'manufacturer', 'quantity', 
                    'date_added', 'date_last_updated', 'owner_user_id']
    
    assert_json_structure(data, required_keys)

def assert_error_response(response, expected_status, expected_detail_contains=None):
    """Assert error response has correct format"""
    assert response.status_code == expected_status
    
    if expected_detail_contains and response.content:
        try:
            error_data = response.json()
            if 'detail' in error_data:
                assert expected_detail_contains.lower() in error_data['detail'].lower()
        except ValueError:
            # Response might not be JSON for some errors
            pass

# Test data validation utilities

def get_invalid_emails():
    """Return list of invalid email formats"""
    return [
        "invalid-email",
        "invalid@",
        "@invalid.com",
        "invalid.email@",
        "invalid..email@test.com",
        "invalid@.com",
        "",
        "   ",
        "user@domain",  # No TLD
        "user name@domain.com",  # Space in username
    ]

def get_invalid_passwords():
    """Return list of invalid passwords"""
    return [
        "short",              # Too short
        "nouppercase123!",    # No uppercase
        "NOLOWERCASE123!",    # No lowercase  
        "NoDigitsHere!",      # No digits
        "NoSpecial123",       # No special characters
        "",                   # Empty
        "   ",                # Only spaces
        "1234567",            # Only digits
        "abcdefgh",           # Only lowercase
        "ABCDEFGH",           # Only uppercase
        "Valid123",           # Missing special char
    ]

def get_invalid_names():
    """Return list of invalid names"""
    return [
        "",                    # Empty
        "   ",                # Only spaces
        "123Name",            # Contains numbers
        "Name@123",           # Contains invalid chars
        "A" * 51,             # Too long (over 50)
        "Name123!@#",         # Contains numbers and special chars
        "\n",                 # Newline
        "\t",                 # Tab
        "Name\nHere",         # Embedded newline
    ]

def get_boundary_test_cases():
    """Return boundary test cases for various fields"""
    return {
        'min_name': "A",              # 1 character (minimum)
        'max_name': "A" * 50,         # 50 characters (maximum)
        'min_quantity': 0,            # 0 quantity (minimum)
        'max_quantity': 100,          # 100 quantity (maximum per schema)
        'min_password': "Aa1!" + "a" * 4,  # 8 characters (minimum valid)
    }

# Performance test utilities

@pytest.fixture
def performance_monitor():
    """Monitor performance metrics during tests"""
    class PerformanceMonitor:
        def __init__(self):
            self.start_time = None
            self.metrics = {}
        
        def start_timer(self, operation_name="default"):
            self.start_time = time.time()
            self.current_operation = operation_name
        
        def end_timer(self):
            if self.start_time:
                elapsed = time.time() - self.start_time
                self.metrics[self.current_operation] = elapsed
                self.start_time = None
                return elapsed
            return 0
        
        def assert_under_threshold(self, operation_name, threshold_seconds):
            assert operation_name in self.metrics, f"No timing data for {operation_name}"
            actual_time = self.metrics[operation_name]
            assert actual_time < threshold_seconds, \
                f"{operation_name} took {actual_time}s, expected < {threshold_seconds}s"
    
    return PerformanceMonitor()

# Database test utilities

@pytest.fixture
def health_check_headers():
    """Expected headers for health check responses"""
    return {
        "Cache-Control": "no-cache,no-store,must-revalidate",
        "Pragma": "no-cache", 
        "X-Content-Type-Options": "nosniff"
    }

# Custom markers for test categorization

def pytest_configure(config):
    """Configure custom pytest markers"""
    markers = [
        "smoke: Critical functionality tests that must pass",
        "integration: Full integration tests",
        "positive: Test cases with valid inputs",
        "negative: Test cases with invalid inputs", 
        "auth: Authentication and authorization tests",
        "validation: Input validation tests",
        "performance: Performance and timing tests",
        "edge_cases: Boundary and edge case tests",
        "database: Database connectivity tests",
        "security: Security-related tests",
        "concurrent: Concurrent request tests",
        "slow: Tests that take longer to execute"
    ]
    
    for marker in markers:
        config.addinivalue_line("markers", marker)