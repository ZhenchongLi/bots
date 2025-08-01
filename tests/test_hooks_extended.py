"""
Extended tests for the hooks system - covering edge cases, performance, and advanced scenarios.
"""
import pytest
import asyncio
import time
from unittest.mock import AsyncMock, Mock, patch
from src.hooks import (
    BaseHook, PrepareHook, PreprocessHook, HookType, HookPriority, 
    HookResult, HookContext, hook_manager
)
from src.hooks.builtin import PromptEnhancerHook, RequestPreprocessorHook, ContextAwareHook
from src.hooks.manager import HookManager
from src.hooks.config import hooks_config


class SlowHook(PrepareHook):
    """Hook that simulates slow execution for performance testing."""
    
    def __init__(self, delay=0.1, name="slow_hook"):
        super().__init__(name, HookPriority.MEDIUM)
        self.delay = delay
        self.execution_times = []
    
    async def execute(self, context, **kwargs):
        start_time = time.time()
        await asyncio.sleep(self.delay)
        execution_time = time.time() - start_time
        self.execution_times.append(execution_time)
        return HookResult(success=True, data={"execution_time": execution_time})


class ExceptionHook(PrepareHook):
    """Hook that raises exceptions for error handling testing."""
    
    def __init__(self, exception_type=Exception, message="Test exception"):
        super().__init__("exception_hook", HookPriority.HIGH)
        self.exception_type = exception_type
        self.message = message
    
    async def execute(self, context, **kwargs):
        raise self.exception_type(self.message)


class ConditionalHook(PrepareHook):
    """Hook with complex conditional logic."""
    
    def __init__(self):
        super().__init__("conditional_hook", HookPriority.MEDIUM)
        self.conditions = {
            "required_keys": ["messages"],
            "user_roles": ["user"],
            "content_keywords": ["test", "example"]
        }
    
    def is_applicable(self, context):
        request_data = context.get("request_data", {})
        
        # Check required keys
        for key in self.conditions["required_keys"]:
            if key not in request_data:
                return False
        
        # Check user roles
        messages = request_data.get("messages", [])
        if not any(msg.get("role") in self.conditions["user_roles"] for msg in messages):
            return False
        
        # Check content keywords
        content = " ".join(msg.get("content", "") for msg in messages).lower()
        if not any(keyword in content for keyword in self.conditions["content_keywords"]):
            return False
        
        return True
    
    async def execute(self, context, **kwargs):
        return HookResult(success=True, data={"condition_met": True})


class DataModificationHook(PreprocessHook):
    """Hook that extensively modifies request data."""
    
    def __init__(self):
        super().__init__("data_modification_hook", HookPriority.HIGH)
    
    async def execute(self, context, **kwargs):
        request_data = context.get("request_data", {})
        
        # Deep copy to avoid modifying original
        import copy
        modified_data = copy.deepcopy(request_data)
        
        # Add metadata
        modified_data["_hook_metadata"] = {
            "processed_by": self.name,
            "timestamp": time.time(),
            "modifications": []
        }
        
        # Modify messages
        if "messages" in modified_data:
            for i, message in enumerate(modified_data["messages"]):
                if message.get("role") == "user":
                    original_content = message.get("content", "")
                    modified_data["messages"][i]["content"] = f"[PROCESSED] {original_content}"
                    modified_data["_hook_metadata"]["modifications"].append(f"message_{i}")
        
        # Add system parameters
        modified_data["_system_params"] = {
            "hook_version": "1.0",
            "processing_stage": "preprocess"
        }
        
        return HookResult(
            success=True,
            data={
                "request_data": modified_data,
                "modifications_count": len(modified_data["_hook_metadata"]["modifications"])
            }
        )


class MetadataTrackingHook(PrepareHook):
    """Hook that tracks and uses metadata from previous hooks."""
    
    def __init__(self):
        super().__init__("metadata_tracking_hook", HookPriority.LOW)
    
    async def execute(self, context, **kwargs):
        metadata = context.get("metadata", {})
        
        # Collect information from previous hooks
        previous_hooks = []
        for key, value in metadata.items():
            if key.endswith("_result"):
                hook_name = key.replace("_result", "")
                previous_hooks.append({
                    "name": hook_name,
                    "data": value
                })
        
        return HookResult(
            success=True,
            data={
                "previous_hooks": previous_hooks,
                "metadata_keys": list(metadata.keys()),
                "tracking_info": {
                    "total_previous_hooks": len(previous_hooks),
                    "metadata_size": len(metadata)
                }
            }
        )


