"""
Tests for the hooks system.
"""
import pytest
from unittest.mock import AsyncMock, Mock
from src.hooks import (
    BaseHook, PrepareHook, PreprocessHook, PostprocessHook, HookType, HookPriority, 
    HookResult, HookContext, hook_manager
)
from src.hooks.builtin import PromptEnhancerHook, RequestPreprocessorHook, ContextAwareHook, OfficeAIPostprocessHook
from src.hooks.manager import HookManager


class TestHook(PrepareHook):
    """Test hook for testing purposes."""
    
    def __init__(self, name="test_hook", should_fail=False):
        super().__init__(name, HookPriority.MEDIUM)
        self.should_fail = should_fail
        self.execute_count = 0
    
    async def execute(self, context, **kwargs):
        self.execute_count += 1
        if self.should_fail:
            return HookResult(success=False, error="Test error")
        return HookResult(success=True, data={"test": "data"})


@pytest.fixture
def clean_hook_manager():
    """Provide a clean hook manager for testing."""
    manager = HookManager()
    return manager


@pytest.fixture
def sample_context():
    """Provide a sample hook context for testing."""
    return HookContext(
        request_data={
            "model": "gpt-3.5-turbo",
            "messages": [
                {"role": "user", "content": "Hello, how are you?"}
            ]
        },
        user_data={"preferences": {"theme": "dark"}},
        session_id="test-session-123",
        user_identifier="test-user",
        model_config={"type": "openai", "api_key": "test-key"}
    )


class TestHookResult:
    """Test HookResult class."""
    
    def test_hook_result_success(self):
        result = HookResult(success=True, data={"key": "value"})
        assert result.success is True
        assert result.data == {"key": "value"}
        assert result.error is None
        assert result.skip_remaining is False
    
    def test_hook_result_failure(self):
        result = HookResult(success=False, error="Test error")
        assert result.success is False
        assert result.error == "Test error"
        assert result.data == {}
        assert result.skip_remaining is False
    
    def test_hook_result_skip_remaining(self):
        result = HookResult(success=True, skip_remaining=True)
        assert result.skip_remaining is True


class TestHookContext:
    """Test HookContext class."""
    
    def test_hook_context_creation(self, sample_context):
        assert sample_context.session_id == "test-session-123"
        assert sample_context.user_identifier == "test-user"
        assert sample_context.request_data["model"] == "gpt-3.5-turbo"
        assert sample_context.user_data["preferences"]["theme"] == "dark"
    
    def test_hook_context_to_dict(self, sample_context):
        context_dict = sample_context.to_dict()
        assert "request_data" in context_dict
        assert "user_data" in context_dict
        assert "session_id" in context_dict
        assert "user_identifier" in context_dict
        assert "model_config" in context_dict
        assert "metadata" in context_dict


