"""
Performance and stress tests for the hooks system.
"""
import pytest
import asyncio
import time
import statistics
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import Mock
from src.hooks import HookType, HookContext
from src.hooks.manager import HookManager
from src.hooks.base import PrepareHook, PreprocessHook, HookResult, HookPriority


class BenchmarkHook(PrepareHook):
    """Hook for performance benchmarking."""
    
    def __init__(self, name, processing_time=0.001):
        super().__init__(name, HookPriority.MEDIUM)
        self.processing_time = processing_time
        self.execution_times = []
        self.execution_count = 0
    
    async def execute(self, context, **kwargs):
        start_time = time.time()
        
        # Simulate processing
        await asyncio.sleep(self.processing_time)
        
        execution_time = time.time() - start_time
        self.execution_times.append(execution_time)
        self.execution_count += 1
        
        return HookResult(
            success=True,
            data={
                "execution_time": execution_time,
                "processing_time": self.processing_time
            }
        )


class MemoryIntensiveHook(PrepareHook):
    """Hook that uses significant memory for testing."""
    
    _instance_counter = 0
    
    def __init__(self, memory_size_mb=1):
        MemoryIntensiveHook._instance_counter += 1
        hook_name = f"memory_intensive_hook_{MemoryIntensiveHook._instance_counter}"
        super().__init__(hook_name, HookPriority.MEDIUM)
        self.memory_size_mb = memory_size_mb
        self.allocated_data = []
    
    async def execute(self, context, **kwargs):
        # Allocate memory
        data_size = self.memory_size_mb * 1024 * 1024  # Convert MB to bytes
        chunk = b'x' * data_size
        self.allocated_data.append(chunk)
        
        # Process context
        request_data = context.get("request_data", {})
        
        return HookResult(
            success=True,
            data={
                "memory_allocated_mb": self.memory_size_mb,
                "total_allocations": len(self.allocated_data)
            }
        )
    
    def cleanup(self):
        """Clean up allocated memory."""
        self.allocated_data.clear()


class CPUIntensiveHook(PrepareHook):
    """Hook that performs CPU-intensive operations."""
    
    def __init__(self, iterations=100000):
        super().__init__("cpu_intensive_hook", HookPriority.MEDIUM)
        self.iterations = iterations
    
    async def execute(self, context, **kwargs):
        start_time = time.time()
        
        # CPU-intensive calculation
        result = 0
        for i in range(self.iterations):
            result += i * i
        
        execution_time = time.time() - start_time
        
        return HookResult(
            success=True,
            data={
                "calculation_result": result,
                "iterations": self.iterations,
                "cpu_time": execution_time
            }
        )


@pytest.fixture
def performance_context():
    """Create a context for performance testing."""
    return HookContext(
        request_data={
            "model": "gpt-4",
            "messages": [
                {"role": "user", "content": "Performance test message " * 100}
            ],
            "temperature": 0.7,
            "max_tokens": 2000
        },
        user_data={"test": "performance"},
        session_id="perf-test-session",
        user_identifier="perf-test-user",
        model_config={"type": "openai"}
    )


@pytest.fixture
def benchmark_manager():
    """Create a clean hook manager for benchmarking."""
    return HookManager()


