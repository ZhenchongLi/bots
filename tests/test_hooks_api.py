"""
API integration tests for the hooks system.
"""
import pytest
import json
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch
from src.main import create_app
from src.hooks import hook_manager, HookType
from src.hooks.base import PrepareHook, PreprocessHook, HookResult, HookPriority


class TestAPIHook(PrepareHook):
    """Test hook for API testing."""
    
    def __init__(self, name="test_api_hook"):
        super().__init__(name, HookPriority.MEDIUM)
        self.execution_count = 0
        self.last_context = None
    
    async def execute(self, context, **kwargs):
        self.execution_count += 1
        self.last_context = context
        return HookResult(success=True, data={"api_test": True})


class FailingAPIHook(PrepareHook):
    """Hook that fails for API error testing."""
    
    def __init__(self):
        super().__init__("failing_api_hook", HookPriority.HIGH)
    
    async def execute(self, context, **kwargs):
        return HookResult(success=False, error="API test failure")


@pytest.fixture
def client():
    """Create test client."""
    app = create_app()
    return TestClient(app)


@pytest.fixture
def auth_headers():
    """Provide authentication headers for API requests."""
    # In a real test, you'd get a valid API key from your auth system
    return {"Authorization": "Bearer test-api-key"}


class TestHooksAPIEndpoints:
    """Test the hooks management API endpoints."""
    
    def setup_method(self):
        """Setup for each test method."""
        # Clean up any existing test hooks
        for hook_name in ["test_api_hook", "failing_api_hook"]:
            hook_manager.unregister_hook(hook_name)
    
    def teardown_method(self):
        """Cleanup after each test method."""
        # Clean up test hooks
        for hook_name in ["test_api_hook", "failing_api_hook"]:
            hook_manager.unregister_hook(hook_name)
    
    @patch('src.auth.client_auth.verify_api_key')
    def test_hooks_status_endpoint(self, mock_verify, client, auth_headers):
        """Test the hooks status endpoint."""
        # Mock the dependency function that is actually used by FastAPI
        mock_verify.return_value = {"client_id": "test", "permissions": ["read"]}
        
        response = client.get("/v1/hooks/status", headers=auth_headers)
        assert response.status_code == 200
        
        data = response.json()
        assert "status" in data
        assert data["status"] == "success"
        assert "summary" in data
        assert "hooks" in data
        
        # Check summary structure
        summary = data["summary"]
        assert "total_hooks" in summary
        assert "enabled_hooks" in summary
        assert "disabled_hooks" in summary
        
        # Check hooks structure
        hooks = data["hooks"]
        assert "prepare" in hooks
        assert "preprocess" in hooks
        assert "postprocess" in hooks
        assert "cleanup" in hooks
    
    @patch('src.auth.client_auth.verify_api_key')
    def test_hooks_list_endpoint(self, mock_verify, client, auth_headers):
        """Test the hooks list endpoint."""
        mock_verify.return_value = {"valid": True}
        
        # Test listing all hooks
        response = client.get("/v1/hooks/list", headers=auth_headers)
        assert response.status_code == 200
        
        data = response.json()
        assert "status" in data
        assert data["status"] == "success"
        assert "hooks" in data
        assert "count" in data
        assert isinstance(data["hooks"], list)
        
        # Test listing hooks by type
        response = client.get("/v1/hooks/list?hook_type=prepare", headers=auth_headers)
        assert response.status_code == 200
        
        data = response.json()
        assert "hooks" in data
        # All returned hooks should be prepare type
        for hook in data["hooks"]:
            assert hook["type"] == "prepare"
    
    @patch('src.auth.client_auth.verify_api_key')
    def test_hooks_list_invalid_type(self, mock_verify, client, auth_headers):
        """Test hooks list endpoint with invalid type."""
        mock_verify.return_value = {"valid": True}
        
        response = client.get("/v1/hooks/list?hook_type=invalid", headers=auth_headers)
        assert response.status_code == 400
        
        data = response.json()
        assert "detail" in data
        assert "Invalid hook type" in data["detail"]
    
    @patch('src.auth.client_auth.verify_api_key')
    def test_enable_disable_hook_endpoints(self, mock_verify, client, auth_headers):
        """Test enable and disable hook endpoints."""
        mock_verify.return_value = {"valid": True}
        
        # Register a test hook
        test_hook = TestAPIHook()
        hook_manager.register_hook(test_hook)
        
        # Test disable hook
        response = client.post("/v1/hooks/disable/test_api_hook", headers=auth_headers)
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "success"
        assert "disabled successfully" in data["message"]
        assert not test_hook.enabled
        
        # Test enable hook
        response = client.post("/v1/hooks/enable/test_api_hook", headers=auth_headers)
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "success"
        assert "enabled successfully" in data["message"]
        assert test_hook.enabled
    
    @patch('src.auth.client_auth.verify_api_key')
    def test_enable_disable_nonexistent_hook(self, mock_verify, client, auth_headers):
        """Test enable/disable endpoints with nonexistent hook."""
        mock_verify.return_value = {"valid": True}
        
        response = client.post("/v1/hooks/enable/nonexistent_hook", headers=auth_headers)
        assert response.status_code == 404
        assert "not found" in response.json()["detail"]
        
        response = client.post("/v1/hooks/disable/nonexistent_hook", headers=auth_headers)
        assert response.status_code == 404
        assert "not found" in response.json()["detail"]
    
    @patch('src.auth.client_auth.verify_api_key')
    def test_hook_info_endpoint(self, mock_verify, client, auth_headers):
        """Test the hook info endpoint."""
        mock_verify.return_value = {"valid": True}
        
        # Register a test hook
        test_hook = TestAPIHook()
        hook_manager.register_hook(test_hook)
        
        response = client.get("/v1/hooks/info/test_api_hook", headers=auth_headers)
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "success"
        assert "hook" in data
        
        hook_info = data["hook"]
        assert hook_info["name"] == "test_api_hook"
        assert hook_info["type"] == "prepare"
        assert hook_info["enabled"] is True
        assert "priority" in hook_info
        assert "class" in hook_info
    
    @patch('src.auth.client_auth.verify_api_key')
    def test_hook_info_nonexistent(self, mock_verify, client, auth_headers):
        """Test hook info endpoint with nonexistent hook."""
        mock_verify.return_value = {"valid": True}
        
        response = client.get("/v1/hooks/info/nonexistent_hook", headers=auth_headers)
        assert response.status_code == 404
        assert "not found" in response.json()["detail"]
    
    @patch('src.auth.client_auth.verify_api_key')
    def test_hook_types_endpoint(self, mock_verify, client, auth_headers):
        """Test the hook types endpoint."""
        mock_verify.return_value = {"valid": True}
        
        response = client.get("/v1/hooks/types", headers=auth_headers)
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "success"
        assert "hook_types" in data
        
        hook_types = data["hook_types"]
        assert len(hook_types) >= 4  # prepare, preprocess, postprocess, cleanup
        
        # Check structure of hook types
        for hook_type in hook_types:
            assert "value" in hook_type
            assert "description" in hook_type
    
    def test_hooks_api_without_auth(self, client):
        """Test hooks API endpoints without authentication."""
        endpoints = [
            "/v1/hooks/status",
            "/v1/hooks/list",
            "/v1/hooks/types",
            "/v1/hooks/info/test_hook"
        ]
        
        for endpoint in endpoints:
            response = client.get(endpoint)
            # Should require authentication
            assert response.status_code in [401, 403]
        
        post_endpoints = [
            "/v1/hooks/enable/test_hook",
            "/v1/hooks/disable/test_hook"
        ]
        
        for endpoint in post_endpoints:
            response = client.post(endpoint)
            # Should require authentication
            assert response.status_code in [401, 403]


