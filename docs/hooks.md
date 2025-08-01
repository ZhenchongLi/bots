# Hooks System 完整开发指南

## 📖 概述

Hooks 系统是 OpenAI API 代理服务的核心扩展机制，允许开发者在请求处理的各个阶段注入自定义逻辑。通过 Hooks 系统，您可以：

- **数据准备 (Prepare)**: 根据用户提示词进行数据准备和增强
- **请求预处理 (Preprocess)**: 在发送给 LLM 之前修改请求参数
- **响应后处理 (Postprocess)**: 处理 LLM 返回的响应（计划中）
- **清理操作 (Cleanup)**: 请求完成后的清理工作（计划中）

## 🏗 系统架构

### 核心组件

```
src/hooks/
├── __init__.py          # 模块初始化和导出
├── base.py             # 基础抽象类和接口
├── manager.py          # Hook 管理器
├── config.py           # 配置系统
├── builtin.py          # 内置 Hook 实现
└── README.md           # 详细文档
```

### 类层次结构

```
BaseHook (抽象基类)
├── PrepareHook (准备阶段)
├── PreprocessHook (预处理阶段)
├── PostprocessHook (后处理阶段)
└── CleanupHook (清理阶段)
```

## 🚀 快速开始

### 1. 检查 Hooks 状态

```bash
# 查看所有 Hook 状态
curl -H "Authorization: Bearer YOUR_API_KEY" \
  http://localhost:8000/v1/hooks/status

# 列出特定类型的 Hook
curl -H "Authorization: Bearer YOUR_API_KEY" \
  http://localhost:8000/v1/hooks/list?hook_type=prepare
```

### 2. 管理 Hooks

```bash
# 启用 Hook
curl -X POST -H "Authorization: Bearer YOUR_API_KEY" \
  http://localhost:8000/v1/hooks/enable/prompt_enhancer

# 禁用 Hook
curl -X POST -H "Authorization: Bearer YOUR_API_KEY" \
  http://localhost:8000/v1/hooks/disable/prompt_enhancer
```

### 3. 测试 Hooks 功能

```bash
# 运行演示程序
uv run python examples/hooks_demo.py

# 运行测试
uv run pytest tests/test_hooks.py -v
```

## 🔧 内置 Hooks

### 1. Prompt Enhancer Hook (`prepare`)

**功能**: 根据内容分析增强用户提示词

**特性**:
- 自动检测提示词类型（代码、分析、通用）
- 应用相应的增强模板
- 保持原始上下文的同时添加有用结构

**示例**:
```
原始: "帮我写 Python 代码"
增强: "用户请求代码帮助: 帮我写 Python 代码\n\n请提供代码示例和解释。"
```

**配置**:
```python
# src/hooks/config.py
prepare_hooks = {
    "prompt_enhancer": {
        "enabled": True,
        "enhancement_templates": {
            "default": "基于用户请求: {user_prompt}\n\n请提供全面的回答。",
            "code": "用户请求代码帮助: {user_prompt}\n\n请提供代码示例和解释。",
            "analysis": "用户需要分析: {user_prompt}\n\n请提供详细分析和见解。"
        }
    }
}
```

### 2. Request Preprocessor Hook (`preprocess`)

**功能**: 预处理请求以确保最佳参数

**特性**:
- 为 `max_tokens` 和 `temperature` 设置合理默认值
- 验证并调整参数在有效范围内
- 添加有用的系统消息
- 记录所有修改

**配置**:
```python
preprocess_hooks = {
    "request_preprocessor": {
        "enabled": True,
        "max_tokens_adjustment": True,
        "temperature_adjustment": True,
        "add_system_messages": True
    }
}
```

### 3. Context Aware Hook (`prepare`)

**功能**: 基于对话历史和用户偏好添加上下文感知

**特性**:
- 考虑会话历史
- 整合用户偏好
- 为更好的响应提供上下文信息

## 💻 开发自定义 Hook

### 第一步：创建 Hook 类

