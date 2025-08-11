"""
Hooks system for the OpenAI API proxy.

This module provides a flexible hooks system that allows for:
- Prepare hooks: Data preparation based on user prompts
- Preprocess hooks: Request preprocessing before sending to LLMs
- Postprocess hooks: Response processing after receiving from LLMs
- Cleanup hooks: Cleanup operations after request completion
"""

from .base import (
    BaseHook,
    HookContext,
    HookPriority,
    HookResult,
    HookType,
    PostprocessHook,
    PrepareHook,
    PreprocessHook,
)
from .builtin import (
    ContextAwareHook,
    OfficeAIPostprocessHook,
    OfficeAIPrefixHook,
    PromptEnhancerHook,
    RequestPreprocessorHook,
)
from .config import HookConfig, HooksConfig, hooks_config
from .manager import hook_manager

__all__ = [
    "BaseHook",
    "PrepareHook",
    "PreprocessHook",
    "PostprocessHook",
    "HookType",
    "HookPriority",
    "HookResult",
    "HookContext",
    "hook_manager",
    "hooks_config",
    "HookConfig",
    "HooksConfig",
    "PromptEnhancerHook",
    "RequestPreprocessorHook",
    "ContextAwareHook",
    "OfficeAIPrefixHook",
    "OfficeAIPostprocessHook",
]


def initialize_hooks():
    """Initialize and register built-in hooks."""
    from .builtin import (
        ContextAwareHook,
        OfficeAIPostprocessHook,
        OfficeAIPrefixHook,
        PromptEnhancerHook,
        RequestPreprocessorHook,
    )

    # Register built-in hooks
    hook_manager.register_hook(OfficeAIPrefixHook())
    hook_manager.register_hook(PromptEnhancerHook())
    hook_manager.register_hook(RequestPreprocessorHook())
    hook_manager.register_hook(ContextAwareHook())
    hook_manager.register_hook(OfficeAIPostprocessHook())


# Initialize hooks when module is imported
initialize_hooks()
