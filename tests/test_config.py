# import os

# TEST_DATABASE_URL = os.getenv('TEST_DATABASE_URL', 'postgresql+asyncpg://patelvanshi:@localhost:5432/test_webapp_db')
# APP_PORT = int(os.getenv('APP_PORT', '8000'))

# if 'pytest' in os.environ.get('_', '') or os.environ.get('TESTING') == 'true':
#     DATABASE_URL = TEST_DATABASE_URL
# else:
#     DATABASE_URL = os.getenv('DATABASE_URL', 'postgresql+asyncpg://patelvanshi:@localhost:5432/healthcheck_db')



#!/usr/bin/env python3
"""
Test configuration settings in different environments
Run this to verify your config.py works correctly
"""

import os
import sys


def test_config(env_vars, description):
    """Test configuration with specific environment variables"""
    print("\n" + "=" * 70)
    print(f"Testing: {description}")
    print("=" * 70)
    
    # Save original environment
    original_env = {}
    for key in env_vars:
        original_env[key] = os.environ.get(key)
    
    # Set test environment
    for key, value in env_vars.items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value
    
    # Import config (fresh)
    import importlib
    if 'config' in sys.modules:
        importlib.reload(sys.modules['config'])
    else:
        import config
    
    # Print results
    print(f"\nEnvironment Variables:")
    for key, value in env_vars.items():
        print(f"  {key}: {value}")
    
    print(f"\nConfiguration:")
    print(f"  DATABASE_URL: {config.DATABASE_URL}")
    print(f"  APP_PORT: {config.APP_PORT}")
    
    # Restore original environment
    for key, value in original_env.items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value
    
    return config.DATABASE_URL


def main():
    """Run configuration tests"""
    print("🧪 Configuration Testing Tool")
    print("Testing config.py in different scenarios...")
    
    test_cases = [
        {
            'env': {
                'TESTING': 'true',
                'CI': None,
                'GITHUB_ACTIONS': None,
                'DATABASE_URL': None,
            },
            'description': 'Local Testing Mode (pytest with TESTING=true)',
            'expected': 'test_webapp_db'
        },
        {
            'env': {
                'TESTING': 'false',
                'CI': None,
                'GITHUB_ACTIONS': None,
                'DATABASE_URL': None,
            },
            'description': 'Local Development Mode',
            'expected': 'healthcheck_db'
        },
        {
            'env': {
                'TESTING': 'false',
                'CI': 'true',
                'GITHUB_ACTIONS': 'true',
                'DATABASE_URL': None,
            },
            'description': 'CI Mode (GitHub Actions without TESTING)',
            'expected': 'healthcheck_db'
        },
        {
            'env': {
                'TESTING': 'true',
                'CI': 'true',
                'GITHUB_ACTIONS': 'true',
                'DATABASE_URL': None,
            },
            'description': 'CI Testing Mode (standard tests in CI)',
            'expected': 'test_webapp_db'
        },
        {
            'env': {
                'TESTING': 'false',
                'CI': 'true',
                'GITHUB_ACTIONS': 'true',
                'DATABASE_URL': 'postgresql+asyncpg://patelvanshi:@localhost:5432/healthcheck_db',
            },
            'description': 'CI with Explicit DATABASE_URL (database failure tests)',
            'expected': 'healthcheck_db'
        },
    ]
    
    results = []
    for test_case in test_cases:
        database_url = test_config(test_case['env'], test_case['description'])
        expected = test_case['expected']
        passed = expected in database_url
        results.append({
            'description': test_case['description'],
            'passed': passed,
            'expected': expected,
            'actual': database_url
        })
        
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"\nStatus: {status}")
        if not passed:
            print(f"  Expected database: {expected}")
            print(f"  Actual: {database_url}")
    
    # Summary
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    
    passed_count = sum(1 for r in results if r['passed'])
    total_count = len(results)
    
    for result in results:
        status = "✅" if result['passed'] else "❌"
        print(f"{status} {result['description']}")
    
    print(f"\nPassed: {passed_count}/{total_count}")
    
    if passed_count == total_count:
        print("\n✅ All configuration tests passed!")
        return 0
    else:
        print("\n❌ Some configuration tests failed!")
        print("\nRecommendations:")
        print("1. Check your config.py environment variable handling")
        print("2. Ensure DATABASE_URL has highest priority")
        print("3. Verify TESTING mode uses test_webapp_db")
        print("4. Verify production/CI mode uses healthcheck_db")
        return 1


if __name__ == '__main__':
    sys.exit(main())