@pytest.fixture
def clean_hook_manager():
    """Provide a clean hook manager for testing."""
    from src.hooks.manager import HookManager
    return HookManager()


@pytest.fixture
def extended_context():
    """Provide a more complex context for testing."""
    return HookContext(
        request_data={
            "model": "gpt-4",
            "messages": [
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": "This is a test example for hook processing."},
                {"role": "assistant", "content": "I understand you want to test the hooks."},
                {"role": "user", "content": "Yes, please help me with this example."}
            ],
            "temperature": 0.8,
            "max_tokens": 2000,
            "stream": False,
            "tools": [
                {"type": "function", "function": {"name": "test_tool"}}
            ]
        },
        user_data={
            "preferences": {
                "language": "en",
                "response_style": "detailed",
                "format": "markdown"
            },
            "history": ["previous_query_1", "previous_query_2"],
            "subscription": "premium"
        },
        session_id="extended-test-session-456",
        user_identifier="premium-user@example.com",
        model_config={
            "type": "openai",
            "api_key": "sk-test-key",
            "base_url": "https://api.openai.com/v1",
            "max_retries": 3,
            "timeout": 30
        }
    )


class TestHookEdgeCases:
    """Test edge cases and error conditions."""
    
    @pytest.mark.asyncio
    async def test_hook_execution_timeout(self, clean_hook_manager, extended_context):
        """Test hook execution with timeout simulation."""
        slow_hook = SlowHook(delay=0.05, name="timeout_test_hook")
        clean_hook_manager.register_hook(slow_hook)
        
        start_time = time.time()
        results = await clean_hook_manager.execute_hooks(HookType.PREPARE, extended_context)
        execution_time = time.time() - start_time
        
        assert len(results) == 1
        assert results[0].success is True
        assert execution_time >= 0.05  # Should take at least the delay time
        assert len(slow_hook.execution_times) == 1
    
    @pytest.mark.asyncio
    async def test_hook_exception_handling(self, clean_hook_manager, extended_context):
        """Test various exception types in hooks."""
        exception_cases = [
            (ValueError, "Invalid value"),
            (TypeError, "Type error"),
            (KeyError, "Missing key"),
            (RuntimeError, "Runtime error"),
            (Exception, "Generic exception")
        ]
        
        for exception_type, message in exception_cases:
            hook = ExceptionHook(exception_type, message)
            clean_hook_manager.register_hook(hook)
            
            results = await clean_hook_manager.execute_hooks(HookType.PREPARE, extended_context)
            
            assert len(results) == 1
            assert results[0].success is False
            assert message in results[0].error
            
            clean_hook_manager.unregister_hook("exception_hook")
    
    @pytest.mark.asyncio
    async def test_empty_context_handling(self, clean_hook_manager):
        """Test hooks with empty or minimal context."""
        test_hook = ConditionalHook()
        clean_hook_manager.register_hook(test_hook)
        
        # Test with completely empty context
        empty_context = HookContext(request_data={})
        results = await clean_hook_manager.execute_hooks(HookType.PREPARE, empty_context)
        assert len(results) == 0  # Hook should not execute due to conditions
        
        # Test with minimal context
        minimal_context = HookContext(
            request_data={"messages": [{"role": "user", "content": "hello"}]}
        )
        results = await clean_hook_manager.execute_hooks(HookType.PREPARE, minimal_context)
        assert len(results) == 0  # Still shouldn't execute (no keywords)
        
        # Test with valid context
        valid_context = HookContext(
            request_data={"messages": [{"role": "user", "content": "test example"}]}
        )
        results = await clean_hook_manager.execute_hooks(HookType.PREPARE, valid_context)
        assert len(results) == 1
        assert results[0].success is True
    
    @pytest.mark.asyncio
    async def test_large_context_handling(self, clean_hook_manager):
        """Test hooks with large context data."""
        # Create a large context
        large_messages = []
        for i in range(100):
            large_messages.append({
                "role": "user" if i % 2 == 0 else "assistant",
                "content": f"This is message {i} with some content. " * 50  # ~2KB per message
            })
        
        large_context = HookContext(
            request_data={
                "model": "gpt-4",
                "messages": large_messages,
                "large_data": "x" * 10000  # 10KB of data
            }
        )
        
        data_hook = DataModificationHook()
        clean_hook_manager.register_hook(data_hook)
        
        start_time = time.time()
        results = await clean_hook_manager.execute_hooks(HookType.PREPROCESS, large_context)
        execution_time = time.time() - start_time
        
        assert len(results) == 1
        assert results[0].success is True
        assert execution_time < 1.0  # Should handle large data efficiently
        assert results[0].data["modifications_count"] == 50  # 50 user messages
    
    def test_hook_manager_concurrent_access(self, clean_hook_manager):
        """Test concurrent hook registration and management."""
        import threading
        
        def register_hooks(manager, start_id, count):
            for i in range(count):
                hook_name = f"concurrent_hook_{start_id + i}"
                hook = ConditionalHook()
                hook.name = hook_name
                manager.register_hook(hook)
        
        # Create multiple threads to register hooks concurrently
        threads = []
        for i in range(5):
            thread = threading.Thread(target=register_hooks, args=(clean_hook_manager, i * 10, 10))
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        
        # Verify all hooks were registered
        all_hooks = clean_hook_manager.list_hooks()
        assert len(all_hooks) == 50
        
        # Verify status retrieval works
        status = clean_hook_manager.get_hooks_status()
        assert len(status["prepare"]) == 50


