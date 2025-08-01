# Hooks System

The hooks system provides a flexible way to extend and customize the behavior of the OpenAI API proxy. It allows you to inject custom logic at various points in the request processing pipeline.

## Overview

The hooks system supports four types of hooks:

- **Prepare**: Data preparation based on user prompts
- **Preprocess**: Request preprocessing before sending to LLMs
- **Postprocess**: Response processing after receiving from LLMs  
- **Cleanup**: Cleanup operations after request completion

## Built-in Hooks

### 1. Prompt Enhancer Hook (`prepare`)

Enhances user prompts based on content analysis and predefined templates.

**Features:**
- Detects prompt type (code, analysis, general)
- Applies appropriate enhancement templates
- Preserves original context while adding helpful structure

**Example:**
```
Original: "Can you help me write Python code?"
Enhanced: "User is asking for code help: Can you help me write Python code?\n\nProvide code examples and explanations."
```

### 2. Request Preprocessor Hook (`preprocess`)

Preprocesses requests to ensure optimal parameters and add helpful defaults.

**Features:**
- Sets reasonable defaults for `max_tokens` and `temperature`
- Validates and adjusts parameters within valid ranges
- Adds system messages for better responses
- Logs all modifications made

### 3. Context Aware Hook (`prepare`)

Adds context awareness based on conversation history and user preferences.

**Features:**
- Considers session history
- Incorporates user preferences
- Provides contextual information for better responses

## Usage

### Accessing Hook Status

```bash
# Get status of all hooks
curl -H "Authorization: Bearer YOUR_API_KEY" \
  http://localhost:8000/v1/hooks/status

# List hooks of specific type
curl -H "Authorization: Bearer YOUR_API_KEY" \
  http://localhost:8000/v1/hooks/list?hook_type=prepare
```

### Managing Hooks

```bash
# Enable a hook
curl -X POST -H "Authorization: Bearer YOUR_API_KEY" \
  http://localhost:8000/v1/hooks/enable/prompt_enhancer

# Disable a hook
curl -X POST -H "Authorization: Bearer YOUR_API_KEY" \
  http://localhost:8000/v1/hooks/disable/prompt_enhancer

# Get hook information
curl -H "Authorization: Bearer YOUR_API_KEY" \
  http://localhost:8000/v1/hooks/info/prompt_enhancer
```

## Creating Custom Hooks

### 1. Inherit from Base Hook Class

```python
from src.hooks.base import PrepareHook, HookResult, HookPriority

class CustomPrepareHook(PrepareHook):
    def __init__(self):
        super().__init__(
            name="custom_prepare",
            priority=HookPriority.MEDIUM,
            enabled=True
        )
    
    async def execute(self, context, **kwargs):
        # Your custom logic here
        request_data = context.get("request_data", {})
        
        # Modify request_data as needed
        modified_request = request_data.copy()
        # ... your modifications ...
        
        return HookResult(
            success=True,
            data={
                "request_data": modified_request,
                "custom_info": "some data"
            }
        )
```

### 2. Register Your Hook

```python
from src.hooks import hook_manager

# Register your custom hook
custom_hook = CustomPrepareHook()
hook_manager.register_hook(custom_hook)
```

## Hook Context

Hooks receive a context dictionary containing:

```python
{
    "request_data": {
        "model": "gpt-3.5-turbo",
        "messages": [...],
        "temperature": 0.7,
        # ... other request parameters
    },
    "user_data": {
        "preferences": {...},
        # ... user-specific data
    },
    "session_id": "session-123",
    "user_identifier": "user@example.com",
    "model_config": {
        "type": "openai",
        "api_key": "...",
        # ... model configuration
    },
    "metadata": {
        # Metadata from previous hooks
    }
}
```

## Hook Execution Flow

1. **Prepare Hooks**: Execute before any processing, used for data preparation
2. **Preprocess Hooks**: Execute after prepare, used for request modification
3. **Request Processing**: Send request to LLM (hooks can modify this)
4. **Postprocess Hooks**: Process response from LLM (not yet implemented)
5. **Cleanup Hooks**: Final cleanup operations (not yet implemented)

## Configuration

Hooks can be configured through the `HooksConfig` class:

```python
from src.hooks.config import hooks_config

# Access configuration
print(hooks_config.enabled)  # True/False
print(hooks_config.timeout)  # Hook execution timeout
print(hooks_config.prepare_hooks)  # Prepare hook settings
```

## Best Practices

1. **Keep hooks lightweight**: Hooks should execute quickly to avoid delays
2. **Handle errors gracefully**: Always return appropriate `HookResult` objects  
3. **Use appropriate priorities**: Higher priority hooks execute first
4. **Document your hooks**: Provide clear docstrings
5. **Test thoroughly**: Write tests for custom hooks
6. **Consider side effects**: Be careful about modifying shared data

## Error Handling

Hooks should handle errors gracefully and return appropriate results:

```python
async def execute(self, context, **kwargs):
    try:
        # Your hook logic
        return HookResult(success=True, data={"result": "success"})
    except Exception as e:
        logger.error("Hook failed", error=str(e))
        return HookResult(success=False, error=str(e))
```

## Logging

The hooks system uses structured logging. Hook operations are automatically logged with context:

```
2025-08-01 16:58:24 [info] Executing hooks hook_count=2 hook_type=prepare session_id=demo-session-123
2025-08-01 16:58:24 [debug] Executing hook hook_name=prompt_enhancer hook_type=prepare priority=75
2025-08-01 16:58:24 [info] Enhanced user prompt enhanced_length=138 enhancement_type=code original_length=65
```

## Testing

Run the hooks tests:

```bash
# Run hooks-specific tests
uv run pytest tests/test_hooks.py -v

# Run the demo
uv run python examples/hooks_demo.py
```

## Advanced Usage

### Conditional Hook Execution

```python
def is_applicable(self, context):
    """Only run this hook for specific conditions."""
    request_data = context.get("request_data", {})
    messages = request_data.get("messages", [])
    
    # Only run for code-related requests
    if messages:
        content = messages[0].get("content", "").lower()
        return any(keyword in content for keyword in ["code", "python", "javascript"])
    
    return False
```

### Skip Remaining Hooks

```python
async def execute(self, context, **kwargs):
    # Some logic...
    
    if should_skip_remaining:
        return HookResult(
            success=True,
            skip_remaining=True,
            data={"reason": "Critical condition met"}
        )
```

This system provides a powerful and flexible way to customize the behavior of your AI API proxy while maintaining clean separation of concerns and extensibility.