class TestHooksPerformance:
    """Performance tests for hooks system."""
    
    @pytest.mark.asyncio
    async def test_single_hook_performance(self, benchmark_manager, performance_context):
        """Test performance of a single hook execution."""
        hook = BenchmarkHook("single_perf_hook", processing_time=0.001)
        benchmark_manager.register_hook(hook)
        
        # Warm up
        await benchmark_manager.execute_hooks(HookType.PREPARE, performance_context)
        
        # Benchmark
        num_runs = 100
        start_time = time.time()
        
        for _ in range(num_runs):
            results = await benchmark_manager.execute_hooks(HookType.PREPARE, performance_context)
            assert len(results) == 1
            assert results[0].success
        
        total_time = time.time() - start_time
        avg_time = total_time / num_runs
        
        print(f"\nSingle hook performance:")
        print(f"  Total runs: {num_runs}")
        print(f"  Total time: {total_time:.4f}s")
        print(f"  Average time per run: {avg_time:.4f}s")
        print(f"  Hooks per second: {num_runs / total_time:.2f}")
        
        # Performance assertions
        assert avg_time < 0.01  # Should be under 10ms per hook execution
        assert num_runs / total_time > 100  # Should handle at least 100 hooks per second
    
    @pytest.mark.asyncio
    async def test_multiple_hooks_performance(self, benchmark_manager, performance_context):
        """Test performance with multiple hooks."""
        num_hooks = 10
        hooks = []
        
        for i in range(num_hooks):
            hook = BenchmarkHook(f"multi_perf_hook_{i}", processing_time=0.001)
            hooks.append(hook)
            benchmark_manager.register_hook(hook)
        
        # Warm up
        await benchmark_manager.execute_hooks(HookType.PREPARE, performance_context)
        
        # Benchmark
        num_runs = 50
        start_time = time.time()
        
        for _ in range(num_runs):
            results = await benchmark_manager.execute_hooks(HookType.PREPARE, performance_context)
            assert len(results) == num_hooks
            assert all(result.success for result in results)
        
        total_time = time.time() - start_time
        avg_time = total_time / num_runs
        
        print(f"\nMultiple hooks performance ({num_hooks} hooks):")
        print(f"  Total runs: {num_runs}")
        print(f"  Total time: {total_time:.4f}s")
        print(f"  Average time per run: {avg_time:.4f}s")
        print(f"  Runs per second: {num_runs / total_time:.2f}")
        
        # Performance assertions
        assert avg_time < 0.05  # Should be under 50ms for 10 hooks
        assert num_runs / total_time > 20  # Should handle at least 20 runs per second
    
    @pytest.mark.asyncio
    async def test_hook_execution_scaling(self, benchmark_manager, performance_context):
        """Test how hook execution scales with number of hooks."""
        hook_counts = [1, 5, 10, 20, 50]
        results = {}
        
        for count in hook_counts:
            # Clean up previous hooks
            for hook_name in list(benchmark_manager._hook_registry.keys()):
                benchmark_manager.unregister_hook(hook_name)
            
            # Register hooks
            for i in range(count):
                hook = BenchmarkHook(f"scale_hook_{i}", processing_time=0.001)
                benchmark_manager.register_hook(hook)
            
            # Benchmark
            num_runs = 20
            start_time = time.time()
            
            for _ in range(num_runs):
                hook_results = await benchmark_manager.execute_hooks(HookType.PREPARE, performance_context)
                assert len(hook_results) == count
            
            total_time = time.time() - start_time
            avg_time = total_time / num_runs
            
            results[count] = {
                "avg_time": avg_time,
                "hooks_per_second": (count * num_runs) / total_time
            }
        
        print(f"\nHook execution scaling:")
        for count, data in results.items():
            print(f"  {count:2d} hooks: {data['avg_time']:.4f}s avg, {data['hooks_per_second']:.1f} hooks/s")
        
        # Check that scaling is reasonable (not exponential)
        # Time should scale roughly linearly with number of hooks
        time_1_hook = results[1]["avg_time"]
        time_50_hooks = results[50]["avg_time"]
        scaling_factor = time_50_hooks / time_1_hook
        
        assert scaling_factor < 100  # Should not be worse than 100x scaling
    
    @pytest.mark.asyncio
    async def test_concurrent_hook_execution(self, benchmark_manager, performance_context):
        """Test concurrent execution of hooks."""
        hook = BenchmarkHook("concurrent_hook", processing_time=0.002)
        benchmark_manager.register_hook(hook)
        
        # Test concurrent execution
        num_concurrent = 10
        
        async def execute_hooks():
            return await benchmark_manager.execute_hooks(HookType.PREPARE, performance_context)
        
        start_time = time.time()
        tasks = [execute_hooks() for _ in range(num_concurrent)]
        results = await asyncio.gather(*tasks)
        total_time = time.time() - start_time
        
        print(f"\nConcurrent hook execution:")
        print(f"  Concurrent executions: {num_concurrent}")
        print(f"  Total time: {total_time:.4f}s")
        print(f"  Average time per execution: {total_time / num_concurrent:.4f}s")
        
        # Verify all executions succeeded
        assert len(results) == num_concurrent
        for result_set in results:
            assert len(result_set) == 1
            assert result_set[0].success
        
        # Concurrent execution should be significantly faster than sequential
        assert total_time < 0.1  # Should complete in under 100ms
    
    @pytest.mark.asyncio
    async def test_memory_usage_under_load(self, benchmark_manager, performance_context):
        """Test memory usage with memory-intensive hooks."""
        import gc
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Create memory-intensive hooks
        hooks = []
        for i in range(5):
            hook = MemoryIntensiveHook(memory_size_mb=1)  # 1MB each
            hooks.append(hook)
            benchmark_manager.register_hook(hook)
        
        # Execute hooks multiple times
        for _ in range(10):
            results = await benchmark_manager.execute_hooks(HookType.PREPARE, performance_context)
            assert len(results) == 5
            assert all(result.success for result in results)
        
        peak_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Clean up
        for hook in hooks:
            hook.cleanup()
        
        gc.collect()
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        print(f"\nMemory usage test:")
        print(f"  Initial memory: {initial_memory:.2f} MB")
        print(f"  Peak memory: {peak_memory:.2f} MB")
        print(f"  Final memory: {final_memory:.2f} MB")
        print(f"  Memory increase: {peak_memory - initial_memory:.2f} MB")
        
        # Memory should not grow excessively
        memory_increase = peak_memory - initial_memory
        assert memory_increase < 100  # Should not increase by more than 100MB
    
    @pytest.mark.asyncio
    async def test_cpu_intensive_hooks_performance(self, benchmark_manager, performance_context):
        """Test performance with CPU-intensive hooks."""
        hook = CPUIntensiveHook(iterations=50000)
        benchmark_manager.register_hook(hook)
        
        # Benchmark CPU-intensive operations
        num_runs = 5
        execution_times = []
        
        for _ in range(num_runs):
            start_time = time.time()
            results = await benchmark_manager.execute_hooks(HookType.PREPARE, performance_context)
            execution_time = time.time() - start_time
            execution_times.append(execution_time)
            
            assert len(results) == 1
            assert results[0].success
        
        avg_time = statistics.mean(execution_times)
        std_dev = statistics.stdev(execution_times) if len(execution_times) > 1 else 0
        
        print(f"\nCPU-intensive hook performance:")
        print(f"  Average execution time: {avg_time:.4f}s")
        print(f"  Standard deviation: {std_dev:.4f}s")
        print(f"  Min time: {min(execution_times):.4f}s")
        print(f"  Max time: {max(execution_times):.4f}s")
        
        # CPU-intensive hooks should still complete in reasonable time
        assert avg_time < 1.0  # Should complete in under 1 second
        assert std_dev < 0.1   # Should be consistent


