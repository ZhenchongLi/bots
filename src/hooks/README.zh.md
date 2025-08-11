# Hooks 系统 🪝

Hooks 系统提供了一种灵活的方式来扩展和自定义 OpenAI API 代理的行为。它允许您在请求处理管道的各个点注入自定义逻辑，实现请求增强、预处理、后处理和清理等功能。

## 🎯 概述

Hooks 系统支持四种类型的钩子：

- **Prepare** (`prepare`)：基于用户提示的数据准备和增强
- **Preprocess** (`preprocess`)：发送到大语言模型（LLM）之前的请求预处理
- **Postprocess** (`postprocess`)：从 LLM 接收响应后的响应处理（计划中）
- **Cleanup** (`cleanup`)：请求完成后的清理操作（计划中）

## 🏗️ 系统架构

```
请求流程：
用户请求 → Prepare Hooks → Preprocess Hooks → LLM 调用 → Postprocess Hooks → Cleanup Hooks → 响应
```

### 详细流程图

```
┌─────────────┐
│   用户请求   │
└─────┬───────┘
      │
      ▼
┌─────────────┐
│ Prepare     │
│ Hooks       │
└─────┬───────┘
      │
      ▼
┌─────────────┐
│ Preprocess  │
│ Hooks       │
└─────┬───────┘
      │
      ▼
┌─────────────┐
│  LLM 调用   │
└─────┬───────┘
      │
      ▼
┌─────────────┐
│ Postprocess │
│ Hooks       │
└─────┬───────┘
      │
      ▼
┌─────────────┐
│ Cleanup     │
│ Hooks       │
└─────┬───────┘
      │
      ▼
┌─────────────┐
│    响应     │
└─────────────┘
```

### 核心组件

- **HookManager**: 钩子管理器，负责注册、执行和管理所有钩子
- **BaseHook**: 所有钩子的基类，定义了钩子的基本接口
- **HookContext**: 钩子执行上下文，包含请求数据和元数据
- **HookResult**: 钩子执行结果，包含成功状态和返回数据

## 🔧 内置 Hooks

### 1. 提示增强 Hook (`prompt_enhancer`)

**类型**: `prepare`  
**优先级**: `HIGH` (75)

基于内容分析和预定义模板来增强用户提示，提高 AI 响应质量。

**功能：**
- 智能检测提示类型（代码、分析、通用、创意等）
- 应用适当的增强模板和结构化提示
- 在保留原始上下文的同时添加有用的指导信息
- 支持多语言提示增强

**示例：**
```
原始："你能帮我写 Python 代码吗？"
增强后："用户正在请求代码帮助：你能帮我写 Python 代码吗？

请提供：
1. 完整的代码示例
2. 详细的代码解释
3. 使用方法和注意事项"
```

### 2. 请求预处理器 Hook (`request_preprocessor`)

**类型**: `preprocess`  
**优先级**: `MEDIUM` (50)

预处理请求以确保最佳参数并添加有用的默认值。

**功能：**
- 为 `max_tokens` 和 `temperature` 设置合理的默认值
- 在有效范围内验证和调整参数
- 添加系统消息以获得更好的响应
- 记录所有进行的修改
- 处理模型特定的参数优化

**处理规则：**
- `temperature`: 默认 0.7，范围 [0.0, 2.0]
- `max_tokens`: 根据模型配置自动设置
- `top_p`: 默认 1.0，范围 [0.0, 1.0]

### 3. 上下文感知 Hook (`context_aware`)

**类型**: `prepare`  
**优先级**: `MEDIUM` (50)

基于对话历史和用户偏好添加上下文感知，提供个性化的 AI 体验。

**功能：**
- 分析会话历史和上下文
- 包含用户偏好和个性化设置
- 提供上下文相关的增强信息
- 支持多轮对话的连贯性

## 📡 API 接口

### 访问 Hook 状态

```bash
# 获取所有 hook 的状态
curl -H "Authorization: Bearer YOUR_API_KEY" \
  http://localhost:8000/v1/hooks/status

# 列出特定类型的 hook
curl -H "Authorization: Bearer YOUR_API_KEY" \
  http://localhost:8000/v1/hooks/list?hook_type=prepare

# 获取可用的 hook 类型
curl -H "Authorization: Bearer YOUR_API_KEY" \
  http://localhost:8000/v1/hooks/types
```

### 管理 Hooks

