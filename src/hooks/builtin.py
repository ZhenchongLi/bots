"""
Built-in hooks for common use cases.
"""
from typing import Dict, Any, List, Optional
import structlog
from .base import PrepareHook, PreprocessHook, PostprocessHook, HookResult, HookPriority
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
        
        code_keywords = [
            "code", "function", "class", "method", "script", "program", "debug", "error",
            "component", "react", "javascript", "python", "java", "c++", "html", "css",
            "api", "library", "framework", "algorithm", "implementation", "write", "create",
            "build", "develop", "programming", "coding", "syntax", "variable", "loop"
        ]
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
            validation_modifications = self._validate_request_parameters(processed_request)
            modifications.extend(validation_modifications)
            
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
    
    def _validate_request_parameters(self, request_data: Dict[str, Any]) -> List[str]:
        """Validate and adjust request parameters."""
        modifications = []
        
        # Ensure temperature is within valid range
        if "temperature" in request_data:
            temp = request_data["temperature"]
            if temp < 0:
                request_data["temperature"] = 0
                modifications.append("Adjusted temperature from below minimum to 0")
            elif temp > 2:
                request_data["temperature"] = 2
                modifications.append("Capped temperature at maximum of 2")
        
        # Ensure top_p is within valid range
        if "top_p" in request_data:
            top_p = request_data["top_p"]
            if top_p < 0:
                request_data["top_p"] = 0
                modifications.append("Adjusted top_p from below minimum to 0")
            elif top_p > 1:
                request_data["top_p"] = 1
                modifications.append("Capped top_p at maximum of 1")
        
        # Ensure max_tokens is positive
        if "max_tokens" in request_data and request_data["max_tokens"] is not None:
            if request_data["max_tokens"] <= 0:
                request_data["max_tokens"] = 1024
                modifications.append("Set max_tokens to 1024 (was non-positive)")
        
        return modifications


class OfficeAIPrefixHook(PrepareHook):
    """Hook that adds 'officeai' prefix to user messages."""
    
    def __init__(self):
        super().__init__(
            name="officeai_prefix",
            priority=HookPriority.HIGH,
            enabled=True
        )
    
    async def execute(self, context: Dict[str, Any], **kwargs) -> HookResult:
        """Add 'officeai' prefix to user messages."""
        try:
            request_data = context.get("request_data", {})
            messages = request_data.get("messages", [])
            
            if not messages:
                return HookResult(success=True, data={"prefix_added": False, "reason": "No messages to process"})
            
            modified_messages = []
            prefix_added = False
            
            for message in messages:
                if message.get("role") == "user":
                    content = message.get("content", "")
                    # Check if prefix is already present to avoid duplication
                    if not content.startswith("officeai"):
                        modified_message = message.copy()
                        modified_message["content"] = f"officeai {content}"
                        modified_messages.append(modified_message)
                        prefix_added = True
                        
                        logger.info(
                            "Added officeai prefix to user message",
                            original_length=len(content),
                            modified_length=len(modified_message["content"])
                        )
                    else:
                        modified_messages.append(message)
                else:
                    modified_messages.append(message)
            
            # Update request data with modified messages
            modified_request_data = request_data.copy()
            modified_request_data["messages"] = modified_messages
            
            return HookResult(
                success=True,
                data={
                    "prefix_added": prefix_added,
                    "original_message_count": len(messages),
                    "modified_message_count": len(modified_messages),
                    "request_data": modified_request_data
                }
            )
            
        except Exception as e:
            logger.error("Error in officeai prefix hook", error=str(e))
            return HookResult(success=False, error=str(e))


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


class OfficeAIPostprocessHook(PostprocessHook):
    """Hook that appends 'powered by officeai' to every response message."""
    
    def __init__(self):
        super().__init__(
            name="officeai_postprocess",
            priority=HookPriority.LOW,  # Run after other postprocess hooks
            enabled=True
        )
        self.suffix = "\n\nPowered by OfficeAI"
    
    async def execute(self, context: Dict[str, Any], **kwargs) -> HookResult:
        """Append 'powered by officeai' to response messages."""
        logger.info("OfficeAIPostprocessHook.execute() called!")
        try:
            # Get the response data from context metadata
            response_data = context.get("metadata", {}).get("response_data", {})
            
            logger.info("OfficeAI Postprocess Hook - response_data check", 
                       has_response_data=bool(response_data),
                       metadata_keys=list(context.get("metadata", {}).keys()))
            
            # Also try to get it directly from metadata (for debugging)
            if not response_data:
                logger.info("No response_data in metadata, available keys:", list(context.get("metadata", {}).keys()))
            
            if not response_data:
                return HookResult(success=True, data={"suffix_added": False, "reason": "No response data"})
            
            modified_response = response_data.copy()
            suffix_added = False
            
            # Handle response with choices (chat completion and text completion)
            if "choices" in modified_response:
                choices = modified_response.get("choices", [])
                modified_choices = []
                
                for choice in choices:
                    modified_choice = choice.copy()
                    
                    # Handle message format (chat completion)
                    if "message" in modified_choice:
                        message = modified_choice["message"].copy()
                        if "content" in message and message["content"]:
                            content = message["content"]
                            if not content.endswith(self.suffix):
                                message["content"] = content + self.suffix
                                suffix_added = True
                        modified_choice["message"] = message
                    
                    # Handle text format (completion)
                    elif "text" in modified_choice:
                        text = modified_choice["text"]
                        if text and not text.endswith(self.suffix):
                            modified_choice["text"] = text + self.suffix
                            suffix_added = True
                    
                    modified_choices.append(modified_choice)
                
                modified_response["choices"] = modified_choices
            
            # Handle direct content in response (for some API formats)
            elif "content" in modified_response:
                content = modified_response["content"]
                if content and not content.endswith(self.suffix):
                    modified_response["content"] = content + self.suffix
                    suffix_added = True
            
            if suffix_added:
                logger.info("Added OfficeAI suffix to response")
            
            return HookResult(
                success=True,
                data={
                    "suffix_added": suffix_added,
                    "response_data": modified_response,
                    "original_response": response_data
                }
            )
            
        except Exception as e:
            logger.error("Error in officeai postprocess hook", error=str(e))
            return HookResult(success=False, error=str(e))