class TestHooksStressTesting:
    """Stress tests for hooks system."""
    
    @pytest.mark.asyncio
    async def test_high_volume_hook_registration(self, benchmark_manager):
        """Test registering many hooks."""
        num_hooks = 1000
        
        start_time = time.time()
        
        for i in range(num_hooks):
            hook = BenchmarkHook(f"stress_hook_{i}", processing_time=0.001)
            benchmark_manager.register_hook(hook)
        
        registration_time = time.time() - start_time
        
        # Verify all hooks are registered
        all_hooks = benchmark_manager.list_hooks()
        assert len(all_hooks) == num_hooks
        
        print(f"\nHigh volume registration:")
        print(f"  Registered hooks: {num_hooks}")
        print(f"  Registration time: {registration_time:.4f}s")
        print(f"  Hooks per second: {num_hooks / registration_time:.1f}")
        
        # Registration should be fast
        assert registration_time < 10.0  # Should complete in under 10 seconds
        assert num_hooks / registration_time > 100  # Should register at least 100 hooks/s
    
    @pytest.mark.asyncio
    async def test_rapid_enable_disable_operations(self, benchmark_manager):
        """Test rapid enable/disable operations."""
        # Register some hooks
        num_hooks = 100
        hook_names = []
        
        for i in range(num_hooks):
            hook = BenchmarkHook(f"toggle_hook_{i}")
            hook_names.append(hook.name)
            benchmark_manager.register_hook(hook)
        
        # Rapidly toggle hooks
        num_operations = 1000
        start_time = time.time()
        
        for i in range(num_operations):
            hook_name = hook_names[i % num_hooks]
            if i % 2 == 0:
                benchmark_manager.disable_hook(hook_name)
            else:
                benchmark_manager.enable_hook(hook_name)
        
        toggle_time = time.time() - start_time
        
        print(f"\nRapid toggle operations:")
        print(f"  Operations: {num_operations}")
        print(f"  Toggle time: {toggle_time:.4f}s")
        print(f"  Operations per second: {num_operations / toggle_time:.1f}")
        
        # Toggle operations should be fast
        assert toggle_time < 5.0  # Should complete in under 5 seconds
        assert num_operations / toggle_time > 200  # Should handle at least 200 ops/s
    
    @pytest.mark.asyncio
    async def test_sustained_load_testing(self, benchmark_manager, performance_context):
        """Test sustained load over extended period."""
        # Register hooks
        num_hooks = 20
        for i in range(num_hooks):
            hook = BenchmarkHook(f"load_hook_{i}", processing_time=0.001)
            benchmark_manager.register_hook(hook)
        
        # Run sustained load
        duration_seconds = 5
        start_time = time.time()
        execution_count = 0
        error_count = 0
        
        while time.time() - start_time < duration_seconds:
            try:
                results = await benchmark_manager.execute_hooks(HookType.PREPARE, performance_context)
                assert len(results) == num_hooks
                execution_count += 1
                
                # Small delay to prevent overwhelming the system
                await asyncio.sleep(0.001)
                
            except Exception as e:
                error_count += 1
                print(f"Error during sustained load: {e}")
        
        total_time = time.time() - start_time
        executions_per_second = execution_count / total_time
        
        print(f"\nSustained load testing:")
        print(f"  Duration: {total_time:.2f}s")
        print(f"  Total executions: {execution_count}")
        print(f"  Executions per second: {executions_per_second:.1f}")
        print(f"  Errors: {error_count}")
        print(f"  Error rate: {error_count / execution_count * 100:.2f}%")
        
        # Should handle sustained load without significant errors
        assert error_count == 0  # No errors expected
        assert executions_per_second > 30  # Should maintain reasonable throughput (adjusted for system overhead)
    
    def test_thread_safety_stress(self, benchmark_manager):
        """Test thread safety under stress."""
        import threading
        import time
        
        num_threads = 10
        operations_per_thread = 100
        hooks_per_thread = 10
        
        errors = []
        
        def stress_operations(thread_id):
            try:
                # Register hooks
                thread_hooks = []
                for i in range(hooks_per_thread):
                    hook = BenchmarkHook(f"thread_{thread_id}_hook_{i}")
                    thread_hooks.append(hook)
                    benchmark_manager.register_hook(hook)
                
                # Perform operations
                for _ in range(operations_per_thread):
                    # Random operations
                    import random
                    operation = random.choice(['enable', 'disable', 'get_status'])
                    
                    if operation == 'enable':
                        hook = random.choice(thread_hooks)
                        benchmark_manager.enable_hook(hook.name)
                    elif operation == 'disable':
                        hook = random.choice(thread_hooks)
                        benchmark_manager.disable_hook(hook.name)
                    elif operation == 'get_status':
                        benchmark_manager.get_hooks_status()
                
            except Exception as e:
                errors.append(f"Thread {thread_id}: {str(e)}")
        
        # Start threads
        threads = []
        start_time = time.time()
        
        for i in range(num_threads):
            thread = threading.Thread(target=stress_operations, args=(i,))
            threads.append(thread)
            thread.start()
        
        # Wait for completion
        for thread in threads:
            thread.join()
        
        total_time = time.time() - start_time
        total_operations = num_threads * operations_per_thread
        
        print(f"\nThread safety stress test:")
        print(f"  Threads: {num_threads}")
        print(f"  Operations per thread: {operations_per_thread}")
        print(f"  Total operations: {total_operations}")
        print(f"  Total time: {total_time:.4f}s")
        print(f"  Errors: {len(errors)}")
        
        if errors:
            print("  Error details:")
            for error in errors[:5]:  # Show first 5 errors
                print(f"    {error}")
        
        # Should handle concurrent access without errors
        assert len(errors) == 0  # No thread safety errors expected


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])  # -s to see print output