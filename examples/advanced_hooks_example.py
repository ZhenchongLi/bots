#!/usr/bin/env python3
"""
高级 Hooks 示例 - 展示链式调用和数据准备功能
"""
import asyncio
import sys
import os
import json
from typing import Dict, Any, Optional

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.hooks.base import PrepareHook, PreprocessHook, HookResult, HookPriority, HookContext
from src.hooks import hook_manager


class ChainedDataPreparationHook(PrepareHook):
    """链式数据准备 Hook - 展示复杂的数据准备流程"""
    
    def __init__(self):
        super().__init__(
            name="chained_data_preparation",
            priority=HookPriority.HIGHEST,
            enabled=True
        )
        self.knowledge_base = {
            "python": {
                "context": "Python是一种高级编程语言，广泛用于数据科学、Web开发和自动化。",
                "best_practices": ["使用虚拟环境", "遵循PEP8规范", "编写单元测试"],
                "common_libraries": ["requests", "pandas", "numpy", "flask", "django"]
            },
            "javascript": {
                "context": "JavaScript是一种动态编程语言，主要用于Web前端开发，也可用于后端。",
                "best_practices": ["使用现代ES6+语法", "避免全局变量", "使用严格模式"],
                "common_libraries": ["react", "vue", "express", "lodash", "axios"]
            },
            "ai": {
                "context": "人工智能是计算机科学的一个高度复杂分支，包括机器学习、深度学习等领域。",
                "concepts": ["监督学习", "无监督学习", "神经网络", "自然语言处理"],
                "tools": ["TensorFlow", "PyTorch", "scikit-learn", "OpenAI API"]
            }
        }
    
    async def execute(self, context: Dict[str, Any], **kwargs) -> HookResult:
        """执行链式数据准备"""
        try:
            request_data = context.get("request_data", {})
            messages = request_data.get("messages", [])
            
            if not messages:
                return HookResult(success=True, data={"prepared": False, "reason": "No messages"})
            
            user_message = messages[-1]
            if user_message.get("role") != "user":
                return HookResult(success=True, data={"prepared": False, "reason": "No user message"})
            
            content = user_message.get("content", "")
            
            # 链式处理步骤
            print("🔗 开始链式数据准备...")
            
            # 步骤1: 意图分析
            intent_result = await self._analyze_intent(content)
            print(f"   📊 意图分析: {intent_result}")
            
            # 步骤2: 知识检索
            knowledge_result = await self._retrieve_knowledge(content, intent_result)
            print(f"   📚 知识检索: 找到 {len(knowledge_result.get('contexts', []))} 个相关上下文")
            
            # 步骤3: 上下文构建
            context_result = await self._build_context(content, intent_result, knowledge_result)
            print(f"   🏗️ 上下文构建: 生成了 {len(context_result.get('enhanced_messages', []))} 条消息")
            
            # 步骤4: 提示词优化
            optimization_result = await self._optimize_prompt(content, context_result)
            print(f"   ⚡ 提示词优化: 应用了 {len(optimization_result.get('optimizations', []))} 项优化")
            
            # 构建最终的增强请求
            enhanced_request = request_data.copy()
            enhanced_request["messages"] = context_result.get("enhanced_messages", messages)
            
            # 应用提示词优化
            if optimization_result.get("optimized_content"):
                enhanced_request["messages"][-1]["content"] = optimization_result["optimized_content"]
            
            print("✅ 链式数据准备完成")
            
            return HookResult(
                success=True,
                data={
                    "prepared": True,
                    "chain_results": {
                        "intent": intent_result,
                        "knowledge": knowledge_result,
                        "context": context_result,
                        "optimization": optimization_result
                    },
                    "request_data": enhanced_request
                }
            )
            
        except Exception as e:
            print(f"❌ 链式数据准备失败: {e}")
            return HookResult(success=False, error=str(e))
    
    async def _analyze_intent(self, content: str) -> Dict[str, Any]:
        """分析用户意图"""
        await asyncio.sleep(0.1)  # 模拟处理时间
        
        content_lower = content.lower()
        intents = []
        confidence = 0.0
        
        # 检测编程语言
        if any(lang in content_lower for lang in ["python", "py", "django", "flask"]):
            intents.append("python_programming")
            confidence += 0.8
        
        if any(lang in content_lower for lang in ["javascript", "js", "react", "vue", "node"]):
            intents.append("javascript_programming")
            confidence += 0.8
        
        # 检测任务类型
        if any(task in content_lower for task in ["教程", "学习", "入门", "tutorial"]):
            intents.append("learning")
            confidence += 0.6
        
        if any(task in content_lower for task in ["代码", "实现", "开发", "code", "implement"]):
            intents.append("coding")
            confidence += 0.7
        
        if any(task in content_lower for task in ["解释", "说明", "什么是", "explain"]):
            intents.append("explanation")
            confidence += 0.5
        
        if any(task in content_lower for task in ["ai", "机器学习", "深度学习", "神经网络"]):
            intents.append("ai_topic")
            confidence += 0.9
        
        return {
            "intents": intents,
            "confidence": min(confidence, 1.0),
            "primary_intent": intents[0] if intents else "general"
        }
    
    async def _retrieve_knowledge(self, content: str, intent_result: Dict[str, Any]) -> Dict[str, Any]:
        """从知识库检索相关信息"""
        await asyncio.sleep(0.1)  # 模拟处理时间
        
        contexts = []
        relevant_keys = []
        
        # 根据意图检索知识
        for intent in intent_result.get("intents", []):
            if "python" in intent and "python" in self.knowledge_base:
                contexts.append(self.knowledge_base["python"])
                relevant_keys.append("python")
            elif "javascript" in intent and "javascript" in self.knowledge_base:
                contexts.append(self.knowledge_base["javascript"])
                relevant_keys.append("javascript")
            elif "ai" in intent and "ai" in self.knowledge_base:
                contexts.append(self.knowledge_base["ai"])
                relevant_keys.append("ai")
        
        return {
            "contexts": contexts,
            "relevant_keys": relevant_keys,
            "total_contexts": len(contexts)
        }
    
    async def _build_context(self, content: str, intent_result: Dict[str, Any], knowledge_result: Dict[str, Any]) -> Dict[str, Any]:
        """构建增强的上下文"""
        await asyncio.sleep(0.1)  # 模拟处理时间
        
        enhanced_messages = []
        
        # 构建系统消息
        system_context = []
        
        for context_data in knowledge_result.get("contexts", []):
            if "context" in context_data:
                system_context.append(context_data["context"])
            
            # 添加最佳实践
            if "best_practices" in context_data:
                practices = context_data["best_practices"]
                system_context.append(f"最佳实践: {', '.join(practices)}")
            
            # 添加常用库或工具
            if "common_libraries" in context_data:
                libs = context_data["common_libraries"]
                system_context.append(f"常用库: {', '.join(libs)}")
            
            if "tools" in context_data:
                tools = context_data["tools"]
                system_context.append(f"相关工具: {', '.join(tools)}")
        
        if system_context:
            system_message = {
                "role": "system",
                "content": f"相关背景知识:\n" + "\n".join(system_context)
            }
            enhanced_messages.append(system_message)
        
        # 添加原始用户消息
        enhanced_messages.append({
            "role": "user",
            "content": content
        })
        
        return {
            "enhanced_messages": enhanced_messages,
            "system_context": system_context,
            "context_added": len(system_context) > 0
        }
    
    async def _optimize_prompt(self, content: str, context_result: Dict[str, Any]) -> Dict[str, Any]:
        """优化提示词"""
        await asyncio.sleep(0.1)  # 模拟处理时间
        
        optimizations = []
        optimized_content = content
        
        # 添加结构化请求
        if any(keyword in content.lower() for keyword in ["代码", "实现", "code"]):
            if "请提供" not in content and "please provide" not in content.lower():
                optimized_content += "\n\n请提供详细的代码示例和解释。"
                optimizations.append("added_code_request_structure")
        
        # 添加具体要求
        if any(keyword in content.lower() for keyword in ["学习", "教程", "learn"]):
            if "步骤" not in content and "step" not in content.lower():
                optimized_content += "\n\n请按步骤详细说明。"
                optimizations.append("added_step_by_step_request")
        
        # 添加输出格式要求
        if any(keyword in content.lower() for keyword in ["比较", "分析", "compare"]):
            optimized_content += "\n\n请以表格或对比的形式展示结果。"
            optimizations.append("added_format_specification")
        
        return {
            "optimized_content": optimized_content if optimizations else None,
            "optimizations": optimizations,
            "optimization_applied": len(optimizations) > 0
        }
    
    def is_applicable(self, context: Dict[str, Any]) -> bool:
        """检查是否适用"""
        request_data = context.get("request_data", {})
        messages = request_data.get("messages", [])
        
        if not messages:
            return False
        
        user_message = messages[-1]
        if user_message.get("role") != "user":
            return False
        
        content = user_message.get("content", "").lower()
        
        # 检查是否包含需要数据准备的关键词
        trigger_keywords = [
            "python", "javascript", "代码", "编程", "开发",
            "学习", "教程", "解释", "实现", "ai", "机器学习"
        ]
        
        return any(keyword in content for keyword in trigger_keywords)