class TestHookManager:
    """Test HookManager class."""
    
    def test_register_hook(self, clean_hook_manager):
        test_hook = TestHook("test_hook_1")
        clean_hook_manager.register_hook(test_hook)
        
        retrieved_hook = clean_hook_manager.get_hook("test_hook_1")
        assert retrieved_hook is test_hook
        
        hooks = clean_hook_manager.list_hooks(HookType.PREPARE)
        assert len(hooks) == 1
        assert hooks[0] is test_hook
    
    def test_unregister_hook(self, clean_hook_manager):
        test_hook = TestHook("test_hook_2")
        clean_hook_manager.register_hook(test_hook)
        
        assert clean_hook_manager.get_hook("test_hook_2") is test_hook
        
        success = clean_hook_manager.unregister_hook("test_hook_2")
        assert success is True
        assert clean_hook_manager.get_hook("test_hook_2") is None
    
    def test_unregister_nonexistent_hook(self, clean_hook_manager):
        success = clean_hook_manager.unregister_hook("nonexistent")
        assert success is False
    
    def test_hook_priority_ordering(self, clean_hook_manager):
        high_priority_hook = TestHook("high", False)
        high_priority_hook.priority = HookPriority.HIGH
        
        low_priority_hook = TestHook("low", False)
        low_priority_hook.priority = HookPriority.LOW
        
        clean_hook_manager.register_hook(low_priority_hook)
        clean_hook_manager.register_hook(high_priority_hook)
        
        hooks = clean_hook_manager.list_hooks(HookType.PREPARE)
        assert len(hooks) == 2
        assert hooks[0] is high_priority_hook  # Higher priority should come first
        assert hooks[1] is low_priority_hook
    
    @pytest.mark.asyncio
    async def test_execute_hooks_success(self, clean_hook_manager, sample_context):
        test_hook = TestHook("success_hook")
        clean_hook_manager.register_hook(test_hook)
        
        results = await clean_hook_manager.execute_hooks(HookType.PREPARE, sample_context)
        
        assert len(results) == 1
        assert results[0].success is True
        assert results[0].data == {"test": "data"}
        assert test_hook.execute_count == 1
    
    @pytest.mark.asyncio
    async def test_execute_hooks_failure(self, clean_hook_manager, sample_context):
        test_hook = TestHook("failure_hook", should_fail=True)
        clean_hook_manager.register_hook(test_hook)
        
        results = await clean_hook_manager.execute_hooks(HookType.PREPARE, sample_context)
        
        assert len(results) == 1
        assert results[0].success is False
        assert results[0].error == "Test error"
    
    @pytest.mark.asyncio
    async def test_execute_hooks_skip_remaining(self, clean_hook_manager, sample_context):
        class SkipHook(PrepareHook):
            def __init__(self):
                super().__init__("skip_hook", HookPriority.HIGH)
                self.executed = False
            
            async def execute(self, context, **kwargs):
                self.executed = True
                return HookResult(success=True, skip_remaining=True)
        
        skip_hook = SkipHook()
        normal_hook = TestHook("normal_hook")
        
        clean_hook_manager.register_hook(skip_hook)
        clean_hook_manager.register_hook(normal_hook)
        
        results = await clean_hook_manager.execute_hooks(HookType.PREPARE, sample_context)
        
        assert len(results) == 1  # Only skip_hook should execute
        assert skip_hook.executed is True
        assert normal_hook.execute_count == 0
    
    def test_enable_disable_hook(self, clean_hook_manager):
        test_hook = TestHook("toggle_hook")
        clean_hook_manager.register_hook(test_hook)
        
        # Test disable
        success = clean_hook_manager.disable_hook("toggle_hook")
        assert success is True
        assert test_hook.enabled is False
        
        # Test enable
        success = clean_hook_manager.enable_hook("toggle_hook")
        assert success is True
        assert test_hook.enabled is True
    
    def test_get_hooks_status(self, clean_hook_manager):
        test_hook = TestHook("status_hook")
        clean_hook_manager.register_hook(test_hook)
        
        status = clean_hook_manager.get_hooks_status()
        
        assert "prepare" in status
        assert len(status["prepare"]) == 1
        assert status["prepare"][0]["name"] == "status_hook"
        assert status["prepare"][0]["enabled"] is True


