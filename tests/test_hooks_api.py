"""
API integration tests for the hooks system.
"""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch

from src.main import create_app
from src.hooks import hook_manager, HookType
from src.hooks.base import PrepareHook, PreprocessHook, HookResult, HookPriority
from src.auth.client_auth import verify_api_key, require_chat_permission


# Mock authentication functions
async def mock_verify_api_key_admin():
    return {"client_id": "test", "permissions": ["read", "admin"]}

async def mock_require_chat_permission():
    return {"client_id": "test", "permissions": ["chat"]}


@pytest.fixture
def app():
    """Create a FastAPI app instance for testing."""
    app = create_app()
    return app

@pytest.fixture
def client(app):
    """Create a TestClient with admin-level authentication override."""
    app.dependency_overrides[verify_api_key] = mock_verify_api_key_admin
    return TestClient(app)

@pytest.fixture
def chat_client(app):
    """Create a TestClient with chat-level authentication override."""
    app.dependency_overrides[require_chat_permission] = mock_require_chat_permission
    # Also need to provide a basic verify_api_key for other routes if any are hit
    app.dependency_overrides[verify_api_key] = mock_verify_api_key_admin
    return TestClient(app)


@pytest.fixture
def auth_headers():
    """Provide authentication headers for API requests."""
    return {"Authorization": "Bearer test-api-key"}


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


