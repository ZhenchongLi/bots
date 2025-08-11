# 测试分类说明

## 核心功能测试
- `test_config.py` - 配置系统测试
- `test_settings.py` - 设置管理测试
- `test_model_manager.py` - 模型管理器测试
- `test_platform_clients.py` - 平台客户端测试

## API 接口测试
- `test_api.py` - 核心API测试
- `test_openai_api.py` - OpenAI API兼容性测试
- `test_conversation_api.py` - 对话管理API测试
- `test_hooks_api.py` - Hooks管理API测试

## 认证和授权测试
- `test_auth.py` - 基础认证测试
- `test_auth_integration.py` - 认证集成测试
- `test_client_model.py` - 客户端模型测试

## Hooks系统测试
- `test_hooks.py` - Hooks核心功能测试
- `test_hooks_config.py` - Hooks配置测试
- `test_hooks_extended.py` - Hooks扩展功能测试
- `test_hooks_performance.py` - Hooks性能测试

## 适配器测试
- `test_adapter_manager.py` - 适配器管理器测试
- `test_coze_client.py` - Coze客户端适配器测试

## 集成测试
- `test_integration.py` - 系统集成测试
- `test_openai_library_integration.py` - OpenAI库集成测试

## 测试运行建议
```bash
# 运行所有测试
uv run pytest tests/ -v

# 按分类运行
uv run pytest tests/test_*api*.py -v  # API测试
uv run pytest tests/test_*hooks*.py -v  # Hooks测试
uv run pytest tests/test_*auth*.py -v  # 认证测试

# 性能和集成测试
uv run pytest tests/test_integration.py -v
uv run pytest tests/test_hooks_performance.py -v
```