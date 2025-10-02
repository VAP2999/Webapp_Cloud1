import pytest
import subprocess
import time
import psycopg2
from conftest import logger
import os
import platform


# Detect environment
IS_CI = os.getenv('CI') == 'true' or os.getenv('GITHUB_ACTIONS') == 'true'
IS_MACOS = platform.system() == 'Darwin'
IS_LINUX = platform.system() == 'Linux'

@pytest.mark.skipif(not (IS_MACOS or (IS_CI and IS_LINUX)), 
                    reason="Database failure tests require PostgreSQL service control")

class TestDatabaseFailureHandling:
    """
    Test API behavior when database becomes unavailable
    Only tests healthz endpoint as per assignment requirements
    """
    
    @pytest.fixture(scope="function")
    def db_controller(self):
        """Fixture to control PostgreSQL service"""
        class DatabaseController:
            def __init__(self):
                self.is_macos = IS_MACOS
                self.is_linux = IS_LINUX
                self.is_ci = IS_CI
                self.db_was_running = self._is_db_running()
            
            def _is_db_running(self):
                """Check if PostgreSQL is currently running"""
                try:
                    if self.is_macos:
                        result = subprocess.run(
                            ['brew', 'services', 'list'],
                            capture_output=True,
                            text=True,
                            timeout=5
                        )
                        # Check for any postgresql version
                        return 'postgresql' in result.stdout and 'started' in result.stdout
                    elif self.is_linux:
                        result = subprocess.run(
                            ['sudo', 'systemctl', 'is-active', 'postgresql'],
                            capture_output=True,
                            text=True,
                            timeout=5
                        )
                        return result.stdout.strip() == 'active'
                    return False
                except Exception as e:
                    logger.warning(f"Could not check DB status: {e}")
                    return False
            
            def stop_database(self):
                """Stop PostgreSQL service"""
                try:
                    logger.info(f"Stopping PostgreSQL (Platform: {'macOS' if self.is_macos else 'Linux'})...")
                    
                    if self.is_macos:
                        # Try to find which PostgreSQL version is running
                        result = subprocess.run(
                            ['brew', 'services', 'list'],
                            capture_output=True,
                            text=True,
                            timeout=5
                        )
                        
                        # Extract the exact service name
                        for line in result.stdout.split('\n'):
                            if 'postgresql' in line.lower() and 'started' in line:
                                service_name = line.split()[0]
                                logger.info(f"Found PostgreSQL service: {service_name}")
                                subprocess.run(
                                    ['brew', 'services', 'stop', service_name],
                                    capture_output=True,
                                    timeout=10,
                                    check=True
                                )
                                break
                    
                    elif self.is_linux:
                        subprocess.run(
                            ['sudo', 'systemctl', 'stop', 'postgresql'],
                            capture_output=True,
                            timeout=10,
                            check=True
                        )
                    
                    # Wait for shutdown to complete
                    time.sleep(2)
                    
                    # Verify it's stopped
                    if self._is_db_running():
                        logger.warning("Database may still be running after stop command")
                    else:
                        logger.info("PostgreSQL stopped successfully")
                        
                except Exception as e:
                    logger.error(f"Failed to stop database: {e}")
                    raise
            
            def start_database(self):
                """Start PostgreSQL service"""
                try:
                    logger.info(f"Starting PostgreSQL (Platform: {'macOS' if self.is_macos else 'Linux'})...")
                    
                    if self.is_macos:
                        # Try to find which PostgreSQL version to start
                        result = subprocess.run(
                            ['brew', 'services', 'list'],
                            capture_output=True,
                            text=True,
                            timeout=5
                        )
                        
                        # Extract the exact service name
                        service_name = None
                        for line in result.stdout.split('\n'):
                            if 'postgresql' in line.lower():
                                service_name = line.split()[0]
                                logger.info(f"Found PostgreSQL service: {service_name}")
                                break
                        
                        if not service_name:
                            # Fallback to common versions
                            for version in ['postgresql@17', 'postgresql@16', 'postgresql@15', 'postgresql@14', 'postgresql']:
                                try:
                                    subprocess.run(
                                        ['brew', 'services', 'start', version],
                                        capture_output=True,
                                        timeout=10,
                                        check=True
                                    )
                                    service_name = version
                                    break
                                except subprocess.CalledProcessError:
                                    continue
                        else:
                            subprocess.run(
                                ['brew', 'services', 'start', service_name],
                                capture_output=True,
                                timeout=10,
                                check=True
                            )
                    
                    elif self.is_linux:
                        subprocess.run(
                            ['sudo', 'systemctl', 'start', 'postgresql'],
                            capture_output=True,
                            timeout=10,
                            check=True
                        )
                    
                    # Wait for startup to complete
                    time.sleep(3)
                    
                    # Verify database is accessible
                    self._wait_for_database_connection()
                    
                except Exception as e:
                    logger.error(f"Failed to start database: {e}")
                    raise
            
            def _wait_for_database_connection(self):
                """Wait for database to accept connections"""
                max_retries = 10
                retry_delay = 1
                
                # Get connection parameters from environment or use defaults
                db_config = {
                    'host': os.getenv('DB_HOST', 'localhost'),
                    'port': int(os.getenv('DB_PORT', 5432)),
                    'database': os.getenv('DB_NAME', 'test_webapp_db'),
                    'user': os.getenv('DB_USER', 'patelvanshi')
                }
                
                # Add password if provided (needed for CI)
                if os.getenv('DB_PASSWORD'):
                    db_config['password'] = os.getenv('DB_PASSWORD')
                
                logger.info(f"Waiting for database connection (host={db_config['host']}, db={db_config['database']})...")
                
                for i in range(max_retries):
                    try:
                        conn = psycopg2.connect(**db_config)
                        conn.close()
                        logger.info(f"PostgreSQL started and accessible (attempt {i+1}/{max_retries})")
                        return
                    except psycopg2.OperationalError as e:
                        if i < max_retries - 1:
                            logger.debug(f"Connection attempt {i+1} failed: {e}")
                            time.sleep(retry_delay)
                        else:
                            logger.error(f"Failed to connect after {max_retries} attempts")
                            raise
            
            def cleanup(self):
                """Restore database to original state"""
                try:
                    if self.db_was_running and not self._is_db_running():
                        logger.info("Restoring database to running state...")
                        self.start_database()
                    elif not self.db_was_running and self._is_db_running():
                        logger.info("Database was not running initially, stopping it...")
                        self.stop_database()
                except Exception as e:
                    logger.error(f"Error during cleanup: {e}")
        
        controller = DatabaseController()
        yield controller
        controller.cleanup()
    
    @pytest.mark.health
    @pytest.mark.database
    @pytest.mark.slow
    def test_healthz_returns_503_when_database_unavailable(
        self, 
        api_client, 
        base_url, 
        db_controller
    ):
        """
        Test that /healthz returns 503 when database is unavailable
        This test:
        1. Verifies health check works normally
        2. Stops the database
        3. Verifies health check returns 503
        4. Restarts the database
        5. Verifies health check recovers
        """
        # Step 1: Verify health check works with database running
        logger.info("Step 1: Testing health check with database running...")
        response = api_client.get(f"{base_url}/healthz")
        assert response.status_code == 200, \
            f"Health check should be 200 when DB is running, got {response.status_code}"
        logger.info("✓ Health check returned 200 with database running")
        
        # Step 2: Stop the database
        logger.info("Step 2: Stopping database to simulate failure...")
        db_controller.stop_database()
        logger.info("✓ Database stopped")
        
        # Step 3: Verify health check returns 503
        logger.info("Step 3: Testing health check with database stopped...")
        response = api_client.get(f"{base_url}/healthz")
        assert response.status_code == 503, \
            f"Health check should return 503 when DB is unavailable, got {response.status_code}"
        logger.info("✓ Health check returned 503 with database stopped")
        
        # Verify response has no body
        assert response.text == "", \
            f"Response should have empty body, got: {response.text}"
        logger.info("✓ Response has empty body")
        
        # Verify security headers are still present even during failure
        assert "Cache-Control" in response.headers, \
            "Cache-Control header should be present"
        assert "Pragma" in response.headers, \
            "Pragma header should be present"
        logger.info("✓ Security headers present during failure")
        
        # Step 4: Restart the database
        logger.info("Step 4: Restarting database...")
        db_controller.start_database()
        logger.info("✓ Database restarted")
        
        # Step 5: Verify health check recovers
        logger.info("Step 5: Testing health check after database recovery...")
        response = api_client.get(f"{base_url}/healthz")
        assert response.status_code == 200, \
            f"Health check should recover to 200 after DB restart, got {response.status_code}"
        logger.info("✓ Health check recovered to 200")
        logger.info(" Test completed successfully")
    
    @pytest.mark.health
    @pytest.mark.database
    @pytest.mark.slow
    def test_healthz_multiple_requests_during_database_outage(
        self, 
        api_client, 
        base_url, 
        db_controller
    ):
        """
        Test multiple consecutive health check requests during database outage
        Verifies consistent 503 responses
        """
        # Ensure DB is running first
        logger.info("Testing initial health check...")
        response = api_client.get(f"{base_url}/healthz")
        assert response.status_code == 200, \
            f"Initial health check should be 200, got {response.status_code}"
        logger.info("✓ Initial health check passed")
        
        # Stop database
        logger.info("Stopping database...")
        db_controller.stop_database()
        logger.info("✓ Database stopped")
        
        # Make multiple requests during outage
        logger.info("Making multiple health check requests during outage...")
        num_requests = 3
        for i in range(num_requests):
            logger.info(f"Request {i+1}/{num_requests}...")
            response = api_client.get(f"{base_url}/healthz")
            assert response.status_code == 503, \
                f"Request {i+1} should return 503 during outage, got {response.status_code}"
            assert response.text == "", \
                f"Request {i+1} should have empty body, got: {response.text}"
            logger.info(f"✓ Request {i+1} returned 503 with empty body")
            time.sleep(0.5)
        
        logger.info("✓ All requests during outage returned 503")
        
        # Restart and verify recovery
        logger.info("Restarting database...")
        db_controller.start_database()
        logger.info("✓ Database restarted")
        
        logger.info("Verifying recovery...")
        response = api_client.get(f"{base_url}/healthz")
        assert response.status_code == 200, \
            f"Health check should recover to 200, got {response.status_code}"
        logger.info("✓ Health check recovered")
        logger.info(" Test completed successfully")
    
    @pytest.mark.health
    @pytest.mark.database
    @pytest.mark.slow
    def test_healthz_response_time_during_database_failure(
        self, 
        api_client, 
        base_url, 
        db_controller
    ):
        """
        Test that health check responds quickly even when database is down
        Verifies the endpoint doesn't hang waiting for database
        """
        import time as time_module
        
        # Verify baseline response time with DB running
        logger.info("Measuring baseline response time...")
        start_time = time_module.time()
        response = api_client.get(f"{base_url}/healthz")
        baseline_time = time_module.time() - start_time
        assert response.status_code == 200
        logger.info(f"✓ Baseline response time: {baseline_time:.3f}s")
        
        # Stop database
        logger.info("Stopping database...")
        db_controller.stop_database()
        
        # Measure response time during failure
        logger.info("Measuring response time during database failure...")
        start_time = time_module.time()
        response = api_client.get(f"{base_url}/healthz")
        failure_response_time = time_module.time() - start_time
        
        assert response.status_code == 503
        logger.info(f"✓ Response time during failure: {failure_response_time:.3f}s")
        
        # Response should be reasonably quick (not hanging)
        # Allow up to 5 seconds for database connection timeout
        assert failure_response_time < 5.0, \
            f"Health check should respond within 5s during failure, took {failure_response_time:.3f}s"
        logger.info("✓ Response time is acceptable")
        
        # Restart database
        logger.info("Restarting database...")
        db_controller.start_database()
        
        # Verify recovery
        response = api_client.get(f"{base_url}/healthz")
        assert response.status_code == 200
        logger.info("✓ Health check recovered")
        logger.info("Test completed successfully")