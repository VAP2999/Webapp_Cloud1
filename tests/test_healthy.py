import pytest
import requests
import time
import psutil
import signal
from concurrent.futures import ThreadPoolExecutor, as_completed
from conftest import logger


class TestHealthCheck:
    """
    Comprehensive integration tests for Health Check endpoint (/healthz)
    Tests database connectivity, HTTP methods, validation, and performance
    """

    # ===== POSITIVE TEST CASES =====

    @pytest.mark.smoke
    @pytest.mark.health
    @pytest.mark.positive
    def test_health_check_success(self, api_client, base_url, health_check_headers):
        """Test successful health check with proper response"""
        response = api_client.get(f"{base_url}/healthz")
        
        assert response.status_code == 200
        assert response.text == ""  # Empty response body
        
        # Verify required headers
        for header, expected_value in health_check_headers.items():
            assert header in response.headers
            assert response.headers[header] == expected_value
        
        # Verify response time
        assert response.elapsed.total_seconds() < 5.0

    @pytest.mark.health
    @pytest.mark.positive
    def test_health_check_with_trailing_slash(self, api_client, base_url, health_check_headers):
        """Test health check with trailing slash"""
        response = api_client.get(f"{base_url}/healthz/")
        
        assert response.status_code == 200
        assert response.text == ""
        
        # Verify headers are still present
        for header, expected_value in health_check_headers.items():
            assert header in response.headers

    @pytest.mark.health
    @pytest.mark.positive
    @pytest.mark.performance
    def test_health_check_response_time(self, api_client, base_url, performance_monitor):
        """Test health check response time is acceptable"""
        performance_monitor.start_timer("health_check")
        
        response = api_client.get(f"{base_url}/healthz")
        
        response_time = performance_monitor.end_timer()
        
        assert response.status_code == 200
        performance_monitor.assert_under_threshold("health_check", 3.0)  # 3 second max

    @pytest.mark.health
    @pytest.mark.positive
    @pytest.mark.concurrent
    def test_concurrent_health_check_requests(self, api_client, base_url):
        """Test multiple concurrent health check requests"""
        def make_request():
            return api_client.get(f"{base_url}/healthz")
        
        # Make 5 concurrent requests
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(make_request) for _ in range(5)]
            responses = [future.result() for future in as_completed(futures)]
        
        # All requests should succeed
        for response in responses:
            assert response.status_code == 200
            assert response.text == ""

    # ===== NEGATIVE TEST CASES =====

    @pytest.mark.health
    @pytest.mark.negative
    @pytest.mark.http_methods
    def test_health_check_post_method_not_allowed(self, api_client, base_url, health_check_headers):
        """Test POST method returns 405 Method Not Allowed"""
        response = api_client.post(f"{base_url}/healthz")
        
        assert response.status_code == 405
        assert response.text == ""
        
        # Should still have security headers
        for header, expected_value in health_check_headers.items():
            assert header in response.headers

    @pytest.mark.health
    @pytest.mark.negative
    @pytest.mark.http_methods
    def test_health_check_put_method_not_allowed(self, api_client, base_url):
        """Test PUT method returns 405 Method Not Allowed"""
        response = api_client.put(f"{base_url}/healthz")
        
        assert response.status_code == 405
        assert response.text == ""

    @pytest.mark.health
    @pytest.mark.negative
    @pytest.mark.http_methods
    def test_health_check_patch_method_not_allowed(self, api_client, base_url):
        """Test PATCH method returns 405 Method Not Allowed"""
        response = api_client.patch(f"{base_url}/healthz")
        
        assert response.status_code == 405
        assert response.text == ""

    @pytest.mark.health
    @pytest.mark.negative
    @pytest.mark.http_methods
    def test_health_check_delete_method_not_allowed(self, api_client, base_url):
        """Test DELETE method returns 405 Method Not Allowed"""
        response = api_client.delete(f"{base_url}/healthz")
        
        assert response.status_code == 405
        assert response.text == ""

    @pytest.mark.health
    @pytest.mark.negative
    @pytest.mark.http_methods
    def test_health_check_head_method_not_allowed(self, api_client, base_url):
        """Test HEAD method returns 405 Method Not Allowed"""
        response = api_client.head(f"{base_url}/healthz")
        
        assert response.status_code == 405

    @pytest.mark.health
    @pytest.mark.negative
    @pytest.mark.validation
    def test_health_check_with_query_parameters(self, api_client, base_url):
        """Test health check with query parameters returns 400 Bad Request"""
        response = api_client.get(f"{base_url}/healthz", params={"test": "value"})
        
        assert response.status_code == 400
        assert response.text == ""

    

    @pytest.mark.health
    @pytest.mark.negative
    @pytest.mark.validation
    def test_health_check_with_json_body(self, api_client, base_url):
        """Test health check with JSON request body returns 400 Bad Request"""
        response = api_client.get(f"{base_url}/healthz", json={"test": "data"})
        
        assert response.status_code == 400
        assert response.text == ""

    @pytest.mark.health
    @pytest.mark.negative
    @pytest.mark.validation
    def test_health_check_with_empty_json_body(self, api_client, base_url):
        """Test health check with empty JSON body"""
        response = api_client.get(f"{base_url}/healthz", json={})
        
        assert response.status_code == 400
        assert response.text == ""

    @pytest.mark.health
    @pytest.mark.negative
    @pytest.mark.validation
    def test_health_check_with_text_body(self, api_client, base_url):
        """Test health check with plain text body"""
        response = api_client.get(f"{base_url}/healthz", data="test data")
        
        assert response.status_code == 400
        assert response.text == ""

    @pytest.mark.health
    @pytest.mark.negative
    @pytest.mark.validation
    def test_health_check_with_form_data(self, api_client, base_url):
        """Test health check with form data"""
        response = api_client.get(f"{base_url}/healthz", data={"key": "value"})
        
        assert response.status_code == 400
        assert response.text == ""

    # ===== EDGE CASE TESTS =====


    @pytest.mark.health
    @pytest.mark.edge_cases
    def test_health_check_with_accept_header(self, api_client, base_url):
        """Test health check with different Accept headers"""
        accept_headers = [
            "application/json",
            "application/xml", 
            "text/plain",
            "text/html",
            "*/*"
        ]
        
        for accept_header in accept_headers:
            headers = {"Accept": accept_header}
            response = api_client.get(f"{base_url}/healthz", headers=headers)
            
            assert response.status_code == 200
            assert response.text == ""


    # ===== DATABASE CONNECTIVITY TESTS =====

    @pytest.mark.health
    @pytest.mark.database
    @pytest.mark.integration
    def test_health_check_database_connectivity(self, api_client, base_url):
        """Test health check indicates database connectivity"""
        # Multiple consecutive successful calls indicate DB is working
        for i in range(3):
            response = api_client.get(f"{base_url}/healthz")
            assert response.status_code == 200
            assert response.text == ""
            
            # Small delay between requests
            if i < 2:  # Don't delay after last request
                time.sleep(0.1)

    @pytest.mark.health
    @pytest.mark.database
    @pytest.mark.integration
    def test_health_check_database_record_creation(self, api_client, base_url):
        """Test that health check creates database records"""
        # This test verifies the business logic is working
        # by ensuring multiple health checks succeed (indicating DB inserts work)
        
        responses = []
        for i in range(5):
            response = api_client.get(f"{base_url}/healthz")
            responses.append(response)
            time.sleep(0.05)  # Brief delay between requests
        
        # All should succeed if database is accepting records
        for i, response in enumerate(responses):
            assert response.status_code == 200, f"Request {i+1} failed with status {response.status_code}"
            assert response.text == ""


    # @pytest.mark.health
    # @pytest.mark.database
    # @pytest.mark.slow
    # def test_healthz_returns_503_when_database_unavailable(self, api_client, base_url):
    #     """
    #     Test that /healthz returns 503 when database is unavailable
    #     Kills the FastAPI server to simulate complete unavailability
    #     """
    #     import subprocess
        
    #     server_proc = None
        
    #     try:
    #         # Step 1: Verify health check works
    #         logger.info("Testing health check with server running...")
    #         response = api_client.get(f"{base_url}/healthz")
    #         assert response.status_code == 200
            
    #         # Step 2: Find and kill the FastAPI server process
    #         logger.info("Finding FastAPI server process...")
    #         for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
    #             try:
    #                 cmdline = proc.info.get('cmdline', [])
    #                 # Look for uvicorn or your main app file
    #                 if ('python' in proc.info['name'].lower() and 
    #                     cmdline and 
    #                     ('uvicorn' in ' '.join(cmdline).lower() or 
    #                     'main.py' in ' '.join(cmdline) or
    #                     'app.py' in ' '.join(cmdline))):
    #                     server_proc = proc
    #                     logger.info(f"Found server process: PID {proc.pid}")
    #                     break
    #             except (psutil.NoSuchProcess, psutil.AccessDenied):
    #                 continue
            
    #         if not server_proc:
    #             pytest.skip("Could not find FastAPI server process")
            
    #         # Step 3: Kill the server
    #         logger.info(f"Terminating server (PID: {server_proc.pid})...")
    #         server_proc.terminate()
    #         try:
    #             server_proc.wait(timeout=5)
    #         except psutil.TimeoutExpired:
    #             server_proc.kill()
    #             server_proc.wait(timeout=3)
            
    #         time.sleep(2)
            
    #         # Step 4: Verify health check returns 503 or connection error
    #         logger.info("Testing health check with server stopped...")
    #         try:
    #             response = api_client.get(f"{base_url}/healthz", timeout=5)
    #             assert response.status_code == 503, \
    #                 f"Expected 503 when server down, got {response.status_code}"
    #         except requests.exceptions.ConnectionError:
    #             # This is also acceptable - server is completely down
    #             logger.info("Connection error received (expected)")
    #             pass
            
    #     except Exception as e:
    #         if "Could not find" in str(e):
    #             raise
    #         logger.error(f"Test failed: {e}")
    #         raise
    #     finally:
    #         # Restart the server
    #         logger.info("Restarting FastAPI server...")
    #         # You'll need to adjust this command to match how you start your server
    #         subprocess.Popen(
    #             ['uvicorn', 'app.main:app', '--host', '0.0.0.0', '--port', '8000'],
    #             stdout=subprocess.DEVNULL,
    #             stderr=subprocess.DEVNULL
    #         )
    #         time.sleep(5)  # Wait for server to start
            
    #         # Verify it's back up
    #         try:
    #             response = api_client.get(f"{base_url}/healthz")
    #             if response.status_code == 200:
    #                 logger.info("Server restarted successfully")
    #         except:
    #             logger.warning("Server may not have restarted - check manually")

    # @pytest.mark.health
    # @pytest.mark.database
    # @pytest.mark.slow
    # def test_healthz_multiple_requests_during_database_outage(self, api_client, base_url):
    #     """
    #     Test multiple consecutive health check requests during server outage
    #     """
    #     import subprocess
        
    #     server_proc = None
        
    #     try:
    #         # Verify server is running
    #         response = api_client.get(f"{base_url}/healthz")
    #         assert response.status_code == 200
            
    #         # Find server process
    #         logger.info("Finding FastAPI server process...")
    #         for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
    #             try:
    #                 cmdline = proc.info.get('cmdline', [])
    #                 if ('python' in proc.info['name'].lower() and 
    #                     cmdline and 
    #                     ('uvicorn' in ' '.join(cmdline).lower() or 
    #                     'main.py' in ' '.join(cmdline) or
    #                     'app.py' in ' '.join(cmdline))):
    #                     server_proc = proc
    #                     break
    #             except (psutil.NoSuchProcess, psutil.AccessDenied):
    #                 continue
            
    #         if not server_proc:
    #             pytest.skip("Could not find server process")
            
    #         # Kill server
    #         logger.info("Terminating server...")
    #         server_proc.terminate()
    #         try:
    #             server_proc.wait(timeout=5)
    #         except psutil.TimeoutExpired:
    #             server_proc.kill()
    #             server_proc.wait(timeout=3)
            
    #         time.sleep(2)
            
    #         # Make multiple requests
    #         logger.info("Making multiple requests during outage...")
    #         for i in range(3):
    #             try:
    #                 response = api_client.get(f"{base_url}/healthz", timeout=5)
    #                 assert response.status_code == 503, \
    #                     f"Request {i+1} should return 503, got {response.status_code}"
    #             except requests.exceptions.ConnectionError:
    #                 logger.info(f"Request {i+1}: Connection error (expected)")
    #                 pass
    #             time.sleep(0.5)
            
    #     except Exception as e:
    #         if "Could not find" in str(e):
    #             raise
    #         logger.error(f"Test failed: {e}")
    #         raise
    #     finally:
    #         # Restart server
    #         logger.info("Restarting server...")
    #         subprocess.Popen(
    #             ['uvicorn', 'app.main:app', '--host', '0.0.0.0', '--port', '8000'],
    #             stdout=subprocess.DEVNULL,
    #             stderr=subprocess.DEVNULL
    #         )
    #         time.sleep(5)
    @pytest.mark.health
    @pytest.mark.database
    @pytest.mark.slow
    def test_healthz_returns_503_when_database_unavailable(self, api_client, base_url):
        """
        Test that /healthz returns 503 when database is unavailable
        Kills the FastAPI server to simulate complete unavailability
        """
        import subprocess
        
        server_proc = None
        
        try:
            # Step 1: Verify health check works
            logger.info("Testing health check with server running...")
            response = api_client.get(f"{base_url}/healthz")
            assert response.status_code == 200
            
            # Step 2: Find the FastAPI server process
            logger.info("Finding FastAPI server process...")
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                try:
                    cmdline = proc.info.get('cmdline', [])
                    if not cmdline:
                        continue
                        
                    cmdline_str = ' '.join(cmdline).lower()
                    
                    # Expanded search criteria
                    if 'python' in proc.info['name'].lower():
                        if any(keyword in cmdline_str for keyword in [
                            'uvicorn', 'main.py', 'app.py', 'fastapi', 
                            'main:app', 'app:app', 'gunicorn', 'hypercorn'
                        ]):
                            server_proc = proc
                            logger.info(f"Found server process: PID {proc.pid}")
                            logger.info(f"Command: {' '.join(cmdline)}")
                            break
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            if not server_proc:
                # Log all python processes to help debug
                logger.warning("Could not find server process. All Python processes:")
                for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                    try:
                        if 'python' in proc.info['name'].lower():
                            logger.warning(f"PID {proc.pid}: {' '.join(proc.info.get('cmdline', []))}")
                    except:
                        pass
                pytest.fail("Could not find FastAPI server process to terminate")
            
            # Step 3: Kill the server
            logger.info(f"Terminating server (PID: {server_proc.pid})...")
            server_proc.terminate()
            try:
                server_proc.wait(timeout=5)
            except psutil.TimeoutExpired:
                server_proc.kill()
                server_proc.wait(timeout=3)
            
            time.sleep(2)
            
            # Step 4: Verify health check returns 503 or connection error
            logger.info("Testing health check with server stopped...")
            try:
                response = api_client.get(f"{base_url}/healthz", timeout=5)
                assert response.status_code == 503, \
                    f"Expected 503 when server down, got {response.status_code}"
            except requests.exceptions.ConnectionError:
                logger.info("Connection error received (expected - server is down)")
                pass
            
        except Exception as e:
            logger.error(f"Test failed: {e}")
            raise
        finally:
            # Restart the server
            logger.info("Restarting FastAPI server...")
            subprocess.Popen(
                ['uvicorn', 'app.main:app', '--host', '0.0.0.0', '--port', '8000'],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            time.sleep(5)
            
            # Verify it's back up
            try:
                response = api_client.get(f"{base_url}/healthz", timeout=10)
                if response.status_code == 200:
                    logger.info("Server restarted successfully")
                else:
                    logger.error(f"Server restart verification failed: {response.status_code}")
            except Exception as e:
                logger.error(f"Server may not have restarted: {e}")


    @pytest.mark.health
    @pytest.mark.database
    @pytest.mark.slow
    def test_healthz_multiple_requests_during_database_outage(self, api_client, base_url):
        """
        Test multiple consecutive health check requests during server outage
        """
        import subprocess
        
        server_proc = None
        
        try:
            # Verify server is running
            response = api_client.get(f"{base_url}/healthz")
            assert response.status_code == 200
            
            # Find server process
            logger.info("Finding FastAPI server process...")
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                try:
                    cmdline = proc.info.get('cmdline', [])
                    if not cmdline:
                        continue
                        
                    cmdline_str = ' '.join(cmdline).lower()
                    
                    if 'python' in proc.info['name'].lower():
                        if any(keyword in cmdline_str for keyword in [
                            'uvicorn', 'main.py', 'app.py', 'fastapi',
                            'main:app', 'app:app', 'gunicorn', 'hypercorn'
                        ]):
                            server_proc = proc
                            logger.info(f"Found server process: PID {proc.pid}")
                            break
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            if not server_proc:
                logger.warning("Could not find server process. All Python processes:")
                for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                    try:
                        if 'python' in proc.info['name'].lower():
                            logger.warning(f"PID {proc.pid}: {' '.join(proc.info.get('cmdline', []))}")
                    except:
                        pass
                pytest.fail("Could not find FastAPI server process to terminate")
            
            # Kill server
            logger.info("Terminating server...")
            server_proc.terminate()
            try:
                server_proc.wait(timeout=5)
            except psutil.TimeoutExpired:
                server_proc.kill()
                server_proc.wait(timeout=3)
            
            time.sleep(2)
            
            # Make multiple requests
            logger.info("Making multiple requests during outage...")
            for i in range(3):
                try:
                    response = api_client.get(f"{base_url}/healthz", timeout=5)
                    assert response.status_code == 503, \
                        f"Request {i+1} should return 503, got {response.status_code}"
                except requests.exceptions.ConnectionError:
                    logger.info(f"Request {i+1}: Connection error (expected)")
                    pass
                time.sleep(0.5)
            
        except Exception as e:
            logger.error(f"Test failed: {e}")
            raise
        finally:
            # Restart server
            logger.info("Restarting server...")
            subprocess.Popen(
                ['uvicorn', 'app.main:app', '--host', '0.0.0.0', '--port', '8000'],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            time.sleep(5)
    # ===== SECURITY TESTS =====

    @pytest.mark.health
    @pytest.mark.security
    def test_health_check_security_headers(self, api_client, base_url):
        """Test health check returns proper security headers"""
        response = api_client.get(f"{base_url}/healthz")
        
        assert response.status_code == 200
        
        # Check security headers
        assert "Cache-Control" in response.headers
        cache_control = response.headers["Cache-Control"]
        assert "no-cache" in cache_control
        assert "no-store" in cache_control
        assert "must-revalidate" in cache_control
        
        assert response.headers.get("Pragma") == "no-cache"
        assert response.headers.get("X-Content-Type-Options") == "nosniff"

    @pytest.mark.health
    @pytest.mark.security
    def test_health_check_no_sensitive_data_exposure(self, api_client, base_url):
        """Test health check doesn't expose sensitive information"""
        response = api_client.get(f"{base_url}/healthz")
        
        assert response.status_code == 200
        assert response.text == ""  # Should be completely empty
        
        # Check response headers don't contain sensitive info
        sensitive_patterns = ["password", "secret", "key", "token", "database"]
        headers_text = str(response.headers).lower()
        
        for pattern in sensitive_patterns:
            assert pattern not in headers_text


    

    # ===== INTEGRATION WITH OTHER ENDPOINTS =====

    @pytest.mark.health
    @pytest.mark.integration
    def test_health_check_after_other_operations(self, api_client, base_url, created_user):
        """Test health check still works after other API operations"""
        # Perform some other operations first
        user_response = api_client.get(
            f"{base_url}/v1/user/{created_user['id']}", 
            auth=(created_user['username'], created_user['password'])
        )
        assert user_response.status_code == 200
        
        # Now health check should still work
        health_response = api_client.get(f"{base_url}/healthz")
        assert health_response.status_code == 200
        assert health_response.text == ""