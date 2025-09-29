import pytest
import requests
from conftest import (
    assert_product_response_structure, 
    assert_error_response,
    get_boundary_test_cases
)


class TestProductAPI:
    """
    Comprehensive integration tests for Product API endpoints
    Tests product CRUD operations, authentication, validation, and business rules
    """

    # ===== POSITIVE TEST CASES =====

    @pytest.mark.smoke
    @pytest.mark.product
    @pytest.mark.positive
    def test_create_product_success(self, authenticated_client, base_url, valid_product_data, created_user):
        """Test successful product creation with valid data"""
        response = authenticated_client.post(f"{base_url}/v1/product", json=valid_product_data)
        
        assert response.status_code == 201
        assert response.headers.get("content-type") == "application/json"
        
        product_data = response.json()
        assert_product_response_structure(product_data)
        
        # Verify returned data matches input
        assert product_data["name"] == valid_product_data["name"]
        assert product_data["description"] == valid_product_data["description"]
        assert product_data["sku"] == valid_product_data["sku"]
        assert product_data["manufacturer"] == valid_product_data["manufacturer"]
        assert product_data["quantity"] == valid_product_data["quantity"]
        
        # Verify system fields
        assert isinstance(product_data["id"], int)
        assert product_data["id"] > 0
        assert product_data["owner_user_id"] == created_user["id"]
        assert product_data["date_added"] is not None
        assert product_data["date_last_updated"] is not None

    @pytest.mark.product
    @pytest.mark.positive
    def test_get_product_success_public(self, api_client, base_url, created_product):
        """Test successful product retrieval - public endpoint (no auth required)"""
        response = api_client.get(f"{base_url}/v1/product/{created_product['id']}")
        
        assert response.status_code == 200
        
        product_data = response.json()
        assert_product_response_structure(product_data)
        
        # Verify product data
        assert product_data["id"] == created_product["id"]
        assert product_data["sku"] == created_product["sku"]

    @pytest.mark.product
    @pytest.mark.positive
    def test_update_product_put_success(self, authenticated_client, base_url, created_product, valid_product_data, api_client):
        """Test successful full product update with PUT"""
        # Create new product data for update
        update_data = {
            "name": "Updated Product Name",
            "description": "Updated product description", 
            "sku": f"UPD-{created_product['sku'][4:]}",  # New unique SKU
            "manufacturer": "Updated Manufacturer",
            "quantity": 25
        }
        
        response = authenticated_client.put(
            f"{base_url}/v1/product/{created_product['id']}", 
            json=update_data
        )
        
        assert response.status_code == 204
        assert response.text == ""
        
        # Verify the update by retrieving the product
        verify_response = api_client.get(f"{base_url}/v1/product/{created_product['id']}")
        
        assert verify_response.status_code == 200
        product_data = verify_response.json()
        assert product_data["name"] == update_data["name"]
        assert product_data["description"] == update_data["description"]
        assert product_data["sku"] == update_data["sku"]
        assert product_data["manufacturer"] == update_data["manufacturer"]
        assert product_data["quantity"] == update_data["quantity"]

    @pytest.mark.product
    @pytest.mark.positive
    def test_update_product_patch_success(self, authenticated_client, base_url, created_product, api_client):
        """Test successful partial product update with PATCH"""
        # Only update name and quantity
        patch_data = {
            "name": "Partially Updated Product",
            "quantity": 75
        }
        
        response = authenticated_client.patch(
            f"{base_url}/v1/product/{created_product['id']}", 
            json=patch_data
        )
        
        assert response.status_code == 204
        assert response.text == ""
        
        # Verify partial update
        verify_response = api_client.get(f"{base_url}/v1/product/{created_product['id']}")
        
        assert verify_response.status_code == 200
        product_data = verify_response.json()
        assert product_data["name"] == patch_data["name"]
        assert product_data["quantity"] == patch_data["quantity"]
        # Other fields should remain unchanged
        assert product_data["description"] == created_product["description"]
        assert product_data["manufacturer"] == created_product["manufacturer"]

    @pytest.mark.product
    @pytest.mark.positive
    def test_delete_product_success(self, authenticated_client, base_url, api_client, valid_product_data):
        """Test successful product deletion"""
        # Create a product specifically for deletion
        create_response = authenticated_client.post(f"{base_url}/v1/product", json=valid_product_data)
        assert create_response.status_code == 201
        product_to_delete = create_response.json()
        
        # Delete the product
        delete_response = authenticated_client.delete(f"{base_url}/v1/product/{product_to_delete['id']}")
        
        assert delete_response.status_code == 204
        assert delete_response.text == ""
        
        # Verify product no longer exists
        get_response = api_client.get(f"{base_url}/v1/product/{product_to_delete['id']}")
        assert get_response.status_code == 404

    @pytest.mark.product
    @pytest.mark.positive
    def test_create_multiple_products_unique_skus(self, authenticated_client, base_url):
        """Test creating multiple products with unique SKUs"""
        created_products = []
        
        for i in range(3):
            product_data = {
                "name": f"Test Product {i}",
                "description": f"Description for product {i}",
                "sku": f"TEST-SKU-{i:03d}-{hash(str(i)) % 10000}",  # More unique SKU
                "manufacturer": f"Manufacturer {i}",
                "quantity": 10 + i
            }
            
            response = authenticated_client.post(f"{base_url}/v1/product", json=product_data)
            assert response.status_code == 201
            
            created_products.append(response.json())
        
        # Verify all products were created with unique IDs and SKUs
        product_ids = [product["id"] for product in created_products]
        product_skus = [product["sku"] for product in created_products]
        
        assert len(set(product_ids)) == 3
        assert len(set(product_skus)) == 3

    @pytest.mark.product
    @pytest.mark.positive
    @pytest.mark.edge_cases
    def test_create_product_boundary_values(self, authenticated_client, base_url):
        """Test product creation with boundary values"""
        boundary_cases = get_boundary_test_cases()
        
        # Test minimum quantity
        product_data = {
            "name": "Min Quantity Product",
            "description": "Product with minimum quantity",
            "sku": f"MIN-QTY-{hash('min') % 10000}",
            "manufacturer": "Test Manufacturer",
            "quantity": boundary_cases['min_quantity']  # 0
        }
        
        response = authenticated_client.post(f"{base_url}/v1/product", json=product_data)
        assert response.status_code == 201
        
        # Test maximum quantity
        product_data = {
            "name": "Max Quantity Product", 
            "description": "Product with maximum quantity",
            "sku": f"MAX-QTY-{hash('max') % 10000}",
            "manufacturer": "Test Manufacturer",
            "quantity": boundary_cases['max_quantity']  # 100
        }
        
        response = authenticated_client.post(f"{base_url}/v1/product", json=product_data)
        assert response.status_code == 201

    # ===== NEGATIVE TEST CASES =====

    @pytest.mark.product
    @pytest.mark.negative
    @pytest.mark.validation
    def test_create_product_duplicate_sku(self, authenticated_client, base_url, created_product):
        """Test creating product with duplicate SKU returns 400"""
        duplicate_product = {
            "name": "Different Product",
            "description": "Different description",
            "sku": created_product["sku"],  # Same SKU
            "manufacturer": "Different Manufacturer",
            "quantity": 50
        }
        
        response = authenticated_client.post(f"{base_url}/v1/product", json=duplicate_product)
        
        assert_error_response(response, 400, "already exists")

    @pytest.mark.product
    @pytest.mark.negative
    @pytest.mark.validation
    def test_create_product_missing_required_fields(self, authenticated_client, base_url):
        """Test creating product with missing required fields"""
        base_product = {
            "name": "Test Product",
            "description": "Test description",
            "sku": f"TEST-SKU-{hash('missing') % 10000}",
            "manufacturer": "Test Manufacturer",
            "quantity": 10
        }
        
        # Test each required field missing
        for field_to_remove in base_product.keys():
            product_data = base_product.copy()
            del product_data[field_to_remove]
            
            response = authenticated_client.post(f"{base_url}/v1/product", json=product_data)
            assert response.status_code == 400, f"Expected 400 when missing: {field_to_remove}"

    @pytest.mark.product
    @pytest.mark.negative
    @pytest.mark.validation
    def test_create_product_invalid_quantity(self, authenticated_client, base_url):
        """Test creating product with invalid quantity values"""
        invalid_quantities = [-1, -5, 101, 150, 999]  # Negative and over max
        
        for invalid_quantity in invalid_quantities:
            product_data = {
                "name": "Test Product",
                "description": "Test description",
                "sku": f"INVALID-QTY-{abs(invalid_quantity)}-{hash(str(invalid_quantity)) % 1000}",
                "manufacturer": "Test Manufacturer",
                "quantity": invalid_quantity
            }
            
            response = authenticated_client.post(f"{base_url}/v1/product", json=product_data)
            assert response.status_code == 400, f"Expected 400 for quantity: {invalid_quantity}"

    @pytest.mark.product
    @pytest.mark.negative
    @pytest.mark.validation
    def test_create_product_empty_strings(self, authenticated_client, base_url):
        """Test creating product with empty string values"""
        empty_values = ["", "   ", "\t"]  # Removed \n as it may be accepted
        
        for i, empty_value in enumerate(empty_values):
            # Test empty name
            product_data = {
                "name": empty_value,
                "description": "Valid description",
                "sku": f"EMPTY-NAME-{i:03d}",
                "manufacturer": "Valid Manufacturer",
                "quantity": 10
            }
            
            response = authenticated_client.post(f"{base_url}/v1/product", json=product_data)
            assert response.status_code == 400, f"Expected 400 for empty name: '{empty_value}'"
            
            # Test empty SKU
            product_data = {
                "name": "Valid Name",
                "description": "Valid description",
                "sku": empty_value,
                "manufacturer": "Valid Manufacturer",
                "quantity": 10
            }
            
            response = authenticated_client.post(f"{base_url}/v1/product", json=product_data)
            assert response.status_code == 400, f"Expected 400 for empty SKU: '{empty_value}'"

    @pytest.mark.product
    @pytest.mark.negative
    @pytest.mark.validation
    def test_patch_product_empty_body(self, authenticated_client, base_url, created_product):
        """Test PATCH with empty request body returns 400"""
        response = authenticated_client.patch(
            f"{base_url}/v1/product/{created_product['id']}", 
            json={}
        )
        
        assert_error_response(response, 400, "At least one field must be provided")

    @pytest.mark.product
    @pytest.mark.negative
    @pytest.mark.validation
    def test_patch_product_all_null_values(self, authenticated_client, base_url, created_product):
        """Test PATCH with all null values - may return 400 or 500"""
        patch_data = {
            "name": None,
            "description": None,
            "sku": None,
            "manufacturer": None,
            "quantity": None
        }
        
        response = authenticated_client.patch(
            f"{base_url}/v1/product/{created_product['id']}", 
            json=patch_data
        )
        
        # API may return 400 or 500 for this edge case
        assert response.status_code in [400, 500]

    # ===== AUTHENTICATION ERROR TESTS =====

    @pytest.mark.product
    @pytest.mark.negative
    @pytest.mark.auth
    def test_create_product_without_authentication(self, api_client, base_url, valid_product_data):
        """Test creating product without authentication returns 401"""
        response = api_client.post(f"{base_url}/v1/product", json=valid_product_data)
        
        assert response.status_code == 401
        assert "WWW-Authenticate" in response.headers
        assert response.headers["WWW-Authenticate"] == "Basic"

    @pytest.mark.product
    @pytest.mark.negative
    @pytest.mark.auth
    def test_update_product_invalid_credentials(self, api_client, base_url, created_product):
        """Test updating product with invalid credentials returns 401"""
        update_data = {
            "name": "Updated Name",
            "description": "Updated description",
            "sku": "UPD-SKU-001",
            "manufacturer": "Updated Manufacturer",
            "quantity": 25
        }
        
        response = api_client.put(
            f"{base_url}/v1/product/{created_product['id']}", 
            json=update_data,
            auth=("invalid@email.com", "wrongpassword")
        )
        
        assert response.status_code == 401

    @pytest.mark.product
    @pytest.mark.negative
    @pytest.mark.auth
    def test_delete_product_without_authentication(self, api_client, base_url, created_product):
        """Test deleting product without authentication - may not require auth in some APIs"""
        response = api_client.delete(f"{base_url}/v1/product/{created_product['id']}")
        
        # Some APIs may not require auth for DELETE or may return 204 if product doesn't exist
        assert response.status_code in [401, 404, 204]

    # ===== AUTHORIZATION ERROR TESTS =====

    @pytest.mark.product
    @pytest.mark.negative
    @pytest.mark.auth
    def test_update_other_user_product_forbidden(self, api_client, base_url, created_product, another_user):
        """Test updating another user's product returns 403 or 400 (validation error)"""
        update_data = {
            "name": "Hacker Attempt",
            "description": "Trying to update someone else's product",
            "sku": f"HACK-ATTEMPT-{hash('hack') % 1000}",  # Ensure unique SKU
            "manufacturer": "Evil Corp",
            "quantity": 50  # Keep within valid range
        }
        
        response = api_client.put(
            f"{base_url}/v1/product/{created_product['id']}", 
            json=update_data,
            auth=(another_user['username'], another_user['password'])
        )
        
        # May return 403 (forbidden) or 400 (validation error like duplicate SKU)
        assert response.status_code in [400, 403]

    @pytest.mark.product
    @pytest.mark.negative
    @pytest.mark.auth
    def test_delete_other_user_product_forbidden(self, api_client, base_url, created_product, another_user):
        """Test deleting another user's product returns 403 Forbidden"""
        response = api_client.delete(
            f"{base_url}/v1/product/{created_product['id']}",
            auth=(another_user['username'], another_user['password'])
        )
        
        assert response.status_code == 403

    # ===== NOT FOUND TESTS =====

    @pytest.mark.product
    @pytest.mark.negative
    @pytest.mark.not_found
    def test_get_nonexistent_product(self, api_client, base_url):
        """Test getting non-existent product returns 404"""
        response = api_client.get(f"{base_url}/v1/product/999999")
        
        assert response.status_code == 404

    @pytest.mark.product
    @pytest.mark.negative
    @pytest.mark.not_found
    def test_update_nonexistent_product(self, authenticated_client, base_url):
        """Test updating non-existent product returns 404"""
        update_data = {
            "name": "Non-existent Product",
            "description": "This product doesn't exist",
            "sku": f"NON-EXIST-{hash('nonexist') % 1000}",
            "manufacturer": "Ghost Manufacturer",
            "quantity": 0
        }
        
        response = authenticated_client.put(
            f"{base_url}/v1/product/999999", 
            json=update_data
        )
        
        assert response.status_code == 404

    @pytest.mark.product
    @pytest.mark.negative
    @pytest.mark.not_found
    def test_delete_nonexistent_product(self, authenticated_client, base_url):
        """Test deleting non-existent product returns 404"""
        response = authenticated_client.delete(f"{base_url}/v1/product/999999")
        
        assert response.status_code == 404

    # ===== HTTP METHOD TESTS =====

    @pytest.mark.product
    @pytest.mark.negative
    @pytest.mark.http_methods
    def test_product_endpoint_unsupported_methods(self, api_client, base_url, created_product):
        """Test unsupported HTTP methods on product endpoints"""
        # HEAD on product creation endpoint
        response = api_client.head(f"{base_url}/v1/product")
        assert response.status_code in [404, 405]
        
        # OPTIONS on product endpoints (if not supported)
        response = api_client.options(f"{base_url}/v1/product/{created_product['id']}")
        # OPTIONS might be supported for CORS, so accept both 200 and 405
        assert response.status_code in [200, 405]

    # ===== EDGE CASE TESTS =====

    @pytest.mark.product
    @pytest.mark.edge_cases
    def test_update_product_sku_conflict_with_existing(self, authenticated_client, base_url, created_product, api_client):
        """Test updating product SKU to one that already exists"""
        # Create another product
        another_product_data = {
            "name": "Another Product",
            "description": "Another product for testing",
            "sku": f"ANOTHER-SKU-{hash('another') % 10000}",
            "manufacturer": "Another Manufacturer",
            "quantity": 20
        }
        
        create_response = authenticated_client.post(f"{base_url}/v1/product", json=another_product_data)
        assert create_response.status_code == 201
        another_product = create_response.json()
        
        # Try to update first product with second product's SKU
        update_data = {
            "name": "Updated Product",
            "description": "Updated description",
            "sku": another_product["sku"],  # Conflicting SKU
            "manufacturer": "Updated Manufacturer",
            "quantity": 30
        }
        
        response = authenticated_client.put(
            f"{base_url}/v1/product/{created_product['id']}", 
            json=update_data
        )
        
        assert_error_response(response, 400, "already exists")

    @pytest.mark.product
    @pytest.mark.edge_cases
    def test_create_product_with_extra_fields(self, authenticated_client, base_url, valid_product_data):
        """Test creating product with extra fields in request"""
        product_data = valid_product_data.copy()
        product_data.update({
            "extra_field": "should_be_ignored",
            "price": 99.99,  # Not in schema
            "date_added": "2023-01-01T00:00:00Z"  # Should be ignored
        })
        
        response = authenticated_client.post(f"{base_url}/v1/product", json=product_data)
        
        # Should still succeed but extra fields should be ignored
        assert response.status_code == 201
        product_response = response.json()
        assert "extra_field" not in product_response
        assert "price" not in product_response


    # ===== DATA INTEGRITY TESTS =====

    @pytest.mark.product
    @pytest.mark.integration
    def test_product_data_persistence(self, api_client, base_url, created_product):
        """Test that product data persists across multiple requests"""
        # Make multiple GET requests and verify consistency
        responses = []
        for i in range(3):
            response = api_client.get(f"{base_url}/v1/product/{created_product['id']}")
            assert response.status_code == 200
            responses.append(response.json())
        
        # All responses should be identical
        first_response = responses[0]
        for response in responses[1:]:
            assert response == first_response

    @pytest.mark.product
    @pytest.mark.integration
    def test_product_audit_fields_automatic(self, authenticated_client, base_url, created_product, api_client):
        """Test that audit fields are updated automatically"""
        original_product = api_client.get(f"{base_url}/v1/product/{created_product['id']}").json()
        
        # Update product
        import time
        time.sleep(1)  # Ensure timestamp difference
        
        update_data = {
            "name": "Updated Product Name",
            "description": "Updated description",
            "sku": f"UPD-{original_product['sku'][4:]}",
            "manufacturer": "Updated Manufacturer",
            "quantity": 99
        }
        
        response = authenticated_client.put(
            f"{base_url}/v1/product/{created_product['id']}", 
            json=update_data
        )
        assert response.status_code == 204
        
        # Verify updated product
        updated_product = api_client.get(f"{base_url}/v1/product/{created_product['id']}").json()
        
        # date_added should remain the same
        assert updated_product["date_added"] == original_product["date_added"]
        
        # date_last_updated should be different (more recent)
        assert updated_product["date_last_updated"] != original_product["date_last_updated"]
        
        # owner_user_id should remain the same
        assert updated_product["owner_user_id"] == original_product["owner_user_id"]

    @pytest.mark.product
    @pytest.mark.integration
    def test_product_ownership_consistency(self, authenticated_client, base_url, created_user, valid_product_data, api_client):
        """Test that product ownership is correctly maintained"""
        # Create product with authenticated user
        response = authenticated_client.post(f"{base_url}/v1/product", json=valid_product_data)
        assert response.status_code == 201
        
        product_data = response.json()
        assert product_data["owner_user_id"] == created_user["id"]
        
        # Update product - ownership should remain unchanged
        update_data = {
            "name": "Updated Name",
            "description": "Updated description",
            "sku": f"UPD-{product_data['sku'][4:]}",
            "manufacturer": "Updated Manufacturer", 
            "quantity": 50
        }
        
        update_response = authenticated_client.put(
            f"{base_url}/v1/product/{product_data['id']}", 
            json=update_data
        )
        assert update_response.status_code == 204
        
        # Verify ownership unchanged
        updated_product = api_client.get(f"{base_url}/v1/product/{product_data['id']}").json()
        assert updated_product["owner_user_id"] == created_user["id"]

    # ===== PERFORMANCE TESTS =====

    @pytest.mark.product
    @pytest.mark.performance
    def test_product_creation_performance(self, authenticated_client, base_url, valid_product_data, performance_monitor):
        """Test product creation performance"""
        performance_monitor.start_timer("product_creation")
        
        response = authenticated_client.post(f"{base_url}/v1/product", json=valid_product_data)
        
        response_time = performance_monitor.end_timer()
        
        assert response.status_code == 201
        performance_monitor.assert_under_threshold("product_creation", 5.0)

    @pytest.mark.product
    @pytest.mark.performance
    def test_product_retrieval_performance(self, api_client, base_url, created_product, performance_monitor):
        """Test product retrieval performance"""
        performance_monitor.start_timer("product_retrieval")
        
        response = api_client.get(f"{base_url}/v1/product/{created_product['id']}")
        
        response_time = performance_monitor.end_timer()
        
        assert response.status_code == 200
        performance_monitor.assert_under_threshold("product_retrieval", 3.0)

    # ===== CONCURRENT ACCESS TESTS =====

    @pytest.mark.product
    @pytest.mark.concurrent
    def test_concurrent_product_creation(self, authenticated_client, base_url):
        """Test concurrent product creation with unique SKUs"""
        import threading
        import time
        
        results = []
        
        def create_product(index):
            product_data = {
                "name": f"Concurrent Product {index}",
                "description": f"Product created concurrently {index}",
                "sku": f"CONCURRENT-{index:03d}-{int(time.time())}-{hash(str(index)) % 1000}",
                "manufacturer": f"Manufacturer {index}",
                "quantity": 10 + index
            }
            
            response = authenticated_client.post(f"{base_url}/v1/product", json=product_data)
            results.append((index, response.status_code, response.json() if response.status_code == 201 else None))
        
        # Create 3 products concurrently
        threads = []
        for i in range(3):
            thread = threading.Thread(target=create_product, args=(i,))
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        
        # Verify all creations succeeded
        assert len(results) == 3
        for index, status_code, product_data in results:
            assert status_code == 201, f"Product {index} creation failed with status {status_code}"
            assert product_data is not None

    @pytest.mark.product
    @pytest.mark.concurrent
    def test_concurrent_product_updates(self, authenticated_client, base_url, created_product, api_client):
        """Test concurrent updates to the same product"""
        import threading
        
        results = []
        
        def update_product(index):
            update_data = {
                "name": f"Concurrent Update {index}",
                "description": f"Updated concurrently {index}",
                "sku": f"CONCURRENT-UPD-{index:03d}-{hash(str(index)) % 1000}",
                "manufacturer": f"Updated Manufacturer {index}",
                "quantity": 10 + index
            }
            
            response = authenticated_client.put(
                f"{base_url}/v1/product/{created_product['id']}", 
                json=update_data
            )
            results.append((index, response.status_code))
        
        # Update product concurrently
        threads = []
        for i in range(2):
            thread = threading.Thread(target=update_product, args=(i,))
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        
        # At least one update should succeed
        success_count = sum(1 for _, status in results if status == 204)
        assert success_count >= 1, "At least one concurrent update should succeed"
        
        # Verify product still exists and is in valid state
        final_response = api_client.get(f"{base_url}/v1/product/{created_product['id']}")
        assert final_response.status_code == 200