class TestHooksIntegrationWithChatAPI:
    """Test hooks integration with chat completions API."""
    
    def setup_method(self):
        """Setup for each test method."""
        # Clean up any existing test hooks
        for hook_name in ["test_api_hook", "failing_api_hook"]:
            hook_manager.unregister_hook(hook_name)
    
    def teardown_method(self):
        """Cleanup after each test method."""
        # Clean up test hooks
        for hook_name in ["test_api_hook", "failing_api_hook"]:
            hook_manager.unregister_hook(hook_name)
    
    @patch('src.auth.client_auth.require_chat_permission')
    @patch('src.core.model_manager.model_manager.is_model_available')
    @patch('src.core.model_manager.model_manager.process_model_request')
    @patch('src.core.model_manager.model_manager.get_model_config')
    @patch('src.core.platform_clients.PlatformClientFactory.create_client')
    @patch('src.database.connection.get_db_session')
    def test_hooks_execution_in_chat_completions(
        self, mock_get_db, mock_create_client, mock_get_config, 
        mock_process_request, mock_is_available, mock_auth, client
    ):
        """Test that hooks are executed during chat completions."""
        # Setup mocks
        mock_auth.return_value = {"valid": True}
        mock_is_available.return_value = True
        mock_process_request.return_value = ({"model": "gpt-3.5-turbo"}, "gpt-3.5-turbo")
        mock_get_config.return_value = {"type": "openai"}
        mock_get_db.return_value.__aenter__.return_value = AsyncMock()
        
        # Mock the platform client
        mock_client = AsyncMock()
        mock_client.make_request.return_value = {
            "json": {
                "choices": [{"message": {"content": "Test response"}}],
                "usage": {"total_tokens": 10}
            },
            "status_code": 200
        }
        mock_create_client.return_value = mock_client
        
        # Register a test hook
        test_hook = TestAPIHook("integration_test_hook")
        hook_manager.register_hook(test_hook)
        
        # Make chat completion request
        chat_request = {
            "model": "gpt-3.5-turbo",
            "messages": [{"role": "user", "content": "Hello, test!"}],
            "stream": False
        }
        
        response = client.post(
            "/v1/chat/completions",
            json=chat_request,
            headers={"Authorization": "Bearer test-key"}
        )
        
        assert response.status_code == 200
        
        # Verify hook was executed
        assert test_hook.execution_count > 0
        assert test_hook.last_context is not None
        
        # Verify hook received correct context
        context = test_hook.last_context
        assert "request_data" in context
        assert "messages" in context["request_data"]
        assert context["request_data"]["messages"][0]["content"] == "Hello, test!"
    
    @patch('src.auth.client_auth.require_chat_permission')
    @patch('src.core.model_manager.model_manager.is_model_available')
    @patch('src.core.model_manager.model_manager.process_model_request')
    @patch('src.core.model_manager.model_manager.get_model_config')
    @patch('src.core.platform_clients.PlatformClientFactory.create_client')
    @patch('src.database.connection.get_db_session')
    def test_hooks_error_handling_in_chat_api(
        self, mock_get_db, mock_create_client, mock_get_config, 
        mock_process_request, mock_is_available, mock_auth, client
    ):
        """Test hooks error handling in chat completions API."""
        # Setup mocks
        mock_auth.return_value = {"valid": True}
        mock_is_available.return_value = True
        mock_process_request.return_value = ({"model": "gpt-3.5-turbo"}, "gpt-3.5-turbo")
        mock_get_config.return_value = {"type": "openai"}
        mock_get_db.return_value.__aenter__.return_value = AsyncMock()
        
        # Mock the platform client
        mock_client = AsyncMock()
        mock_client.make_request.return_value = {
            "json": {
                "choices": [{"message": {"content": "Test response"}}],
                "usage": {"total_tokens": 10}
            },
            "status_code": 200
        }
        mock_create_client.return_value = mock_client
        
        # Register a failing hook
        failing_hook = FailingAPIHook()
        hook_manager.register_hook(failing_hook)
        
        # Make chat completion request
        chat_request = {
            "model": "gpt-3.5-turbo",
            "messages": [{"role": "user", "content": "Hello, test!"}],
            "stream": False
        }
        
        response = client.post(
            "/v1/chat/completions",
            json=chat_request,
            headers={"Authorization": "Bearer test-key"}
        )
        
        # Request should still succeed even with failing hook
        assert response.status_code == 200
        
        # Verify the main response is still returned
        response_data = response.json()
        assert "choices" in response_data
    
    @patch('src.auth.client_auth.require_chat_permission')  
    @patch('src.core.model_manager.model_manager.is_model_available')
    @patch('src.core.model_manager.model_manager.process_model_request')
    @patch('src.core.model_manager.model_manager.get_model_config')
    @patch('src.core.platform_clients.PlatformClientFactory.create_client')
    @patch('src.database.connection.get_db_session')
    def test_hooks_modify_request_in_chat_api(
        self, mock_get_db, mock_create_client, mock_get_config, 
        mock_process_request, mock_is_available, mock_auth, client
    ):
        """Test that hooks can modify the request in chat completions API."""
        # Setup mocks
        mock_auth.return_value = {"valid": True}
        mock_is_available.return_value = True
        mock_process_request.return_value = ({"model": "gpt-3.5-turbo"}, "gpt-3.5-turbo")
        mock_get_config.return_value = {"type": "openai"}
        mock_get_db.return_value.__aenter__.return_value = AsyncMock()
        
        # Mock the platform client to capture the actual request sent
        mock_client = AsyncMock()
        mock_client.make_request.return_value = {
            "json": {
                "choices": [{"message": {"content": "Test response"}}],
                "usage": {"total_tokens": 10}
            },
            "status_code": 200
        }
        mock_create_client.return_value = mock_client
        
        # Create a hook that modifies the request
        class RequestModifyingHook(PreprocessHook):
            def __init__(self):
                super().__init__("request_modifying_hook", HookPriority.HIGH)
            
            async def execute(self, context, **kwargs):
                request_data = context.get("request_data", {})
                
                # Modify temperature and max_tokens
                modified_request = request_data.copy()
                modified_request["temperature"] = 0.5
                modified_request["max_tokens"] = 1000
                
                return HookResult(
                    success=True,
                    data={"request_data": modified_request}
                )
        
        modifying_hook = RequestModifyingHook()
        hook_manager.register_hook(modifying_hook)
        
        # Make chat completion request without temperature and max_tokens
        chat_request = {
            "model": "gpt-3.5-turbo", 
            "messages": [{"role": "user", "content": "Hello!"}],
            "stream": False
        }
        
        response = client.post(
            "/v1/chat/completions",
            json=chat_request,
            headers={"Authorization": "Bearer test-key"}
        )
        
        assert response.status_code == 200
        
        # Verify the request was modified by checking what was sent to the platform client
        mock_client.make_request.assert_called_once()
        call_args = mock_client.make_request.call_args
        sent_request = call_args[1]["json_data"]
        
        # The hook should have added these parameters
        assert sent_request["temperature"] == 0.5
        assert sent_request["max_tokens"] == 1000
        
        # Cleanup
        hook_manager.unregister_hook("request_modifying_hook")