class TestHookChaining:
    """Test complex hook chaining and interaction scenarios."""
    
    @pytest.mark.asyncio
    async def test_metadata_passing_between_hooks(self, clean_hook_manager, extended_context):
        """Test that hooks can pass data through metadata."""
        # Register hooks in order
        data_hook = DataModificationHook()
        tracking_hook = MetadataTrackingHook()
        
        clean_hook_manager.register_hook(data_hook)
        clean_hook_manager.register_hook(tracking_hook)
        
        # Execute preprocess hooks first
        preprocess_results = await clean_hook_manager.execute_hooks(HookType.PREPROCESS, extended_context)
        
        # Add results to metadata
        for i, result in enumerate(preprocess_results):
            if result.success:
                extended_context.metadata[f"hook_{i}_result"] = result.data
        
        # Execute prepare hooks
        prepare_results = await clean_hook_manager.execute_hooks(HookType.PREPARE, extended_context)
        
        assert len(prepare_results) == 1
        assert prepare_results[0].success is True
        
        tracking_data = prepare_results[0].data
        assert "previous_hooks" in tracking_data
        assert tracking_data["tracking_info"]["total_previous_hooks"] > 0
        assert len(tracking_data["metadata_keys"]) > 0
    
    @pytest.mark.asyncio
    async def test_hook_execution_order_complex(self, clean_hook_manager, extended_context):
        """Test complex hook execution order with multiple priorities."""
        execution_order = []
        
        class OrderTrackingHook(PrepareHook):
            def __init__(self, name, priority):
                super().__init__(name, priority)
                self.execution_order = execution_order
            
            async def execute(self, context, **kwargs):
                self.execution_order.append(self.name)
                return HookResult(success=True, data={"executed": True})
        
        # Register hooks in mixed order
        hooks = [
            OrderTrackingHook("lowest", HookPriority.LOWEST),
            OrderTrackingHook("highest", HookPriority.HIGHEST),
            OrderTrackingHook("medium1", HookPriority.MEDIUM),
            OrderTrackingHook("high", HookPriority.HIGH),
            OrderTrackingHook("medium2", HookPriority.MEDIUM),
            OrderTrackingHook("low", HookPriority.LOW),
        ]
        
        for hook in hooks:
            clean_hook_manager.register_hook(hook)
        
        await clean_hook_manager.execute_hooks(HookType.PREPARE, extended_context)
        
        # Verify execution order (highest to lowest priority)
        expected_order = ["highest", "high", "medium1", "medium2", "low", "lowest"]
        assert execution_order == expected_order
    
    @pytest.mark.asyncio
    async def test_skip_remaining_hooks_complex(self, clean_hook_manager, extended_context):
        """Test skip_remaining functionality with multiple hooks."""
        execution_log = []
        
        class LoggingHook(PrepareHook):
            def __init__(self, name, priority, should_skip=False):
                super().__init__(name, priority)
                self.should_skip = should_skip
                self.execution_log = execution_log
            
            async def execute(self, context, **kwargs):
                self.execution_log.append(self.name)
                return HookResult(
                    success=True, 
                    skip_remaining=self.should_skip,
                    data={"executed": True}
                )
        
        # Register hooks with one that skips
        hooks = [
            LoggingHook("first", HookPriority.HIGHEST),
            LoggingHook("skipper", HookPriority.HIGH, should_skip=True),
            LoggingHook("should_not_execute", HookPriority.MEDIUM),
            LoggingHook("also_skipped", HookPriority.LOW),
        ]
        
        for hook in hooks:
            clean_hook_manager.register_hook(hook)
        
        results = await clean_hook_manager.execute_hooks(HookType.PREPARE, extended_context)
        
        # Only first two hooks should execute
        assert len(results) == 2
        assert execution_log == ["first", "skipper"]
        assert all(result.success for result in results)