```bash
# 启用一个 hook
curl -X POST -H "Authorization: Bearer YOUR_API_KEY" \
  http://localhost:8000/v1/hooks/enable/prompt_enhancer

# 禁用一个 hook
curl -X POST -H "Authorization: Bearer YOUR_API_KEY" \
  http://localhost:8000/v1/hooks/disable/prompt_enhancer

# 获取 hook 详细信息
curl -H "Authorization: Bearer YOUR_API_KEY" \
  http://localhost:8000/v1/hooks/info/prompt_enhancer
```

### API 响应示例

**获取状态响应：**
```json
{
  "status": "success",
  "summary": {
    "total_hooks": 3,
    "enabled_hooks": 3,
    "disabled_hooks": 0
  },
  "hooks": {
    "prepare": [
      {
        "name": "prompt_enhancer",
        "enabled": true,
        "priority": 75,
        "class": "PromptEnhancerHook"
      }
    ],
    "preprocess": [
      {
        "name": "request_preprocessor",
        "enabled": true,
        "priority": 50,
        "class": "RequestPreprocessorHook"
      }
    ]
  }
}
```

## 🛠️ 创建自定义 Hooks

### 1. 继承自基础 Hook 类

```python
from src.hooks.base import PrepareHook, HookResult, HookPriority

class CustomPrepareHook(PrepareHook):
    def __init__(self):
        super().__init__(
            name="custom_prepare",
            priority=HookPriority.MEDIUM,
            enabled=True
        )
    
    def is_applicable(self, context):
        """判断此 hook 是否适用于当前上下文"""
        request_data = context.get("request_data", {})
        messages = request_data.get("messages", [])
        
        # 仅对包含特定关键词的请求运行
        if messages:
            content = messages[0].get("content", "").lower()
            return "custom" in content or "特定" in content
        
        return False
    
    async def execute(self, context, **kwargs):
        """执行 hook 逻辑"""
        try:
            request_data = context.get("request_data", {})
            
            # 根据需要修改 request_data
            modified_request = request_data.copy()
            
            # 添加自定义处理逻辑
            if modified_request.get("messages"):
                original_content = modified_request["messages"][0]["content"]
                enhanced_content = f"[自定义增强] {original_content}"
                modified_request["messages"][0]["content"] = enhanced_content
            
            return HookResult(
                success=True,
                data={
                    "request_data": modified_request,
                    "enhancement_type": "custom",
                    "original_length": len(request_data.get("messages", [{}])[0].get("content", "")),
                    "enhanced_length": len(enhanced_content)
                }
            )
        except Exception as e:
            return HookResult(success=False, error=str(e))
```

### 2. 注册你的 Hook

```python
from src.hooks import hook_manager

# 注册你的自定义 hook
custom_hook = CustomPrepareHook()
hook_manager.register_hook(custom_hook)

# 验证注册成功
hooks = hook_manager.list_hooks()
print(f"已注册 {len(hooks)} 个 hooks")
```

### 3. 高级 Hook 功能

```python
class AdvancedHook(PrepareHook):
    def __init__(self):
        super().__init__(
            name="advanced_hook",
            priority=HookPriority.HIGH,
            enabled=True
        )
    
    async def execute(self, context, **kwargs):
        # 访问会话信息
        session_id = context.get("session_id")
        user_id = context.get("user_identifier")
        
        # 访问模型配置
        model_config = context.get("model_config", {})
        model_type = model_config.get("type")
        
        # 访问之前 hook 的结果
        metadata = context.get("metadata", {})
        previous_results = {
            key: value for key, value in metadata.items() 
            if key.endswith("_result")
        }
        
        # 条件性跳过剩余 hooks
        if should_skip_remaining_hooks():
            return HookResult(
                success=True,
                skip_remaining=True,
                data={"reason": "特殊条件满足，跳过剩余处理"}
            )
        
        # 正常处理逻辑
        return HookResult(success=True, data={"processed": True})
```

## 📊 Hook 上下文

Hooks 会收到一个包含以下内容的上下文词典：

```python
{
    "request_data": {
        "model": "gpt-3.5-turbo",
        "messages": [...],
        "temperature": 0.7,
        "max_tokens": 1000,
        # ... 其他请求参数
    },
    "user_data": {
        "preferences": {...},
        "settings": {...},
        # ... 用户特定数据
    },
    "session_id": "session-123",
    "user_identifier": "user@example.com",
    "model_config": {
        "type": "openai",
        "api_key": "...",
        "base_url": "...",
        "max_tokens": 4096,
        # ... 模型配置
    },
    "metadata": {
        # 来自先前 hook 的元数据和结果
        "prompt_enhancer_result": {...},
        "request_preprocessor_result": {...}
    }
}
```