```python
# my_custom_hook.py
from src.hooks.base import PrepareHook, HookResult, HookPriority
import structlog

logger = structlog.get_logger()

class DataEnrichmentHook(PrepareHook):
    """数据丰富化 Hook - 从外部数据源增强用户查询"""
    
    def __init__(self):
        super().__init__(
            name="data_enrichment",
            priority=HookPriority.HIGH,
            enabled=True
        )
        self.external_data_api = "https://api.example.com"
    
    async def execute(self, context, **kwargs):
        """执行数据丰富化逻辑"""
        try:
            request_data = context.get("request_data", {})
            messages = request_data.get("messages", [])
            
            if not messages:
                return HookResult(success=True, data={"enriched": False})
            
            user_message = messages[-1]  # 获取最新用户消息
            if user_message.get("role") != "user":
                return HookResult(success=True, data={"enriched": False})
            
            # 从外部 API 获取相关数据
            enrichment_data = await self._fetch_enrichment_data(
                user_message.get("content", "")
            )
            
            if enrichment_data:
                # 创建增强的系统消息
                enriched_system_message = {
                    "role": "system",
                    "content": f"相关背景信息: {enrichment_data['context']}"
                }
                
                # 添加到消息列表开头
                enhanced_messages = [enriched_system_message] + messages
                enhanced_request = request_data.copy()
                enhanced_request["messages"] = enhanced_messages
                
                logger.info(
                    "Data enrichment applied",
                    enrichment_type=enrichment_data.get("type"),
                    data_length=len(enrichment_data.get("context", ""))
                )
                
                return HookResult(
                    success=True,
                    data={
                        "enriched": True,
                        "enrichment_type": enrichment_data.get("type"),
                        "request_data": enhanced_request
                    }
                )
            
            return HookResult(success=True, data={"enriched": False})
            
        except Exception as e:
            logger.error("Data enrichment hook failed", error=str(e))
            return HookResult(success=False, error=str(e))
    
    async def _fetch_enrichment_data(self, query: str):
        """从外部 API 获取丰富数据"""
        import aiohttp
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.external_data_api}/enrich",
                    params={"query": query},
                    timeout=aiohttp.ClientTimeout(total=5.0)
                ) as response:
                    if response.status == 200:
                        return await response.json()
            return None
        except Exception as e:
            logger.warning("Failed to fetch enrichment data", error=str(e))
            return None
    
    def is_applicable(self, context):
        """检查是否应该执行此 Hook"""
        request_data = context.get("request_data", {})
        messages = request_data.get("messages", [])
        
        # 只对包含特定关键词的查询执行
        if messages:
            content = messages[-1].get("content", "").lower()
            keywords = ["数据", "信息", "查询", "research", "analysis"]
            return any(keyword in content for keyword in keywords)
        
        return False
```

### 第二步：注册 Hook

```python
# 方式1: 直接注册
from src.hooks import hook_manager
from my_custom_hook import DataEnrichmentHook

# 创建并注册 Hook
custom_hook = DataEnrichmentHook()
hook_manager.register_hook(custom_hook)

# 方式2: 在应用启动时注册
# src/main.py
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时注册自定义 Hook
    configure_logging()
    await init_db()
    
    # 注册自定义 Hook
    from my_custom_hook import DataEnrichmentHook
    hook_manager.register_hook(DataEnrichmentHook())
    
    yield
    # 关闭时的清理工作
```

### 第三步：配置和测试

```python
# 测试自定义 Hook
import asyncio
from src.hooks import hook_manager, HookType, HookContext

async def test_custom_hook():
    context = HookContext(
        request_data={
            "messages": [
                {"role": "user", "content": "我需要查询最新的市场数据"}
            ]
        },
        session_id="test-session"
    )
    
    results = await hook_manager.execute_hooks(HookType.PREPARE, context)
    
    for result in results:
        if result.success:
            print(f"Hook 执行成功: {result.data}")
        else:
            print(f"Hook 执行失败: {result.error}")

# 运行测试
asyncio.run(test_custom_hook())
```

## 🔄 Hook 执行流程

### 完整请求处理流程

```mermaid
graph TD
    A[接收请求] --> B[创建 Hook Context]
    B --> C[执行 Prepare Hooks]
    C --> D[执行 Preprocess Hooks]
    D --> E[发送到 LLM]
    E --> F[执行 Postprocess Hooks]
    F --> G[执行 Cleanup Hooks]
    G --> H[返回响应]
```

