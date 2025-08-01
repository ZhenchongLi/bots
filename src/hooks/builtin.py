"""
Built-in hooks for common use cases.
"""
from typing import Dict, Any, List, Optional
import structlog
from .base import PrepareHook, PreprocessHook, HookResult, HookPriority
from .config import hooks_config

logger = structlog.get_logger()


class PromptEnhancerHook(PrepareHook):
    """Hook for enhancing user prompts based on context and rules."""
    
    def __init__(self):
        super().__init__(
            name="prompt_enhancer",
            priority=HookPriority.HIGH,
            enabled=hooks_config.prepare_hooks.get("prompt_enhancer", {}).get("enabled", True)
        )
        self.enhancement_templates = hooks_config.prepare_hooks.get("prompt_enhancer", {}).get(
            "enhancement_templates", {
                "default": "Based on the user's request: {user_prompt}\n\nPlease provide a comprehensive response.",
                "code": "User is asking for code help: {user_prompt}\n\nProvide code examples and explanations.",
                "analysis": "User needs analysis: {user_prompt}\n\nProvide detailed analysis and insights."
            }
        )
    
    async def execute(self, context: Dict[str, Any], **kwargs) -> HookResult:
        """Enhance user prompts based on context."""
        try:
            request_data = context.get("request_data", {})
            messages = request_data.get("messages", [])
            
            if not messages:
                return HookResult(success=True, data={"enhanced": False, "reason": "No messages to enhance"})
            
            enhanced_messages = []
            enhancement_applied = False
            
            for message in messages:
                if message.get("role") == "user":
                    content = message.get("content", "")
                    
                    # Determine enhancement type based on content
                    enhancement_type = self._detect_enhancement_type(content)
                    template = self.enhancement_templates.get(enhancement_type, self.enhancement_templates["default"])
                    
                    # Apply enhancement if template is more than just placeholder
                    if "{user_prompt}" in template and template != "{user_prompt}":
                        enhanced_content = template.format(user_prompt=content)
                        enhanced_message = message.copy()
                        enhanced_message["content"] = enhanced_content
                        enhanced_messages.append(enhanced_message)
                        enhancement_applied = True
                        
                        logger.info(
                            "Enhanced user prompt",
                            original_length=len(content),
                            enhanced_length=len(enhanced_content),
                            enhancement_type=enhancement_type
                        )
                    else:
                        enhanced_messages.append(message)
                else:
                    enhanced_messages.append(message)
            
            # Update request data with enhanced messages
            enhanced_request_data = request_data.copy()
            enhanced_request_data["messages"] = enhanced_messages
            
            return HookResult(
                success=True,
                data={
                    "enhanced": enhancement_applied,
                    "original_message_count": len(messages),
                    "enhanced_message_count": len(enhanced_messages),
                    "request_data": enhanced_request_data
                }
            )
            
        except Exception as e:
            logger.error("Error in prompt enhancer hook", error=str(e))
            return HookResult(success=False, error=str(e))
    
    def _detect_enhancement_type(self, content: str) -> str:
        """Detect the type of enhancement needed based on content."""
        content_lower = content.lower()
        
        code_keywords = ["code", "function", "class", "method", "script", "program", "debug", "error"]
        analysis_keywords = ["analyze", "analysis", "compare", "evaluate", "review", "assess"]
        
        if any(keyword in content_lower for keyword in code_keywords):
            return "code"
        elif any(keyword in content_lower for keyword in analysis_keywords):
            return "analysis"
        else:
            return "default"


