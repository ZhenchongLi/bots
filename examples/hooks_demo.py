#!/usr/bin/env python3
"""
Demo script showing how the hooks system works.
"""
import asyncio
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.hooks import hook_manager, HookType, HookContext
from src.hooks.builtin import PromptEnhancerHook, RequestPreprocessorHook


async def demo_hooks():
    """Demonstrate the hooks system in action."""
    print("🪝 Hooks System Demo")
    print("=" * 50)
    
    # Create sample request data
    sample_request = {
        "model": "gpt-3.5-turbo",
        "messages": [
            {"role": "user", "content": "Can you help me write Python code to calculate fibonacci numbers?"}
        ],
        "temperature": None,  # Will be set by preprocessor
        "max_tokens": None    # Will be set by preprocessor
    }
    
    # Create hook context
    context = HookContext(
        request_data=sample_request,
        user_data={"preferences": {"language": "python"}},
        session_id="demo-session-123",
        user_identifier="demo-user",
        model_config={"type": "openai", "max_tokens": 4096}
    )
    
    print("📋 Original Request:")
    print(f"   Messages: {len(sample_request['messages'])}")
    print(f"   Original content: {sample_request['messages'][0]['content']}")
    print(f"   Temperature: {sample_request.get('temperature')}")
    print(f"   Max tokens: {sample_request.get('max_tokens')}")
    print()
    
    # Execute prepare hooks
    print("🔄 Executing PREPARE hooks...")
    prepare_results = await hook_manager.execute_hooks(HookType.PREPARE, context)
    
    print(f"   Executed {len(prepare_results)} prepare hooks")
    for i, result in enumerate(prepare_results):
        if result.success:
            print(f"   ✅ Hook {i+1}: Success")
            if "enhanced" in result.data:
                print(f"      Enhanced: {result.data['enhanced']}")
        else:
            print(f"   ❌ Hook {i+1}: Failed - {result.error}")
    
    # Update request with prepare hook results
    for result in prepare_results:
        if result.success and result.data and "request_data" in result.data:
            context.request_data.update(result.data["request_data"])
    
    # Execute preprocess hooks
    print("\n🔧 Executing PREPROCESS hooks...")
    preprocess_results = await hook_manager.execute_hooks(HookType.PREPROCESS, context)
    
    print(f"   Executed {len(preprocess_results)} preprocess hooks")
    for i, result in enumerate(preprocess_results):
        if result.success:
            print(f"   ✅ Hook {i+1}: Success")
            if "modifications" in result.data:
                print(f"      Modifications: {result.data['modifications']}")
        else:
            print(f"   ❌ Hook {i+1}: Failed - {result.error}")
    
    # Update request with preprocess hook results
    for result in preprocess_results:
        if result.success and result.data and "request_data" in result.data:
            context.request_data.update(result.data["request_data"])
    
    # Show final request
    print("\n📝 Final Request After Hooks:")
    final_request = context.request_data
    print(f"   Messages: {len(final_request['messages'])}")
    
    # Show enhanced message if available
    if final_request["messages"]:
        enhanced_content = final_request["messages"][0]["content"]
        print(f"   Enhanced content length: {len(enhanced_content)} chars")
        if len(enhanced_content) > 100:
            print(f"   Enhanced content preview: {enhanced_content[:100]}...")
        else:
            print(f"   Enhanced content: {enhanced_content}")
    
    print(f"   Temperature: {final_request.get('temperature')}")
    print(f"   Max tokens: {final_request.get('max_tokens')}")
    
    # Show hook status
    print("\n📊 Hook Status:")
    status = hook_manager.get_hooks_status()
    for hook_type, hooks in status.items():
        if hooks:
            print(f"   {hook_type.upper()}: {len(hooks)} hooks")
            for hook in hooks:
                status_icon = "✅" if hook["enabled"] else "❌"
                print(f"     {status_icon} {hook['name']} (priority: {hook['priority']})")
    
    print("\n🎉 Demo completed successfully!")


if __name__ == "__main__":
    asyncio.run(demo_hooks())