### Hook Context 结构

```python
class HookContext:
    def __init__(self):
        self.request_data = {
            "model": "gpt-3.5-turbo",
            "messages": [
                {"role": "user", "content": "用户消息"}
            ],
            "temperature": 0.7,
            "max_tokens": 4096,
            # ... 其他请求参数
        }
        self.user_data = {
            "preferences": {"language": "zh", "style": "formal"},
            "history": [],
            # ... 用户相关数据
        }
        self.session_id = "session-uuid"
        self.user_identifier = "user@example.com"
        self.model_config = {
            "type": "openai",
            "api_key": "sk-...",
            "base_url": "https://api.openai.com/v1"
        }
        self.metadata = {
            # 前面 Hook 的执行结果
        }
```

## 🎛 高级配置

### 动态 Hook 配置

```python
# src/hooks/config.py
class DynamicHooksConfig(HooksConfig):
    """支持动态配置的 Hook 配置"""
    
    def update_hook_config(self, hook_name: str, config: Dict[str, Any]):
        """动态更新 Hook 配置"""
        if hook_name in self.prepare_hooks:
            self.prepare_hooks[hook_name].update(config)
        elif hook_name in self.preprocess_hooks:
            self.preprocess_hooks[hook_name].update(config)
    
    def reload_from_database(self):
        """从数据库重新加载配置"""
        # 实现从数据库加载配置的逻辑
        pass
```

### 条件执行 Hook

```python
class ConditionalHook(PrepareHook):
    """根据条件执行的 Hook"""
    
    def __init__(self):
        super().__init__(name="conditional_hook")
        self.conditions = {
            "user_type": ["premium", "enterprise"],
            "model_type": ["gpt-4", "claude-3"],
            "time_range": {"start": "09:00", "end": "18:00"}
        }
    
    def is_applicable(self, context):
        """复杂条件判断"""
        user_data = context.get("user_data", {})
        request_data = context.get("request_data", {})
        
        # 检查用户类型
        user_type = user_data.get("type")
        if user_type not in self.conditions["user_type"]:
            return False
        
        # 检查模型类型
        model = request_data.get("model", "")
        if not any(mt in model for mt in self.conditions["model_type"]):
            return False
        
        # 检查时间范围
        import datetime
        now = datetime.datetime.now().time()
        start_time = datetime.time.fromisoformat(self.conditions["time_range"]["start"])
        end_time = datetime.time.fromisoformat(self.conditions["time_range"]["end"])
        
        if not (start_time <= now <= end_time):
            return False
        
        return True
```

### 链式 Hook 处理

```python
class ChainedHook(PrepareHook):
    """支持链式处理的 Hook"""
    
    def __init__(self):
        super().__init__(name="chained_hook")
        self.processors = [
            self._extract_entities,
            self._enrich_context,
            self._format_prompt
        ]
    
    async def execute(self, context, **kwargs):
        """链式执行多个处理器"""
        request_data = context.get("request_data", {})
        
        for processor in self.processors:
            try:
                request_data = await processor(request_data, context)
            except Exception as e:
                logger.error(f"Processor {processor.__name__} failed", error=str(e))
                return HookResult(success=False, error=str(e))
        
        return HookResult(
            success=True,
            data={"request_data": request_data}
        )
    
    async def _extract_entities(self, request_data, context):
        """实体提取处理器"""
        # 实现实体提取逻辑
        return request_data
    
    async def _enrich_context(self, request_data, context):
        """上下文丰富处理器"""
        # 实现上下文丰富逻辑
        return request_data
    
    async def _format_prompt(self, request_data, context):
        """提示词格式化处理器"""
        # 实现提示词格式化逻辑
        return request_data
```

## 📊 监控和调试

### Hook 性能监控

