"""
Configuration system for hooks.
"""
from typing import Dict, List, Any, Optional
from pydantic import BaseModel, Field
from enum import Enum
import structlog

logger = structlog.get_logger()


class HookConfigType(str, Enum):
    """Types of hook configurations."""
    BUILTIN = "builtin"
    CUSTOM = "custom"
    PYTHON = "python"
    SCRIPT = "script"


class HookConfig(BaseModel):
    """Configuration for a single hook."""
    name: str
    type: HookConfigType
    hook_type: str  # prepare, preprocess, etc.
    priority: int = 50
    enabled: bool = True
    
    # Configuration specific to hook type
    config: Dict[str, Any] = Field(default_factory=dict)
    
    # For Python hooks
    module: Optional[str] = None
    class_name: Optional[str] = None
    
    # For script hooks
    script_path: Optional[str] = None
    script_args: Optional[List[str]] = None
    
    # Conditions for when this hook should run
    conditions: Dict[str, Any] = Field(default_factory=dict)


class HooksConfig(BaseModel):
    """Overall hooks configuration."""
    enabled: bool = True
    hooks: List[HookConfig] = Field(default_factory=list)
    
    # Global hook settings
    timeout: int = 30  # seconds
    max_concurrent: int = 5
    fail_on_error: bool = False
    
    # Built-in hook configurations
    prepare_hooks: Dict[str, Any] = Field(default_factory=dict)
    preprocess_hooks: Dict[str, Any] = Field(default_factory=dict)


def load_hooks_config() -> HooksConfig:
    """Load hooks configuration from settings or defaults."""
    # For now, return default configuration
    # In the future, this could load from environment variables or config files
    
    default_config = HooksConfig(
        enabled=True,
        hooks=[
            # Example prepare hook for data preparation
            HookConfig(
                name="prompt_enhancer",
                type=HookConfigType.BUILTIN,
                hook_type="prepare",
                priority=75,
                enabled=True,
                config={
                    "enhancement_rules": [
                        "Add context about the user's request",
                        "Enhance prompts with relevant information",
                        "Format prompts for better LLM understanding"
                    ]
                }
            ),
            # Example preprocess hook for request modification
            HookConfig(
                name="request_preprocessor",
                type=HookConfigType.BUILTIN,
                hook_type="preprocess",
                priority=80,
                enabled=True,
                config={
                    "rules": [
                        "Validate request parameters",
                        "Apply rate limiting",
                        "Add metadata to requests"
                    ]
                }
            )
        ],
        prepare_hooks={
            "prompt_enhancer": {
                "enabled": True,
                "enhancement_templates": {
                    "default": "Based on the user's request: {user_prompt}\\n\\nPlease provide a comprehensive response.",
                    "code": "User is asking for code help: {user_prompt}\\n\\nProvide code examples and explanations.",
                    "analysis": "User needs analysis: {user_prompt}\\n\\nProvide detailed analysis and insights."
                }
            }
        },
        preprocess_hooks={
            "request_preprocessor": {
                "enabled": True,
                "max_tokens_adjustment": True,
                "temperature_adjustment": True,
                "add_system_messages": True
            }
        }
    )
    
    logger.info("Hooks configuration loaded", hooks_count=len(default_config.hooks))
    return default_config


# Global hooks configuration instance
hooks_config = load_hooks_config()