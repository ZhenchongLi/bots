"""
Tests for adapter manager functionality.
"""
import pytest
from unittest.mock import patch, MagicMock

from src.adapters.manager import AdapterManager
from src.adapters.coze_adapter import CozeAdapter
from src.adapters.base import adapter_registry


class TestAdapterManager:
    """Test adapter manager functionality."""
    
    @pytest.fixture
    def manager(self):
        """Create adapter manager instance."""
        return AdapterManager()
    
    @pytest.fixture
    def coze_config(self):
        """Create Coze configuration."""
        return {
            "api_key": "test-key",
            "base_url": "https://api.coze.com/v1",
            "timeout": 300,
            "enabled": True
        }
    
    def test_manager_initialization(self, manager):
        """Test adapter manager initialization."""
        assert manager._current_adapter is None
        # Check that built-in adapters are registered
        assert "coze" in adapter_registry.list_platforms()
    
    def test_initialize_coze_adapter(self, manager, coze_config):
        """Test initializing Coze adapter."""
        success = manager.initialize_adapter("coze", coze_config)
        
        assert success is True
        assert manager._current_adapter is not None
        assert isinstance(manager._current_adapter, CozeAdapter)
    
    def test_initialize_unknown_adapter(self, manager):
        """Test initializing unknown adapter fails gracefully."""
        config = {"api_key": "test"}
        success = manager.initialize_adapter("unknown_platform", config)
        
        assert success is False
        assert manager._current_adapter is None
    
    def test_get_current_adapter(self, manager, coze_config):
        """Test getting current adapter."""
        # Initially no adapter
        adapter = manager.get_current_adapter()
        assert adapter is None
        
        # After initialization
        manager.initialize_adapter("coze", coze_config)
        adapter = manager.get_current_adapter()
        assert adapter is not None
        assert isinstance(adapter, CozeAdapter)
    
    def test_is_platform_supported(self, manager):
        """Test checking if platform is supported."""
        assert manager.is_platform_supported("coze") is True
        assert manager.is_platform_supported("unknown") is False
    
    def test_get_supported_platforms(self, manager):
        """Test getting supported platforms."""
        platforms = manager.get_supported_platforms()
        assert isinstance(platforms, list)
        assert "coze" in platforms
    
    @pytest.mark.asyncio
    async def test_process_request_without_adapter(self, manager):
        """Test processing request without adapter raises error."""
        with pytest.raises(RuntimeError, match="No adapter initialized"):
            await manager.process_request("/chat/completions", "POST", {})


class TestAdapterRegistry:
    """Test adapter registry functionality."""
    
    def test_register_adapter(self):
        """Test registering new adapter."""
        from src.adapters.base import BasePlatformAdapter
        
        # Create mock adapter class that inherits from BasePlatformAdapter
        class MockAdapter(BasePlatformAdapter):
            def __init__(self, config):
                super().__init__(config)
            
            def get_platform_name(self):
                return "mock"
            
            def get_supported_endpoints(self):
                return ["/chat/completions"]
        
        adapter_registry.register("mock", MockAdapter)
        assert "mock" in adapter_registry.list_platforms()
        
        # Clean up
        adapter_registry._adapters.pop("mock", None)
    
    def test_get_adapter(self):
        """Test getting adapter instance."""
        config = {
            "api_key": "test",
            "base_url": "https://api.coze.com/v1",
            "enabled": True
        }
        adapter = adapter_registry.get_adapter("coze", config)
        
        assert adapter is not None
        assert isinstance(adapter, CozeAdapter)
    
    def test_get_unknown_adapter_returns_none(self):
        """Test getting unknown adapter returns None."""
        config = {"api_key": "test"}
        adapter = adapter_registry.get_adapter("unknown", config)
        
        assert adapter is None
    
    def test_list_platforms(self):
        """Test listing registered platforms."""
        platforms = adapter_registry.list_platforms()
        assert isinstance(platforms, list)
        assert "coze" in platforms