## ⚡ Hook 执行流程

1. **Prepare Hooks**：在任何处理之前执行，用于数据准备和增强
   - 按优先级从高到低执行
   - 可以修改请求数据和添加元数据
   - 结果会传递给后续 hooks

2. **Preprocess Hooks**：在 prepare 之后执行，用于请求预处理
   - 设置默认参数和验证
   - 优化请求参数
   - 添加系统级增强

3. **请求处理**：将处理后的请求发送到 LLM

4. **Postprocess Hooks**：处理来自 LLM 的响应（计划中）
   - 响应格式化和增强
   - 内容过滤和验证

5. **Cleanup Hooks**：最终清理操作（计划中）
   - 资源清理
   - 日志记录
   - 统计更新

## ⚙️ 配置管理

可以通过 `HooksConfig` 类配置 Hooks：

```python
from src.hooks.config import hooks_config

# 访问全局配置
print(f"Hooks 系统启用: {hooks_config.enabled}")
print(f"执行超时: {hooks_config.timeout}s")
print(f"失败时停止: {hooks_config.fail_on_error}")

# 访问特定类型的配置
prepare_config = hooks_config.prepare_hooks
preprocess_config = hooks_config.preprocess_hooks

# 配置示例
hooks_config.enabled = True
hooks_config.timeout = 30.0
hooks_config.fail_on_error = False
```

## 🎯 最佳实践

### 1. 性能优化

```python
class OptimizedHook(PrepareHook):
    def __init__(self):
        super().__init__(name="optimized_hook")
        # 缓存常用数据
        self._cache = {}
    
    def is_applicable(self, context):
        # 快速判断，避免不必要的处理
        request_data = context.get("request_data", {})
        return bool(request_data.get("messages"))
    
    async def execute(self, context, **kwargs):
        # 使用缓存避免重复计算
        cache_key = self._generate_cache_key(context)
        if cache_key in self._cache:
            return self._cache[cache_key]
        
        # 执行轻量级处理
        result = await self._lightweight_processing(context)
        
        # 缓存结果
        self._cache[cache_key] = result
        return result
```

### 2. 错误处理

```python
async def execute(self, context, **kwargs):
    try:
        # 你的 hook 逻辑
        result = await self._process_request(context)
        return HookResult(success=True, data=result)
    
    except ValidationError as e:
        # 验证错误 - 记录但不中断流程
        logger.warning("Hook validation failed", error=str(e))
        return HookResult(success=False, error=f"验证失败: {e}")
    
    except Exception as e:
        # 未预期错误 - 详细记录
        logger.error("Hook execution failed", 
                    hook_name=self.name, 
                    error=str(e), 
                    context_keys=list(context.keys()))
        return HookResult(success=False, error=f"执行失败: {e}")
```

### 3. 日志记录

```python
import structlog

logger = structlog.get_logger()

async def execute(self, context, **kwargs):
    session_id = context.get("session_id", "unknown")
    
    logger.info("Hook execution started", 
                hook_name=self.name,
                session_id=session_id)
    
    try:
        # 处理逻辑
        result = await self._process(context)
        
        logger.info("Hook execution completed successfully",
                   hook_name=self.name,
                   session_id=session_id,
                   processing_time=result.get("processing_time"))
        
        return HookResult(success=True, data=result)
    
    except Exception as e:
        logger.error("Hook execution failed",
                    hook_name=self.name,
                    session_id=session_id,
                    error=str(e))
        raise
```

### 4. 测试 Hooks

```python
import pytest
from src.hooks.base import HookContext

@pytest.mark.asyncio
async def test_custom_hook():
    # 创建测试上下文
    context = HookContext(
        request_data={
            "model": "gpt-3.5-turbo",
            "messages": [{"role": "user", "content": "test message"}]
        },
        session_id="test-session",
        user_identifier="test-user"
    )
    
    # 创建并测试 hook
    hook = CustomPrepareHook()
    result = await hook.execute(context.to_dict())
    
    # 验证结果
    assert result.success is True
    assert "request_data" in result.data
    assert result.data["enhancement_type"] == "custom"
```

## 🔍 调试和监控

### 启用详细日志

```bash
# 设置环境变量启用 hooks 调试日志
export LOG_LEVEL=debug
export HOOKS_DEBUG=true

# 运行服务
uv run python start.py
```

