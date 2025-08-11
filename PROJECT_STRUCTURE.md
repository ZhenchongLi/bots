# 项目结构说明

## 目录结构

```
📁 bots/                           # 项目根目录
├── 📁 .vscode/                    # VSCode 配置
│   ├── launch.json               # 调试配置
│   └── tasks.json               # 任务配置
├── 📁 src/                       # 源代码目录
│   ├── 📁 api/                   # API 路由层
│   │   ├── auth_api.py          # 认证管理接口
│   │   ├── conversation_api.py  # 对话管理接口
│   │   ├── hooks_api.py         # Hooks 管理接口
│   │   ├── openai_api.py        # OpenAI 标准接口
│   │   └── responses.py         # 响应格式化
│   ├── 📁 adapters/             # 平台适配器
│   │   ├── base.py             # 基础适配器
│   │   ├── coze_adapter.py     # Coze Bot 适配器
│   │   ├── manager.py          # 适配器管理器
│   │   └── proxy.py            # 代理适配器
│   ├── 📁 auth/                 # 认证系统
│   │   └── client_auth.py      # 客户端认证管理
│   ├── 📁 config/               # 配置管理
│   │   └── settings.py         # 环境配置
│   ├── 📁 core/                 # 核心业务逻辑
│   │   ├── model_manager.py    # 模型管理器
│   │   └── platform_clients.py # 平台客户端
│   ├── 📁 database/             # 数据层
│   │   ├── connection.py       # 数据库连接
│   │   ├── conversation_repository.py # 对话数据仓库
│   │   └── repository.py       # 基础数据仓库
│   ├── 📁 hooks/                # 🪝 Hooks 系统
│   │   ├── __init__.py         # 模块初始化和导出
│   │   ├── base.py             # 基础抽象类和接口
│   │   ├── builtin.py          # 内置 Hook 实现
│   │   ├── config.py           # Hook 配置系统
│   │   └── manager.py          # Hook 管理器
│   ├── 📁 log_config/           # 日志系统
│   │   ├── config.py           # 日志配置
│   │   └── middleware.py       # 日志中间件
│   ├── 📁 models/               # 数据模型
│   │   ├── client.py           # 客户端模型
│   │   ├── conversation.py     # 对话模型
│   │   └── openai.py           # OpenAI 模型
│   └── main.py                 # 应用入口点
├── 📁 tests/                    # 测试目录
│   ├── conftest.py             # 测试配置和fixture
│   ├── test_categories.md      # 测试分类说明
│   ├── 📁 核心功能测试/
│   │   ├── test_config.py      # 配置系统测试
│   │   ├── test_model_manager.py # 模型管理器测试
│   │   └── test_platform_clients.py # 平台客户端测试
│   ├── 📁 API接口测试/
│   │   ├── test_api.py         # 核心API测试
│   │   ├── test_openai_api.py  # OpenAI API兼容性测试
│   │   ├── test_conversation_api.py # 对话管理API测试
│   │   └── test_hooks_api.py   # Hooks管理API测试
│   ├── 📁 认证测试/
│   │   ├── test_auth.py        # 基础认证测试
│   │   ├── test_auth_integration.py # 认证集成测试
│   │   └── test_client_model.py # 客户端模型测试
│   ├── 📁 Hooks系统测试/
│   │   ├── test_hooks.py       # Hooks核心功能测试
│   │   ├── test_hooks_config.py # Hooks配置测试
│   │   ├── test_hooks_extended.py # Hooks扩展功能测试
│   │   └── test_hooks_performance.py # Hooks性能测试
│   └── 📁 集成测试/
│       ├── test_integration.py # 系统集成测试
│       └── test_openai_library_integration.py # OpenAI库集成测试
├── 📁 docs/                     # 文档目录
│   ├── hooks.md                # Hooks 完整文档
│   ├── hooks-quick-reference.md # Hooks 快速参考
│   └── adapter-development-guide.md # 适配器开发指南
├── 📁 examples/                 # 示例代码
│   ├── hooks_demo.py           # Hooks 基础演示
│   └── advanced_hooks_example.py # 高级 Hooks 示例
├── 📁 data/                     # 数据目录
│   └── proxy.db               # SQLite 数据库
├── 📁 logs/                     # 日志目录
│   └── proxy.log              # 应用日志
├── start.py                    # 启动脚本
├── pyproject.toml             # 项目配置
├── pytest.ini                # 测试配置
├── .env.example               # 环境变量示例
├── .env                       # 环境变量配置
├── .gitignore                 # Git忽略文件
├── Dockerfile                 # Docker配置
├── docker-compose.yml         # Docker Compose配置
├── CLAUDE.md                  # 开发指南
├── README.md                  # 项目说明
└── PROJECT_STRUCTURE.md       # 本文档
```

## 核心模块说明

### 🎯 API 层 (src/api/)
负责处理 HTTP 请求，提供 RESTful API 接口：
- **openai_api.py**: 核心 OpenAI 兼容 API，支持 chat/completions、completions、embeddings
- **hooks_api.py**: Hooks 管理 API，支持动态启用/禁用 hooks
- **conversation_api.py**: 对话管理 API，支持 CRUD 操作
- **auth_api.py**: 认证管理 API

### 🏗️ 核心层 (src/core/)
业务逻辑核心：
- **model_manager.py**: 模型配置和实例化管理
- **platform_clients.py**: 统一的平台客户端接口

### 🔌 适配器层 (src/adapters/)
处理不同 AI 平台的 API 差异：
- **base.py**: 适配器基类和接口定义
- **coze_adapter.py**: Coze Bot 平台适配
- **manager.py**: 适配器管理和路由

### 🪝 Hooks 系统 (src/hooks/)
可扩展的请求处理管道：
- **base.py**: Hook 基类和类型定义
- **builtin.py**: 内置 Hook 实现
- **manager.py**: Hook 管理器，负责注册和执行
- **config.py**: Hook 配置管理

### 💾 数据层 (src/database/)
数据持久化：
- **connection.py**: 数据库连接管理
- **conversation_repository.py**: 对话数据操作
- **repository.py**: 基础数据操作

### 🛡️ 认证层 (src/auth/)
API 认证和授权：
- **client_auth.py**: 客户端认证逻辑

## 开发工作流

1. **本地开发**: 使用 `uv run python start.py` 启动
2. **调试**: VSCode F5 调试，支持断点和变量查看
3. **测试**: `uv run pytest tests/ -v` 运行测试
4. **代码检查**: 集成 black、isort、flake8、mypy
5. **部署**: Docker 容器化部署

## 扩展指南

- **添加新平台**: 在 `src/adapters/` 创建新适配器
- **自定义 Hook**: 继承 `BaseHook` 类实现自定义逻辑
- **新增 API**: 在 `src/api/` 添加新的路由模块
- **数据模型**: 在 `src/models/` 定义新的数据结构