class IntelligentResponseFormatHook(PreprocessHook):
    """智能响应格式 Hook - 根据查询类型设置最佳响应参数"""
    
    def __init__(self):
        super().__init__(
            name="intelligent_response_format",
            priority=HookPriority.HIGH,
            enabled=True
        )
    
    async def execute(self, context: Dict[str, Any], **kwargs) -> HookResult:
        """智能设置响应参数"""
        try:
            request_data = context.get("request_data", {})
            messages = request_data.get("messages", [])
            
            if not messages:
                return HookResult(success=True)
            
            # 获取准备阶段的结果
            chain_results = context.get("metadata", {}).get("chained_data_preparation_result", {})
            intent_data = chain_results.get("chain_results", {}).get("intent", {})
            
            print("🎛️ 智能响应格式设置...")
            
            # 根据意图调整参数
            modifications = []
            
            if "coding" in intent_data.get("intents", []):
                # 代码任务需要更精确的输出
                request_data["temperature"] = 0.3
                request_data["max_tokens"] = 2000
                modifications.append("lowered_temperature_for_coding")
                modifications.append("increased_max_tokens_for_code")
            
            elif "explanation" in intent_data.get("intents", []):
                # 解释任务需要更详细的输出
                request_data["temperature"] = 0.7
                request_data["max_tokens"] = 1500
                modifications.append("balanced_temperature_for_explanation")
            
            elif "learning" in intent_data.get("intents", []):
                # 学习任务需要结构化输出
                request_data["temperature"] = 0.5
                request_data["max_tokens"] = 1800
                modifications.append("structured_output_for_learning")
            
            else:
                # 通用任务使用默认参数
                request_data["temperature"] = 0.7
                request_data["max_tokens"] = 1200
                modifications.append("default_parameters")
            
            # 添加响应格式指导
            if intent_data.get("confidence", 0) > 0.7:
                # 高置信度时添加格式化指导
                system_messages = [msg for msg in messages if msg.get("role") == "system"]
                if system_messages:
                    system_messages[0]["content"] += "\n\n请确保回答结构清晰，使用适当的格式。"
                    modifications.append("added_format_guidance")
            
            print(f"   ⚙️ 应用了 {len(modifications)} 项参数优化")
            
            return HookResult(
                success=True,
                data={
                    "request_data": request_data,
                    "modifications": modifications,
                    "intent_confidence": intent_data.get("confidence", 0)
                }
            )
            
        except Exception as e:
            print(f"❌ 智能响应格式设置失败: {e}")
            return HookResult(success=False, error=str(e))