class RequestPreprocessorHook(PreprocessHook):
    """Hook for preprocessing requests before sending to LLM."""
    
    def __init__(self):
        super().__init__(
            name="request_preprocessor",
            priority=HookPriority.HIGH,
            enabled=hooks_config.preprocess_hooks.get("request_preprocessor", {}).get("enabled", True)
        )
        self.config = hooks_config.preprocess_hooks.get("request_preprocessor", {})
    
    async def execute(self, context: Dict[str, Any], **kwargs) -> HookResult:
        """Preprocess request data before sending to LLM."""
        try:
            request_data = context.get("request_data", {})
            model_config = context.get("model_config", {})
            
            processed_request = request_data.copy()
            modifications = []
            
            # Adjust max_tokens if enabled
            if self.config.get("max_tokens_adjustment", True):
                if "max_tokens" not in processed_request or processed_request["max_tokens"] is None:
                    # Set reasonable default based on model
                    default_max_tokens = model_config.get("max_tokens", 4096)
                    processed_request["max_tokens"] = min(default_max_tokens, 4096)
                    modifications.append(f"Set max_tokens to {processed_request['max_tokens']}")
            
            # Adjust temperature for better responses
            if self.config.get("temperature_adjustment", True):
                if "temperature" not in processed_request or processed_request["temperature"] is None:
                    processed_request["temperature"] = 0.7  # Balanced temperature
                    modifications.append("Set temperature to 0.7")
                elif processed_request["temperature"] > 1.5:
                    processed_request["temperature"] = 1.0  # Cap at reasonable level
                    modifications.append("Capped temperature at 1.0")
            
            # Add system messages if enabled and beneficial
            if self.config.get("add_system_messages", True):
                messages = processed_request.get("messages", [])
                if messages and not any(msg.get("role") == "system" for msg in messages):
                    # Add helpful system message for better responses
                    system_message = {
                        "role": "system",
                        "content": "You are a helpful assistant. Provide clear, accurate, and comprehensive responses."
                    }
                    processed_request["messages"] = [system_message] + messages
                    modifications.append("Added system message")
            
            # Validate request parameters
            self._validate_request_parameters(processed_request)
            
            logger.info(
                "Request preprocessing completed",
                modifications_count=len(modifications),
                modifications=modifications
            )
            
            return HookResult(
                success=True,
                data={
                    "request_data": processed_request,
                    "modifications": modifications,
                    "original_request": request_data
                }
            )
            
        except Exception as e:
            logger.error("Error in request preprocessor hook", error=str(e))
            return HookResult(success=False, error=str(e))
    
    def _validate_request_parameters(self, request_data: Dict[str, Any]) -> None:
        """Validate and adjust request parameters."""
        # Ensure temperature is within valid range
        if "temperature" in request_data:
            temp = request_data["temperature"]
            if temp < 0:
                request_data["temperature"] = 0
            elif temp > 2:
                request_data["temperature"] = 2
        
        # Ensure top_p is within valid range
        if "top_p" in request_data:
            top_p = request_data["top_p"]
            if top_p < 0:
                request_data["top_p"] = 0
            elif top_p > 1:
                request_data["top_p"] = 1
        
        # Ensure max_tokens is positive
        if "max_tokens" in request_data and request_data["max_tokens"] is not None:
            if request_data["max_tokens"] <= 0:
                request_data["max_tokens"] = 1024


class ContextAwareHook(PrepareHook):
    """Hook that adds context awareness to prompts based on conversation history."""
    
    def __init__(self):
        super().__init__(
            name="context_aware",
            priority=HookPriority.MEDIUM,
            enabled=True
        )
    
    async def execute(self, context: Dict[str, Any], **kwargs) -> HookResult:
        """Add context awareness to prompts."""
        try:
            request_data = context.get("request_data", {})
            user_data = context.get("user_data", {})
            session_id = context.get("session_id")
            
            messages = request_data.get("messages", [])
            if not messages:
                return HookResult(success=True, data={"context_added": False, "reason": "No messages"})
            
            # Check if we have conversation history or user preferences
            has_context = bool(user_data or session_id)
            
            if has_context:
                # In a real implementation, this would fetch conversation history
                # and user preferences from database
                context_info = {
                    "session_id": session_id,
                    "user_preferences": user_data.get("preferences", {}),
                    "conversation_history_available": bool(session_id)
                }
                
                logger.info("Context awareness applied", **context_info)
                
                return HookResult(
                    success=True,
                    data={
                        "context_added": True,
                        "context_info": context_info,
                        "request_data": request_data  # Could be modified to include context
                    }
                )
            
            return HookResult(success=True, data={"context_added": False, "reason": "No context available"})
            
        except Exception as e:
            logger.error("Error in context aware hook", error=str(e))
            return HookResult(success=False, error=str(e))