class TestHooksAPIErrorHandling:
    """Test error handling in hooks API endpoints."""
    
    @patch('src.auth.client_auth.verify_api_key')
    def test_hooks_api_server_errors(self, mock_verify, client, auth_headers):
        """Test hooks API endpoints handle server errors gracefully."""
        mock_verify.return_value = {"valid": True}
        
        # Test with hook manager that raises exceptions
        with patch.object(hook_manager, 'get_hooks_status') as mock_status:
            mock_status.side_effect = Exception("Database error")
            
            response = client.get("/v1/hooks/status", headers=auth_headers)
            assert response.status_code == 500
            assert "error" in response.json()["detail"].lower()
    
    @patch('src.auth.client_auth.verify_api_key')
    def test_hooks_api_validation_errors(self, mock_verify, client, auth_headers):
        """Test hooks API endpoints validation."""
        mock_verify.return_value = {"valid": True}
        
        # Test with invalid hook type parameter
        response = client.get("/v1/hooks/list?hook_type=", headers=auth_headers)
        assert response.status_code == 400
        
        # Test with hook name containing invalid characters
        response = client.post("/v1/hooks/enable/", headers=auth_headers)
        assert response.status_code in [404, 422]  # Depending on routing implementation


if __name__ == "__main__":
    pytest.main([__file__])