class TestHooksAPIEndpoints:
    """Test the hooks management API endpoints."""
    
    def setup_method(self):
        for hook_name in ["test_api_hook", "failing_api_hook", "integration_test_hook", "request_modifying_hook"]:
            if hook_manager.get_hook(hook_name):
                hook_manager.unregister_hook(hook_name)
    
    def teardown_method(self):
        for hook_name in ["test_api_hook", "failing_api_hook", "integration_test_hook", "request_modifying_hook"]:
            if hook_manager.get_hook(hook_name):
                hook_manager.unregister_hook(hook_name)

    def test_hooks_status_endpoint(self, client, auth_headers):
        """Test the hooks status endpoint."""
        response = client.get("/v1/hooks/status", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert "summary" in data
        assert "hooks" in data

    def test_hooks_list_endpoint(self, client, auth_headers):
        """Test the hooks list endpoint."""
        response = client.get("/v1/hooks/list", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert "hooks" in data
        
        response = client.get("/v1/hooks/list?hook_type=prepare", headers=auth_headers)
        assert response.status_code == 200
        for hook in response.json()["hooks"]:
            assert hook["type"] == "prepare"

    def test_hooks_list_invalid_type(self, client, auth_headers):
        """Test hooks list endpoint with invalid type."""
        response = client.get("/v1/hooks/list?hook_type=invalid", headers=auth_headers)
        assert response.status_code == 400
        assert "Invalid hook type" in response.json()["detail"]

    def test_enable_disable_hook_endpoints(self, client, auth_headers):
        """Test enable and disable hook endpoints."""
        test_hook = TestAPIHook()
        hook_manager.register_hook(test_hook)
        
        response = client.post(f"/v1/hooks/disable/{test_hook.name}", headers=auth_headers)
        assert response.status_code == 200
        assert "disabled successfully" in response.json()["message"]
        assert not test_hook.enabled
        
        response = client.post(f"/v1/hooks/enable/{test_hook.name}", headers=auth_headers)
        assert response.status_code == 200
        assert "enabled successfully" in response.json()["message"]
        assert test_hook.enabled

    def test_enable_disable_nonexistent_hook(self, client, auth_headers):
        """Test enable/disable endpoints with nonexistent hook."""
        response = client.post("/v1/hooks/enable/nonexistent_hook", headers=auth_headers)
        assert response.status_code == 404
        
        response = client.post("/v1/hooks/disable/nonexistent_hook", headers=auth_headers)
        assert response.status_code == 404

    def test_hook_info_endpoint(self, client, auth_headers):
        """Test the hook info endpoint."""
        test_hook = TestAPIHook()
        hook_manager.register_hook(test_hook)
        
        response = client.get(f"/v1/hooks/info/{test_hook.name}", headers=auth_headers)
        assert response.status_code == 200
        hook_info = response.json()["hook"]
        assert hook_info["name"] == test_hook.name

    def test_hook_info_nonexistent(self, client, auth_headers):
        """Test hook info endpoint with nonexistent hook."""
        response = client.get("/v1/hooks/info/nonexistent_hook", headers=auth_headers)
        assert response.status_code == 404

    def test_hook_types_endpoint(self, client, auth_headers):
        """Test the hook types endpoint."""
        response = client.get("/v1/hooks/types", headers=auth_headers)
        assert response.status_code == 200
        assert "hook_types" in response.json()

    def test_hooks_api_without_auth(self, app, auth_headers):
        """Test hooks API endpoints without authentication."""
        app.dependency_overrides.clear()
        client = TestClient(app)
        
        endpoints = ["/v1/hooks/status", "/v1/hooks/list", "/v1/hooks/types"]
        for endpoint in endpoints:
            response = client.get(endpoint, headers=auth_headers)
            assert response.status_code == 401

        post_endpoints = ["/v1/hooks/enable/test", "/v1/hooks/disable/test"]
        for endpoint in post_endpoints:
            response = client.post(endpoint, headers=auth_headers)
            assert response.status_code == 401


class TestHooksIntegrationWithChatAPI:
    """Test hooks integration with chat completions API."""

    def setup_method(self):
        for hook_name in ["test_api_hook", "failing_api_hook", "integration_test_hook", "request_modifying_hook"]:
            if hook_manager.get_hook(hook_name):
                hook_manager.unregister_hook(hook_name)
    
    def teardown_method(self):
        for hook_name in ["test_api_hook", "failing_api_hook", "integration_test_hook", "request_modifying_hook"]:
            if hook_manager.get_hook(hook_name):
                hook_manager.unregister_hook(hook_name)

    @patch('src.core.model_manager.model_manager.is_model_available', return_value=True)
    @patch('src.core.model_manager.model_manager.process_model_request', return_value=({"model": "gpt-3.5-turbo"}, "gpt-3.5-turbo"))
    @patch('src.core.model_manager.model_manager.get_model_config', return_value={"type": "openai"})
    @patch('src.core.platform_clients.PlatformClientFactory.create_client')
    @patch('src.database.connection.get_db_session')
    def test_hooks_execution_in_chat_completions(
        self, mock_get_db, mock_create_client, mock_get_config, 
        mock_process_request, mock_is_available, chat_client, auth_headers
    ):
        """Test that hooks are executed during chat completions."""
        mock_get_db.return_value.__aenter__.return_value = AsyncMock()
        mock_client = AsyncMock()
        mock_client.make_request.return_value = {"json": {"choices": [{"message": {"content": "Test response"}}]}, "status_code": 200}
        mock_create_client.return_value = mock_client
        
        test_hook = TestAPIHook("integration_test_hook")
        hook_manager.register_hook(test_hook)
        
        chat_request = {"model": "gpt-3.5-turbo", "messages": [{"role": "user", "content": "Hello, test!"}]}
        response = chat_client.post("/v1/chat/completions", json=chat_request, headers=auth_headers)
        
        assert response.status_code == 200
        assert test_hook.execution_count > 0
        assert test_hook.last_context is not None

    @patch('src.core.model_manager.model_manager.is_model_available', return_value=True)
    @patch('src.core.model_manager.model_manager.process_model_request', return_value=({"model": "gpt-3.5-turbo"}, "gpt-3.5-turbo"))
    @patch('src.core.model_manager.model_manager.get_model_config', return_value={"type": "openai"})
    @patch('src.core.platform_clients.PlatformClientFactory.create_client')
    @patch('src.database.connection.get_db_session')
    def test_hooks_error_handling_in_chat_api(
        self, mock_get_db, mock_create_client, mock_get_config, 
        mock_process_request, mock_is_available, chat_client, auth_headers
    ):
        """Test hooks error handling in chat completions API."""
        mock_get_db.return_value.__aenter__.return_value = AsyncMock()
        mock_client = AsyncMock()
        mock_client.make_request.return_value = {"json": {"choices": [{"message": {"content": "Test response"}}]}, "status_code": 200}
        mock_create_client.return_value = mock_client

        failing_hook = FailingAPIHook()
        hook_manager.register_hook(failing_hook)
        
        chat_request = {"model": "gpt-3.5-turbo", "messages": [{"role": "user", "content": "Hello, test!"}]}
        response = chat_client.post("/v1/chat/completions", json=chat_request, headers=auth_headers)
        
        assert response.status_code == 200
        assert "choices" in response.json()

    @patch('src.core.model_manager.model_manager.is_model_available', return_value=True)
    @patch('src.core.model_manager.model_manager.process_model_request', return_value=({"model": "gpt-3.5-turbo"}, "gpt-3.5-turbo"))
    @patch('src.core.model_manager.model_manager.get_model_config', return_value={"type": "openai"})
    @patch('src.core.platform_clients.PlatformClientFactory.create_client')
    @patch('src.database.connection.get_db_session')
    def test_hooks_modify_request_in_chat_api(
        self, mock_get_db, mock_create_client, mock_get_config, 
        mock_process_request, mock_is_available, chat_client, auth_headers
    ):
        """Test that hooks can modify the request in chat completions API."""
        mock_get_db.return_value.__aenter__.return_value = AsyncMock()
        mock_client = AsyncMock()
        mock_client.make_request.return_value = {"json": {"choices": [{"message": {"content": "Test response"}}]}, "status_code": 200}
        mock_create_client.return_value = mock_client

        class RequestModifyingHook(PreprocessHook):
            def __init__(self):
                super().__init__("request_modifying_hook", HookPriority.HIGH)
            async def execute(self, context, **kwargs):
                request_data = context.get("request_data", {})
                modified_request = request_data.copy()
                modified_request["temperature"] = 0.5
                return HookResult(success=True, data={"request_data": modified_request})

        modifying_hook = RequestModifyingHook()
        hook_manager.register_hook(modifying_hook)
        
        chat_request = {"model": "gpt-3.5-turbo", "messages": [{"role": "user", "content": "Hello!"}]}
        response = chat_client.post("/v1/chat/completions", json=chat_request, headers=auth_headers)
        
        assert response.status_code == 200
        mock_client.make_request.assert_called_once()
        sent_request = mock_client.make_request.call_args[1]["json_data"]
        assert sent_request["temperature"] == 0.5