class TestBuiltinHooksExtended:
    """Extended tests for built-in hooks."""
    
    @pytest.mark.asyncio
    async def test_prompt_enhancer_various_content_types(self):
        """Test prompt enhancer with various content types."""
        hook = PromptEnhancerHook()
        
        test_cases = [
            ("Write a Python function", "code"),
            ("Analyze the market trends", "analysis"),
            ("Help me understand AI", "default"),
            ("Debug this JavaScript error", "code"),
            ("Compare these two approaches", "analysis"),
            ("What's the weather like?", "default"),
            ("Create a React component", "code"),
            ("Evaluate the pros and cons", "analysis"),
        ]
        
        for content, expected_type in test_cases:
            context = {
                "request_data": {
                    "messages": [{"role": "user", "content": content}]
                }
            }
            
            result = await hook.execute(context)
            
            assert result.success is True
            assert result.data["enhanced"] is True
            
            # Verify enhancement type detection
            enhanced_messages = result.data["request_data"]["messages"]
            enhanced_content = enhanced_messages[0]["content"]
            
            if expected_type == "code":
                assert "code" in enhanced_content.lower()
            elif expected_type == "analysis":
                assert "analysis" in enhanced_content.lower()
            else:
                assert "comprehensive" in enhanced_content.lower()
    
    @pytest.mark.asyncio
    async def test_request_preprocessor_parameter_validation(self):
        """Test request preprocessor parameter validation and adjustment."""
        hook = RequestPreprocessorHook()
        
        test_cases = [
            # (input_params, expected_adjustments)
            ({"temperature": -0.5}, {"temperature": 0}),  # Below minimum
            ({"temperature": 3.0}, {"temperature": 2}),   # Above maximum
            ({"top_p": -0.1}, {"top_p": 0}),             # Below minimum
            ({"top_p": 1.5}, {"top_p": 1}),              # Above maximum
            ({"max_tokens": -100}, {"max_tokens": 1024}), # Negative value
            ({"max_tokens": 0}, {"max_tokens": 1024}),    # Zero value
        ]
        
        for input_params, expected_adjustments in test_cases:
            context = {
                "request_data": {
                    "messages": [{"role": "user", "content": "test"}],
                    **input_params
                },
                "model_config": {"max_tokens": 4096}
            }
            
            result = await hook.execute(context)
            
            assert result.success is True
            processed_request = result.data["request_data"]
            
            for param, expected_value in expected_adjustments.items():
                assert processed_request[param] == expected_value
    
    @pytest.mark.asyncio
    async def test_context_aware_hook_various_scenarios(self):
        """Test context aware hook with different context scenarios."""
        hook = ContextAwareHook()
        
        test_scenarios = [
            # Scenario 1: Full context
            {
                "context": {
                    "user_data": {"preferences": {"style": "formal"}},
                    "session_id": "session-123"
                },
                "expected_context_added": True
            },
            # Scenario 2: Only session ID
            {
                "context": {
                    "user_data": {},
                    "session_id": "session-456"
                },
                "expected_context_added": True
            },
            # Scenario 3: Only user data
            {
                "context": {
                    "user_data": {"preferences": {"language": "en"}},
                    "session_id": None
                },
                "expected_context_added": True
            },
            # Scenario 4: No context
            {
                "context": {
                    "user_data": {},
                    "session_id": None
                },
                "expected_context_added": False
            },
        ]
        
        for scenario in test_scenarios:
            context = {
                "request_data": {"messages": [{"role": "user", "content": "test"}]},
                **scenario["context"]
            }
            
            result = await hook.execute(context)
            
            assert result.success is True
            assert result.data["context_added"] == scenario["expected_context_added"]


