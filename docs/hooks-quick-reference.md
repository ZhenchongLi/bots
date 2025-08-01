# Hooks System 快速参考

## 🎯 核心概念

### Hook 类型
- **Prepare**: 数据准备，用户提示词增强
- **Preprocess**: 请求预处理，参数优化
- **Postprocess**: 响应后处理（计划中）
- **Cleanup**: 清理操作（计划中）

### 优先级
- `HIGHEST = 100` - 最高优先级
- `HIGH = 75` - 高优先级  
- `MEDIUM = 50` - 中等优先级（默认）
- `LOW = 25` - 低优先级
- `LOWEST = 0` - 最低优先级

## 🚀 快速开始

### 检查状态
```bash
curl -H "Authorization: Bearer YOUR_API_KEY" \
  http://localhost:8000/v1/hooks/status
```

### 创建自定义 Hook
```python
from src.hooks.base import PrepareHook, HookResult, HookPriority

class MyHook(PrepareHook):
    def __init__(self):
        super().__init__("my_hook", HookPriority.HIGH)
    
    async def execute(self, context, **kwargs):
        # 你的逻辑
        return HookResult(success=True, data={"modified": True})

# 注册
from src.hooks import hook_manager
hook_manager.register_hook(MyHook())
```

## 📋 内置 Hooks

| Hook 名称 | 类型 | 功能 | 优先级 |
|-----------|------|------|--------|
| `prompt_enhancer` | prepare | 提示词增强 | HIGH |
| `request_preprocessor` | preprocess | 请求预处理 | HIGH |
| `context_aware` | prepare | 上下文感知 | MEDIUM |

## 🔧 常用模式

### 条件执行
```python
def is_applicable(self, context):
    request_data = context.get("request_data", {})
    messages = request_data.get("messages", [])
    
    if messages:
        content = messages[0].get("content", "").lower()
        return "code" in content
    return False
```

### 跳过后续 Hook
```python
async def execute(self, context, **kwargs):
    if some_condition:
        return HookResult(success=True, skip_remaining=True)
    return HookResult(success=True)
```

### 错误处理
```python
async def execute(self, context, **kwargs):
    try:
        # 业务逻辑
        return HookResult(success=True, data=result)
    except Exception as e:
        logger.error("Hook failed", error=str(e))
        return HookResult(success=False, error=str(e))
```

## 🌐 API 端点

| 方法 | 端点 | 功能 |
|-----|------|------|
| GET | `/v1/hooks/status` | 获取所有状态 |
| GET | `/v1/hooks/list` | 列出 Hook |
| POST | `/v1/hooks/enable/{name}` | 启用 Hook |
| POST | `/v1/hooks/disable/{name}` | 禁用 Hook |
| GET | `/v1/hooks/info/{name}` | Hook 详情 |

## 📊 Hook Context 结构

```python
{
    "request_data": {
        "model": "gpt-3.5-turbo",
        "messages": [...],
        "temperature": 0.7,
        # ... 其他参数
    },
    "user_data": {...},          # 用户数据
    "session_id": "...",         # 会话ID
    "user_identifier": "...",    # 用户标识
    "model_config": {...},       # 模型配置
    "metadata": {...}            # Hook 元数据
}
```

## 🧪 测试

### 运行测试
```bash
# Hook 测试
uv run pytest tests/test_hooks.py -v

# 演示程序
uv run python examples/hooks_demo.py
```

### 测试模板
```python
@pytest.mark.asyncio
async def test_my_hook():
    hook = MyHook()
    context = {"request_data": {"messages": [...]}}
    
    result = await hook.execute(context)
    
    assert result.success is True
    assert "data" in result.data
```

## 🎯 实用示例

### 数据丰富
```python
class DataEnrichmentHook(PrepareHook):
    async def execute(self, context, **kwargs):
        # 从外部API获取数据
        enrichment = await self.fetch_data(context)
        
        if enrichment:
            # 添加系统消息
            messages = context["request_data"]["messages"]
            system_msg = {"role": "system", "content": enrichment}
            context["request_data"]["messages"] = [system_msg] + messages
        
        return HookResult(success=True, data={"enriched": bool(enrichment)})
```

### 智能路由
```python
class SmartRoutingHook(PreprocessHook):
    async def execute(self, context, **kwargs):
        content = context["request_data"]["messages"][-1]["content"]
        
        if "code" in content.lower():
            context["request_data"]["model"] = "gpt-4"
        elif "creative" in content.lower():
            context["request_data"]["model"] = "claude-3-opus"
        
        return HookResult(success=True, data={"routed": True})
```

### 内容过滤
```python
class SafetyHook(PrepareHook):
    async def execute(self, context, **kwargs):
        messages = context["request_data"]["messages"]
        
        for msg in messages:
            if self.is_inappropriate(msg.get("content", "")):
                return HookResult(success=False, error="Content blocked")
        
        return HookResult(success=True)
```

## 🔍 调试技巧

### 查看Hook状态
```python
from src.hooks import hook_manager

# 列出所有Hook
hooks = hook_manager.list_hooks()
for hook in hooks:
    print(f"{hook.name}: {hook.enabled}")

# 获取状态
status = hook_manager.get_hooks_status()
print(status)
```

### 性能监控
```python
import time

class TimedHook(PrepareHook):
    async def execute(self, context, **kwargs):
        start = time.time()
        try:
            result = await self.actual_logic(context)
            duration = time.time() - start
            logger.info(f"Hook executed in {duration:.3f}s")
            return result
        except Exception as e:
            duration = time.time() - start
            logger.error(f"Hook failed after {duration:.3f}s: {e}")
            raise
```

## 💡 最佳实践

1. **轻量级**: Hook 应该快速执行
2. **幂等性**: 多次执行应该有相同结果
3. **错误处理**: 始终捕获和处理异常
4. **日志记录**: 记录重要操作和错误
5. **测试覆盖**: 为每个 Hook 编写测试
6. **文档说明**: 清楚地记录 Hook 的功能和用法

## 🚨 注意事项

- Hook 执行失败不会中断主流程（除非返回 `success=False`）
- 高优先级 Hook 先执行
- 禁用的 Hook 不会执行
- Hook 之间可以通过 `context.metadata` 传递数据
- 避免在 Hook 中进行耗时操作
- 小心处理敏感数据，避免日志泄露