### 日志输出示例

```
2025-08-01 16:58:24 [info] Executing hooks hook_count=3 hook_type=prepare session_id=demo-session-123
2025-08-01 16:58:24 [debug] Executing hook hook_name=prompt_enhancer hook_type=prepare priority=75
2025-08-01 16:58:24 [info] Enhanced user prompt enhanced_length=138 enhancement_type=code original_length=65
2025-08-01 16:58:24 [debug] Hook executed successfully hook_name=prompt_enhancer has_data=true
2025-08-01 16:58:24 [info] Hook execution completed hook_type=prepare total_hooks=3 executed_hooks=3 successful_hooks=3
```

## 🧪 测试

### 运行 Hooks 测试

```bash
# 运行所有 hooks 相关测试
uv run pytest tests/test_hooks*.py -v

# 运行特定测试文件
uv run pytest tests/test_hooks.py -v

# 运行性能测试
uv run pytest tests/test_hooks_performance.py -v

# 运行扩展测试
uv run pytest tests/test_hooks_extended.py -v
```

### 运行演示

```bash
# 运行 hooks 系统演示
uv run python examples/hooks_demo.py
```

## 🚀 高级用法

### 条件性 Hook 执行

```python
def is_applicable(self, context):
    """仅在特定条件下运行此 hook"""
    request_data = context.get("request_data", {})
    messages = request_data.get("messages", [])
    
    # 仅对代码相关请求运行
    if messages:
        content = messages[0].get("content", "").lower()
        code_keywords = ["code", "python", "javascript", "代码", "编程"]
        return any(keyword in content for keyword in code_keywords)
    
    return False
```

### 动态 Hook 注册

```python
def register_dynamic_hook(hook_config):
    """根据配置动态注册 hook"""
    
    class DynamicHook(PrepareHook):
        def __init__(self, config):
            super().__init__(
                name=config["name"],
                priority=HookPriority(config["priority"]),
                enabled=config.get("enabled", True)
            )
            self.config = config
        
        async def execute(self, context, **kwargs):
            # 根据配置执行不同逻辑
            processor = self.config.get("processor")
            if processor == "enhance":
                return await self._enhance_prompt(context)
            elif processor == "validate":
                return await self._validate_request(context)
            else:
                return HookResult(success=True, data={})
    
    hook = DynamicHook(hook_config)
    hook_manager.register_hook(hook)
    return hook
```

### Hook 链式处理

```python
class ChainedHook(PrepareHook):
    def __init__(self, processors):
        super().__init__(name="chained_hook")
        self.processors = processors
    
    async def execute(self, context, **kwargs):
        """按顺序执行多个处理器"""
        current_context = context.copy()
        results = []
        
        for processor in self.processors:
            try:
                result = await processor.process(current_context)
                results.append(result)
                
                # 更新上下文供下一个处理器使用
                if result.get("updated_context"):
                    current_context.update(result["updated_context"])
                    
            except Exception as e:
                return HookResult(
                    success=False, 
                    error=f"处理器 {processor.__class__.__name__} 失败: {e}"
                )
        
        return HookResult(
            success=True,
            data={
                "request_data": current_context.get("request_data"),
                "chain_results": results,
                "processors_count": len(self.processors)
            }
        )
```

## 📈 性能监控

### Hook 执行统计

```python
from src.hooks import hook_manager
import time

class PerformanceMonitorHook(PrepareHook):
    def __init__(self):
        super().__init__(name="performance_monitor")
        self.stats = {
            "total_executions": 0,
            "total_time": 0,
            "average_time": 0,
            "errors": 0
        }
    
    async def execute(self, context, **kwargs):
        start_time = time.time()
        
        try:
            # 你的处理逻辑
            result = await self._process(context)
            
            # 更新统计
            execution_time = time.time() - start_time
            self.stats["total_executions"] += 1
            self.stats["total_time"] += execution_time
            self.stats["average_time"] = (
                self.stats["total_time"] / self.stats["total_executions"]
            )
            
            return HookResult(
                success=True,
                data={
                    **result,
                    "execution_time": execution_time,
                    "stats": self.stats.copy()
                }
            )
            
        except Exception as e:
            self.stats["errors"] += 1
            raise
```

该系统提供了一种强大而灵活的方式来定制您的 AI API 代理的行为，同时保持了清晰的关注点分离和可扩展性。通过合理使用 Hooks 系统，您可以实现复杂的请求处理逻辑，提高 AI 响应质量，并满足特定的业务需求。