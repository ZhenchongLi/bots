# LLM 链式调用与流式响应实现指南

## 场景描述

实现接收客户端 OpenAI API 流式请求，进行一系列 LLM 调用以及外部资源调取，并以流式方式返回给前端。能够告诉前端"稍等我正在进行信息整理"，然后逐步执行其他操作。

## 核心思路

这是一个经典的 AI 助手场景，主要利用 FastAPI 的 `StreamingResponse` 和异步生成器（async generator）来实现。

### 关键组件

1. **API 端点**: 在 `src/api/openai_api.py` 中处理聊天请求，返回 `StreamingResponse` 对象
2. **异步生成器**: 使用 `yield` 产出数据块，而不是 `return` 完整响应
3. **链式调用逻辑**: 在异步生成器内部编排整个调用链
4. **数据格式**: 遵循 OpenAI 的 Server-Sent Events (SSE) 格式

### 调用流程

1. **初始状态**: 立即 yield 一个"正在处理"的初始消息
2. **第一次 LLM 调用**: 分析用户问题，判断是否需要调用外部工具
3. **工具调用**: 如果需要，执行相应的工具函数（查询数据库、搜索网络等）
4. **第二次 LLM 调用**: 将工具结果和原始问题一起，生成最终回答（流式）
5. **流式输出**: 将每个数据块立即 yield 给前端

## 实现步骤

### 第一步：修改 FastAPI 端点支持流式响应

```python
# src/api/openai_api.py

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from typing import AsyncGenerator
import json

# 导入链式调用服务
from src.core.chain_service import stream_chat_with_chain

router = APIRouter()

@router.post("/v1/chat/completions")
async def chat_completions(request: Request):
    """
    处理 OpenAI 格式的聊天请求，支持流式响应和链式调用。
    """
    request_data = await request.json()
    stream = request_data.get("stream", False)

    if not stream:
        # 非流式逻辑
        return {"error": "Non-streaming requests are not supported in this example."}

    # 返回流式响应
    return StreamingResponse(
        stream_chat_with_chain(request_data),
        media_type="text/event-stream"
    )
```

### 第二步：创建链式调用的异步生成器

```python
# src/core/chain_service.py

import asyncio
import json
from typing import AsyncGenerator, Dict, Any

# 模拟的 LLM 客户端
class MockLLMClient:
    async def chat_with_tools(self, messages):
        """第一次调用：决定是否使用工具"""
        print("LLM Call 1: Analyzing user intent...")
        await asyncio.sleep(1)  # 模拟网络延迟
        
        # 假设模型决定调用工具
        return {
            "tool_calls": [{
                "function": {
                    "name": "search_database", 
                    "arguments": '{"query": "user_query"}'
                }
            }]
        }

    async def stream_chat(self, messages) -> AsyncGenerator[str, None]:
        """第二次调用：根据工具结果生成最终回答"""
        print("LLM Call 2: Generating final response...")
        final_response = "根据数据库查询结果，答案是42。"
        
        for char in final_response:
            yield char
            await asyncio.sleep(0.05)  # 模拟流式生成

# 模拟的工具执行器
async def execute_tool(tool_call):
    """执行外部工具调用"""
    print(f"Executing tool: {tool_call['function']['name']}")
    await asyncio.sleep(2)  # 模拟工具执行耗时
    return {"result": "The database returns '42'."}

# 核心的异步生成器函数
async def stream_chat_with_chain(request_data: Dict[str, Any]) -> AsyncGenerator[str, None]:
    """
    处理链式调用的异步生成器
    """
    llm_client = MockLLMClient()
    messages = request_data["messages"]

    # 1. 发送初始状态消息
    initial_message = "稍等，我正在分析您的问题并检索相关信息..."
    initial_chunk = {
        "choices": [{"delta": {"role": "assistant", "content": initial_message}}]
    }
    yield f"data: {json.dumps(initial_chunk)}\n\n"
    print("Sent initial status message to client.")

    try:
        # 2. 第一次 LLM 调用，判断意图和工具
        first_response = await llm_client.chat_with_tools(messages)

        tool_calls = first_response.get("tool_calls")
        if tool_calls:
            # 3. 执行工具调用
            tool_call = tool_calls[0]  # 简化处理，只处理第一个
            tool_output = await execute_tool(tool_call)

            # 构造新的消息流，包含工具调用的结果
            messages.append({
                "role": "assistant", 
                "content": None, 
                "tool_calls": tool_calls
            })
            messages.append({
                "role": "tool", 
                "tool_call_id": "some_id", 
                "name": tool_call['function']['name'], 
                "content": json.dumps(tool_output)
            })

            # 4. 第二次 LLM 调用，流式返回最终结果
            async for token in llm_client.stream_chat(messages):
                chunk = {"choices": [{"delta": {"content": token}}]}
                yield f"data: {json.dumps(chunk)}\n\n"
        else:
            # 如果不需要工具，直接流式返回结果
            async for token in llm_client.stream_chat(messages):
                chunk = {"choices": [{"delta": {"content": token}}]}
                yield f"data: {json.dumps(chunk)}\n\n"

    except Exception as e:
        print(f"An error occurred: {e}")
        error_chunk = {
            "choices": [{"delta": {"content": f"\n\n抱歉，处理时遇到错误: {e}"}}]
        }
        yield f"data: {json.dumps(error_chunk)}\n\n"
    finally:
        # 5. 发送结束标志
        yield "data: [DONE]\n\n"
        print("Stream finished.")
```

## 前端处理逻辑

前端需要处理流式数据的接收和显示：

1. **连接**: 使用 `fetch` 或 `EventSource` API 连接到 `/v1/chat/completions` 端点
2. **监听**: 监听 `message` 事件
3. **初始消息**: 第一个事件显示"稍等..."消息
4. **内容拼接**: 后续事件需要拼接 `delta.content`，覆盖或追加到初始消息

### 前端示例代码

```javascript
async function streamChat(messages) {
    const response = await fetch('/v1/chat/completions', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            messages: messages,
            stream: true
        })
    });

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let content = '';

    while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value);
        const lines = chunk.split('\n');

        for (const line of lines) {
            if (line.startsWith('data: ')) {
                const data = line.slice(6);
                if (data === '[DONE]') return;

                try {
                    const parsed = JSON.parse(data);
                    const delta = parsed.choices[0].delta;
                    if (delta.content) {
                        content += delta.content;
                        // 更新 UI 显示
                        updateChatDisplay(content);
                    }
                } catch (e) {
                    console.error('Parse error:', e);
                }
            }
        }
    }
}
```

## 优势特点

- **实时反馈**: 用户立即看到处理状态，提升体验
- **灵活控制**: 可以在任何时间点发送任何数据
- **错误处理**: 统一的错误格式和处理机制
- **扩展性**: 易于添加更多工具和处理步骤

## 部署建议

1. 在 `src/core/` 下创建 `chain_service.py`
2. 根据实际 LLM 客户端调整代码
3. 在 `src/api/openai_api.py` 中引用服务
4. 测试流式响应和错误处理

通过这种 `StreamingResponse` + `async generator` 的模式，可以完全控制与客户端的通信流，实现复杂的 AI 助手交互场景。