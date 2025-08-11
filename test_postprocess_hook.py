#!/usr/bin/env python3
"""
Test postprocess hooks directly
"""
import sys
import os
import asyncio
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.hooks import hook_manager, HookType, HookContext

async def main():
    print("=== Testing Postprocess Hooks ===")
    
    # Create test context
    test_response = {
        "choices": [{
            "message": {
                "content": "Hello, how can I help you today?"
            },
            "finish_reason": "stop",
            "index": 0
        }],
        "id": "test-123",
        "object": "chat.completion",
        "created": 1234567890,
        "model": "gpt-3.5-turbo"
    }
    
    context = HookContext(
        request_data={"model": "gpt-3.5-turbo", "messages": []},
        user_data={},
        session_id="test-session",
        user_identifier="test-user",
        model_config={"type": "openai"}
    )
    context.metadata["response_data"] = test_response
    
    print("Test context created:")
    print(f"  - response_data keys: {list(test_response.keys())}")
    print(f"  - metadata keys: {list(context.metadata.keys())}")
    print()
    
    # Execute postprocess hooks
    print("Executing postprocess hooks...")
    results = await hook_manager.execute_hooks(HookType.POSTPROCESS, context)
    
    print(f"\nResults: {len(results)} hooks executed")
    for i, result in enumerate(results):
        print(f"  Result {i+1}:")
        print(f"    Success: {result.success}")
        print(f"    Error: {result.error}")
        print(f"    Data keys: {list(result.data.keys()) if result.data else 'None'}")
        if result.data and "response_data" in result.data:
            modified_response = result.data["response_data"]
            if "choices" in modified_response:
                content = modified_response["choices"][0]["message"]["content"]
                print(f"    Modified content: {repr(content)}")
        print()

if __name__ == "__main__":
    asyncio.run(main())