```python
import time
from src.hooks.base import PrepareHook, HookResult

class MonitoredHook(PrepareHook):
    """带性能监控的 Hook"""
    
    async def execute(self, context, **kwargs):
        start_time = time.time()
        
        try:
            result = await self._actual_execute(context, **kwargs)
            execution_time = time.time() - start_time
            
            logger.info(
                "Hook execution completed",
                hook_name=self.name,
                execution_time=execution_time,
                success=result.success
            )
            
            return result
        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(
                "Hook execution failed",
                hook_name=self.name,
                execution_time=execution_time,
                error=str(e)
            )
            raise
    
    async def _actual_execute(self, context, **kwargs):
        """实际的 Hook 执行逻辑"""
        # 实现具体逻辑
        pass
```

### 调试工具

```python
# debug_hooks.py
from src.hooks import hook_manager

def debug_hook_execution():
    """调试 Hook 执行"""
    print("=== Hook Manager Debug Info ===")
    
    status = hook_manager.get_hooks_status()
    for hook_type, hooks in status.items():
        print(f"\n{hook_type.upper()} Hooks ({len(hooks)}):")
        for hook in hooks:
            status_icon = "✅" if hook["enabled"] else "❌"
            print(f"  {status_icon} {hook['name']} (priority: {hook['priority']})")
    
    print(f"\nTotal registered hooks: {len(hook_manager._hook_registry)}")

if __name__ == "__main__":
    debug_hook_execution()
```

## 🧪 测试最佳实践

### Hook 单元测试

```python
# test_custom_hooks.py
import pytest
from unittest.mock import AsyncMock, patch
from my_custom_hook import DataEnrichmentHook
from src.hooks.base import HookContext

@pytest.fixture
def sample_context():
    return HookContext(
        request_data={
            "messages": [
                {"role": "user", "content": "我需要查询市场数据"}
            ]
        },
        session_id="test-session"
    )

class TestDataEnrichmentHook:
    
    @pytest.mark.asyncio
    async def test_hook_execution_success(self, sample_context):
        """测试 Hook 成功执行"""
        hook = DataEnrichmentHook()
        
        # Mock 外部 API 调用
        with patch.object(hook, '_fetch_enrichment_data') as mock_fetch:
            mock_fetch.return_value = {
                "type": "market_data",
                "context": "当前市场趋势显示..."
            }
            
            result = await hook.execute(sample_context.to_dict())
            
            assert result.success is True
            assert result.data["enriched"] is True
            assert "request_data" in result.data
    
    @pytest.mark.asyncio
    async def test_hook_no_enrichment(self, sample_context):
        """测试 Hook 无需增强的情况"""
        hook = DataEnrichmentHook()
        
        # 修改消息内容，不包含关键词
        sample_context.request_data["messages"][0]["content"] = "Hello world"
        
        result = await hook.execute(sample_context.to_dict())
        
        assert result.success is True
        assert result.data["enriched"] is False
    
    def test_is_applicable(self, sample_context):
        """测试适用性检查"""
        hook = DataEnrichmentHook()
        
        # 包含关键词的情况
        assert hook.is_applicable(sample_context.to_dict()) is True
        
        # 不包含关键词的情况
        sample_context.request_data["messages"][0]["content"] = "Hello"
        assert hook.is_applicable(sample_context.to_dict()) is False
```

### 集成测试

```python
# test_hooks_integration.py
import pytest
from src.hooks import hook_manager, HookType, HookContext

@pytest.mark.asyncio
async def test_full_hook_pipeline():
    """测试完整的 Hook 流水线"""
    
    # 创建测试上下文
    context = HookContext(
        request_data={
            "model": "gpt-3.5-turbo",
            "messages": [
                {"role": "user", "content": "帮我写 Python 代码"}
            ]
        }
    )
    
    # 执行 Prepare Hooks
    prepare_results = await hook_manager.execute_hooks(HookType.PREPARE, context)
    assert len(prepare_results) > 0
    assert all(result.success for result in prepare_results)
    
    # 执行 Preprocess Hooks
    preprocess_results = await hook_manager.execute_hooks(HookType.PREPROCESS, context)
    assert len(preprocess_results) > 0
    assert all(result.success for result in preprocess_results)
    
    # 验证请求数据被正确修改
    final_request = context.request_data
    assert "max_tokens" in final_request
    assert "temperature" in final_request
```

## 🚀 部署和生产考虑

### 性能优化