class TestBuiltinHooks:
    """Test built-in hooks."""
    
    @pytest.mark.asyncio
    async def test_prompt_enhancer_hook(self, sample_context):
        hook = PromptEnhancerHook()
        
        result = await hook.execute(sample_context.to_dict())
        
        assert result.success is True
        assert "enhanced" in result.data
        assert "request_data" in result.data
        
        # Check if messages were enhanced
        enhanced_request = result.data["request_data"]
        enhanced_messages = enhanced_request["messages"]
        
        # The message should be enhanced with template
        original_content = "Hello, how are you?"
        enhanced_content = enhanced_messages[0]["content"]
        assert original_content in enhanced_content
        assert len(enhanced_content) > len(original_content)
    
    @pytest.mark.asyncio
    async def test_request_preprocessor_hook(self, sample_context):
        hook = RequestPreprocessorHook()
        
        result = await hook.execute(sample_context.to_dict())
        
        assert result.success is True
        assert "request_data" in result.data
        assert "modifications" in result.data
        
        # Check if request was modified
        processed_request = result.data["request_data"]
        
        # Should have added max_tokens and temperature
        assert "max_tokens" in processed_request
        assert "temperature" in processed_request
        assert processed_request["temperature"] == 0.7
    
    @pytest.mark.asyncio
    async def test_context_aware_hook(self, sample_context):
        hook = ContextAwareHook()
        
        result = await hook.execute(sample_context.to_dict())
        
        assert result.success is True
        assert "context_added" in result.data
        
        # With session_id and user_data, context should be added
        assert result.data["context_added"] is True
        assert "context_info" in result.data
    
    @pytest.mark.asyncio
    async def test_officeai_postprocess_hook_chat_completion(self):
        """Test OfficeAI postprocess hook with chat completion response."""
        hook = OfficeAIPostprocessHook()
        
        # Mock chat completion response
        response_data = {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": "Hello! How can I help you today?"
                    },
                    "finish_reason": "stop"
                }
            ]
        }
        
        context = {"metadata": {"response_data": response_data}}
        result = await hook.execute(context)
        
        assert result.success is True
        assert result.data["suffix_added"] is True
        
        modified_response = result.data["response_data"]
        modified_content = modified_response["choices"][0]["message"]["content"]
        assert modified_content.endswith("\n\nPowered by OfficeAI")
        assert "Hello! How can I help you today?" in modified_content
    
    @pytest.mark.asyncio
    async def test_officeai_postprocess_hook_text_completion(self):
        """Test OfficeAI postprocess hook with text completion response."""
        hook = OfficeAIPostprocessHook()
        
        # Mock text completion response
        response_data = {
            "choices": [
                {
                    "text": "This is a generated text response.",
                    "finish_reason": "stop"
                }
            ]
        }
        
        context = {"metadata": {"response_data": response_data}}
        result = await hook.execute(context)
        
        assert result.success is True
        assert result.data["suffix_added"] is True
        
        modified_response = result.data["response_data"]
        modified_text = modified_response["choices"][0]["text"]
        assert modified_text.endswith("\n\nPowered by OfficeAI")
        assert "This is a generated text response." in modified_text
    
    @pytest.mark.asyncio
    async def test_officeai_postprocess_hook_direct_content(self):
        """Test OfficeAI postprocess hook with direct content response."""
        hook = OfficeAIPostprocessHook()
        
        # Mock direct content response
        response_data = {
            "content": "Direct response content here."
        }
        
        context = {"metadata": {"response_data": response_data}}
        result = await hook.execute(context)
        
        assert result.success is True
        assert result.data["suffix_added"] is True
        
        modified_response = result.data["response_data"]
        modified_content = modified_response["content"]
        assert modified_content.endswith("\n\nPowered by OfficeAI")
        assert "Direct response content here." in modified_content
    
    @pytest.mark.asyncio
    async def test_officeai_postprocess_hook_no_duplicate(self):
        """Test that OfficeAI postprocess hook doesn't add duplicate suffixes."""
        hook = OfficeAIPostprocessHook()
        
        # Response already has the suffix
        response_data = {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": "Hello!\n\nPowered by OfficeAI"
                    }
                }
            ]
        }
        
        context = {"metadata": {"response_data": response_data}}
        result = await hook.execute(context)
        
        assert result.success is True
        assert result.data["suffix_added"] is False  # Should not add duplicate
        
        modified_response = result.data["response_data"]
        modified_content = modified_response["choices"][0]["message"]["content"]
        # Should only appear once
        assert modified_content.count("Powered by OfficeAI") == 1
    
    @pytest.mark.asyncio
    async def test_officeai_postprocess_hook_empty_response(self):
        """Test OfficeAI postprocess hook with empty response."""
        hook = OfficeAIPostprocessHook()
        
        context = {"metadata": {"response_data": {}}}
        result = await hook.execute(context)
        
        assert result.success is True
        assert result.data["suffix_added"] is False
        assert result.data["reason"] == "No response data"
    


class TestHookIntegration:
    """Test hook system integration."""
    
    @pytest.mark.asyncio
    async def test_multiple_hooks_execution_order(self, clean_hook_manager, sample_context):
        """Test that multiple hooks execute in correct priority order."""
        
        class OrderTestHook(PrepareHook):
            execution_order = []
            
            def __init__(self, name, priority):
                super().__init__(name, priority)
            
            async def execute(self, context, **kwargs):
                OrderTestHook.execution_order.append(self.name)
                return HookResult(success=True)
        
        # Clear execution order
        OrderTestHook.execution_order = []
        
        # Register hooks in random order
        medium_hook = OrderTestHook("medium", HookPriority.MEDIUM)
        high_hook = OrderTestHook("high", HookPriority.HIGH)
        low_hook = OrderTestHook("low", HookPriority.LOW)
        
        clean_hook_manager.register_hook(medium_hook)
        clean_hook_manager.register_hook(low_hook)
        clean_hook_manager.register_hook(high_hook)
        
        await clean_hook_manager.execute_hooks(HookType.PREPARE, sample_context)
        
        # Should execute in priority order (highest first)
        expected_order = ["high", "medium", "low"]
        assert OrderTestHook.execution_order == expected_order
    
    @pytest.mark.asyncio
    async def test_disabled_hook_not_executed(self, clean_hook_manager, sample_context):
        """Test that disabled hooks are not executed."""
        
        test_hook = TestHook("disabled_hook")
        test_hook.enabled = False
        clean_hook_manager.register_hook(test_hook)
        
        results = await clean_hook_manager.execute_hooks(HookType.PREPARE, sample_context)
        
        # No results should be returned for disabled hooks
        assert len(results) == 0
        assert test_hook.execute_count == 0