class TestHookPerformance:
    """Performance tests for hooks system."""
    
    @pytest.mark.asyncio
    async def test_hook_execution_performance(self, clean_hook_manager, extended_context):
        """Test performance with multiple hooks."""
        # Register multiple hooks
        hooks = []
        for i in range(10):
            hook = SlowHook(delay=0.01, name=f"perf_hook_{i}")
            hooks.append(hook)
            clean_hook_manager.register_hook(hook)
        
        # Measure execution time
        start_time = time.time()
        results = await clean_hook_manager.execute_hooks(HookType.PREPARE, extended_context)
        total_time = time.time() - start_time
        
        assert len(results) == 10
        assert all(result.success for result in results)
        
        # All hooks should execute concurrently, so total time should be close to the delay
        # Allow some overhead for execution
        assert total_time < 0.5  # Should be much less than 10 * 0.01 if concurrent
        
        # Verify individual execution times
        for hook in hooks:
            assert len(hook.execution_times) == 1
            assert hook.execution_times[0] >= 0.01
    
    @pytest.mark.asyncio
    async def test_memory_usage_with_large_hooks(self, clean_hook_manager):
        """Test memory usage with many hooks."""
        import gc
        import sys
        
        # Get initial memory usage
        gc.collect()
        initial_objects = len(gc.get_objects())
        
        # Register many hooks
        hooks = []
        for i in range(100):
            hook = ConditionalHook()
            hook.name = f"memory_test_hook_{i}"
            hooks.append(hook)
            clean_hook_manager.register_hook(hook)
        
        # Check memory after registration
        gc.collect()
        after_registration = len(gc.get_objects())
        
        # Execute hooks
        context = HookContext(
            request_data={"messages": [{"role": "user", "content": "test example"}]}
        )
        
        results = await clean_hook_manager.execute_hooks(HookType.PREPARE, context)
        
        # Clean up
        for hook in hooks:
            clean_hook_manager.unregister_hook(hook.name)
        
        gc.collect()
        final_objects = len(gc.get_objects())
        
        # Verify hooks executed
        assert len(results) == 100
        
        # Memory should return close to initial level after cleanup
        memory_increase = final_objects - initial_objects
        assert memory_increase < 1000  # Allow some reasonable increase


@pytest.mark.asyncio
async def test_hooks_integration_with_api_flow():
    """Integration test simulating full API request flow with hooks."""
    from src.hooks import hook_manager, HookType, HookContext
    
    # Simulate a complete API request
    api_request = {
        "model": "gpt-3.5-turbo",
        "messages": [
            {"role": "user", "content": "Help me write a Python function to calculate fibonacci numbers"}
        ],
        "temperature": None,
        "max_tokens": None,
        "stream": False
    }
    
    # Create hook context
    context = HookContext(
        request_data=api_request.copy(),
        user_data={"preferences": {"language": "python"}},
        session_id="integration-test-session",
        user_identifier="test-user",
        model_config={"type": "openai", "max_tokens": 4096}
    )
    
    # Execute prepare hooks
    prepare_results = await hook_manager.execute_hooks(HookType.PREPARE, context)
    
    # Update context with prepare results
    for result in prepare_results:
        if result.success and result.data and "request_data" in result.data:
            context.request_data.update(result.data["request_data"])
    
    # Execute preprocess hooks  
    preprocess_results = await hook_manager.execute_hooks(HookType.PREPROCESS, context)
    
    # Update context with preprocess results
    for result in preprocess_results:
        if result.success and result.data and "request_data" in result.data:
            context.request_data.update(result.data["request_data"])
    
    # Verify the complete processing chain worked
    final_request = context.request_data
    
    # Check that hooks modified the request appropriately
    assert "temperature" in final_request
    assert "max_tokens" in final_request
    assert final_request["temperature"] is not None
    assert final_request["max_tokens"] is not None
    
    # Check that messages were enhanced
    messages = final_request.get("messages", [])
    assert len(messages) >= len(api_request["messages"])  # May have added system messages
    
    # Check for code-specific enhancements
    user_messages = [msg for msg in messages if msg.get("role") == "user"]
    assert len(user_messages) > 0
    
    # The content should be enhanced for code requests
    enhanced_content = user_messages[-1].get("content", "")
    assert "fibonacci" in enhanced_content.lower()
    assert len(enhanced_content) > len(api_request["messages"][0]["content"])


if __name__ == "__main__":
    pytest.main([__file__])