1. **Hook 执行超时**: 设置合理的超时时间
2. **并发限制**: 控制同时执行的 Hook 数量
3. **缓存策略**: 对重复请求使用缓存
4. **异步执行**: 使用异步 I/O 避免阻塞

### 错误处理

1. **优雅降级**: Hook 失败时不影响主流程
2. **重试机制**: 对临时失败的 Hook 进行重试
3. **报警监控**: 对 Hook 失败进行监控和报警

### 安全考虑

1. **输入验证**: 验证 Hook 输入数据
2. **权限控制**: 限制 Hook 的操作权限
3. **敏感数据**: 避免在日志中泄露敏感信息

## 📚 API 参考

### Hook Manager API

```python
class HookManager:
    def register_hook(self, hook: BaseHook) -> None
    def unregister_hook(self, hook_name: str) -> bool
    def get_hook(self, hook_name: str) -> Optional[BaseHook]
    def list_hooks(self, hook_type: Optional[HookType] = None) -> List[BaseHook]
    async def execute_hooks(self, hook_type: HookType, context: HookContext) -> List[HookResult]
    def enable_hook(self, hook_name: str) -> bool
    def disable_hook(self, hook_name: str) -> bool
    def get_hooks_status(self) -> Dict[str, Any]
```

### REST API 端点

- `GET /v1/hooks/status` - 获取所有 Hook 状态
- `GET /v1/hooks/list` - 列出 Hook
- `POST /v1/hooks/enable/{hook_name}` - 启用 Hook
- `POST /v1/hooks/disable/{hook_name}` - 禁用 Hook
- `GET /v1/hooks/info/{hook_name}` - 获取 Hook 信息
- `GET /v1/hooks/types` - 获取可用的 Hook 类型

## 🎯 实战案例

### 案例1：智能路由 Hook

根据用户查询自动选择最适合的模型：

```python
class IntelligentRoutingHook(PreprocessHook):
    """智能路由 Hook - 根据查询类型选择最佳模型"""
    
    def __init__(self):
        super().__init__(name="intelligent_routing")
        self.model_mappings = {
            "code": ["gpt-4", "claude-3-sonnet"],
            "creative": ["gpt-4", "claude-3-opus"],
            "analysis": ["gpt-4", "claude-3-sonnet"],
            "general": ["gpt-3.5-turbo", "claude-3-haiku"]
        }
    
    async def execute(self, context, **kwargs):
        request_data = context.get("request_data", {})
        messages = request_data.get("messages", [])
        
        if not messages:
            return HookResult(success=True)
        
        # 分析查询类型
        query_type = self._analyze_query_type(messages[-1].get("content", ""))
        
        # 选择最佳模型
        if query_type in self.model_mappings:
            current_model = request_data.get("model", "")
            best_models = self.model_mappings[query_type]
            
            if current_model not in best_models:
                # 切换到更适合的模型
                new_model = best_models[0]  # 选择第一个推荐模型
                request_data["model"] = new_model
                
                logger.info(
                    "Model switched for better performance",
                    original_model=current_model,
                    new_model=new_model,
                    query_type=query_type
                )
        
        return HookResult(
            success=True,
            data={"request_data": request_data}
        )
```

### 案例2：内容安全 Hook

检查和过滤不当内容：

```python
class ContentSafetyHook(PrepareHook):
    """内容安全 Hook - 检查和过滤不当内容"""
    
    async def execute(self, context, **kwargs):
        request_data = context.get("request_data", {})
        messages = request_data.get("messages", [])
        
        for message in messages:
            if message.get("role") == "user":
                content = message.get("content", "")
                
                # 检查是否包含不当内容
                if await self._contains_inappropriate_content(content):
                    # 拒绝处理请求
                    return HookResult(
                        success=False,
                        error="请求包含不当内容，已被拒绝处理"
                    )
        
        return HookResult(success=True)
    
    async def _contains_inappropriate_content(self, content: str) -> bool:
        """检查内容是否包含不当信息"""
        # 实现内容安全检查逻辑
        inappropriate_keywords = ["spam", "abuse", "illegal"]
        return any(keyword in content.lower() for keyword in inappropriate_keywords)
```

通过这个完整的开发指南，您可以充分利用 Hooks 系统来扩展和自定义 OpenAI API 代理服务的功能。