async def demo_advanced_hooks():
    """演示高级 Hooks 功能"""
    print("🚀 高级 Hooks 演示 - 链式数据准备")
    print("=" * 60)
    
    # 注册自定义 Hook
    chained_hook = ChainedDataPreparationHook()
    format_hook = IntelligentResponseFormatHook()
    
    hook_manager.register_hook(chained_hook)
    hook_manager.register_hook(format_hook)
    
    # 测试场景
    test_scenarios = [
        {
            "name": "Python 学习请求",
            "content": "我想学习 Python 编程，请给我一个详细的入门教程"
        },
        {
            "name": "JavaScript 代码实现",
            "content": "请帮我用 JavaScript 实现一个简单的待办事项应用"
        },
        {
            "name": "AI 概念解释",
            "content": "请解释什么是机器学习和深度学习，它们有什么区别？"
        }
    ]
    
    for i, scenario in enumerate(test_scenarios, 1):
        print(f"\n📋 测试场景 {i}: {scenario['name']}")
        print("-" * 40)
        
        # 创建测试上下文
        context = HookContext(
            request_data={
                "model": "gpt-3.5-turbo",
                "messages": [
                    {"role": "user", "content": scenario["content"]}
                ]
            },
            session_id=f"demo-session-{i}",
            user_identifier="demo-user"
        )
        
        print(f"原始请求: {scenario['content'][:50]}...")
        
        # 执行准备阶段 Hook
        from src.hooks.base import HookType
        prepare_results = await hook_manager.execute_hooks(HookType.PREPARE, context)
        
        # 将准备结果添加到上下文
        for result in prepare_results:
            if result.success and result.data:
                context.request_data.update(result.data.get("request_data", {}))
                if result.data.get("chain_results"):
                    context.metadata["chained_data_preparation_result"] = result.data
        
        # 执行预处理阶段 Hook
        preprocess_results = await hook_manager.execute_hooks(HookType.PREPROCESS, context)
        
        # 将预处理结果添加到上下文
        for result in preprocess_results:
            if result.success and result.data:
                context.request_data.update(result.data.get("request_data", {}))
        
        # 显示最终结果
        final_request = context.request_data
        print(f"\n📊 处理结果:")
        print(f"   消息数量: {len(final_request.get('messages', []))}")
        print(f"   Temperature: {final_request.get('temperature', 'default')}")
        print(f"   Max tokens: {final_request.get('max_tokens', 'default')}")
        
        # 显示增强的消息
        messages = final_request.get("messages", [])
        for j, msg in enumerate(messages):
            role = msg.get("role", "unknown")
            content = msg.get("content", "")
            preview = content[:100] + "..." if len(content) > 100 else content
            print(f"   消息 {j+1} ({role}): {preview}")
        
        print(f"   ✅ 场景 {i} 处理完成")
    
    print(f"\n🎉 高级 Hooks 演示完成!")
    
    # 清理注册的 Hook
    hook_manager.unregister_hook("chained_data_preparation")
    hook_manager.unregister_hook("intelligent_response_format")


if __name__ == "__main__":
    asyncio.run(demo_advanced_hooks())