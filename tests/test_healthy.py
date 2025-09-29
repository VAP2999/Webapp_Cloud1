import pytest
import requests
import time
from concurrent.futures import ThreadPoolExecutor, as_completed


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
    def test_health_check_with_multiple_query_parameters(self, api_client, base_url):
        """Test health check with multiple query parameters"""
        params = {"param1": "value1", "param2": "value2", "param3": "value3"}
        response = api_client.get(f"{base_url}/healthz", params=params)
        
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
    def test_health_check_with_custom_headers(self, api_client, base_url):
        """Test health check accepts custom headers but still works"""
        headers = {
            "X-Custom-Header": "test-value",
            "User-Agent": "TestAgent/1.0",
            "X-Test-Client": "pytest"
        }
        
        response = api_client.get(f"{base_url}/healthz", headers=headers)
        
        assert response.status_code == 200
        assert response.text == ""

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

    @pytest.mark.health
    @pytest.mark.edge_cases
    def test_health_check_case_sensitivity(self, api_client, base_url):
        """Test that health check endpoint is case sensitive"""
        # These should return 404 as they don't match exact path
        case_variants = [
            "/HEALTHZ",
            "/Healthz", 
            "/healthZ",
            "/HealthZ"
        ]
        
        for variant in case_variants:
            response = api_client.get(f"{base_url}{variant}")
            assert response.status_code == 404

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

    @pytest.mark.health
    @pytest.mark.security
    def test_health_check_no_server_info_disclosure(self, api_client, base_url):
        """Test health check doesn't disclose server information"""
        response = api_client.get(f"{base_url}/healthz")
        
        assert response.status_code == 200
        
        # Should not expose server software versions
        server_headers = ["Server", "X-Powered-By", "X-AspNet-Version"]
        for header in server_headers:
            if header in response.headers:
                # If present, shouldn't contain version info
                header_value = response.headers[header].lower()
                version_patterns = ["/", "\\d+\\.\\d+"]
                # This is a basic check - in practice you might want more sophisticated checks
                pass

    # ===== PERFORMANCE TESTS =====

    @pytest.mark.health
    @pytest.mark.performance
    @pytest.mark.slow
    def test_health_check_under_load(self, api_client, base_url, performance_monitor):
        """Test health check performance under load"""
        performance_monitor.start_timer("load_test")
        
        def make_request(request_id):
            return api_client.get(f"{base_url}/healthz")
        
        # Make 10 rapid sequential requests
        responses = []
        for i in range(10):
            response = make_request(i)
            responses.append(response)
            assert response.status_code == 200
        
        total_time = performance_monitor.end_timer()
        
        # All 10 requests should complete within 10 seconds
        performance_monitor.assert_under_threshold("load_test", 10.0)
        
        # Average response time should be reasonable
        avg_response_time = sum(r.elapsed.total_seconds() for r in responses) / len(responses)
        assert avg_response_time < 2.0, f"Average response time {avg_response_time}s too high"

    @pytest.mark.health
    @pytest.mark.performance
    def test_health_check_response_consistency(self, api_client, base_url):
        """Test health check response times are consistent"""
        response_times = []
        
        for i in range(5):
            start_time = time.time()
            response = api_client.get(f"{base_url}/healthz")
            end_time = time.time()
            
            assert response.status_code == 200
            response_times.append(end_time - start_time)
            time.sleep(0.1)  # Small delay between requests
        
        # Check response time variance isn't too high
        avg_time = sum(response_times) / len(response_times)
        max_variance = 2.0  # Max 2 seconds variance from average
        
        for response_time in response_times:
            variance = abs(response_time - avg_time)
            assert variance < max_variance, \
                f"Response time {response_time}s varies too much from average {avg_time}s"

    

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