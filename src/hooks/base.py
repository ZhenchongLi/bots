"""
Base classes and interfaces for the hooks system.
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from enum import Enum
import structlog

logger = structlog.get_logger()


class HookType(str, Enum):
    """Types of hooks supported by the system."""
    PREPARE = "prepare"
    PREPROCESS = "preprocess"
    POSTPROCESS = "postprocess"
    CLEANUP = "cleanup"


class HookPriority(int, Enum):
    """Hook execution priority levels."""
    HIGHEST = 100
    HIGH = 75
    MEDIUM = 50
    LOW = 25
    LOWEST = 0


class HookResult:
    """Result of hook execution."""
    
    def __init__(
        self,
        success: bool = True,
        data: Optional[Dict[str, Any]] = None,
        error: Optional[str] = None,
        skip_remaining: bool = False
    ):
        self.success = success
        self.data = data or {}
        self.error = error
        self.skip_remaining = skip_remaining


class BaseHook(ABC):
    """Base class for all hooks."""
    
    def __init__(
        self,
        name: str,
        hook_type: HookType,
        priority: HookPriority = HookPriority.MEDIUM,
        enabled: bool = True
    ):
        self.name = name
        self.hook_type = hook_type
        self.priority = priority
        self.enabled = enabled
    
    @abstractmethod
    async def execute(
        self,
        context: Dict[str, Any],
        **kwargs
    ) -> HookResult:
        """Execute the hook with given context."""
        pass
    
    def is_applicable(self, context: Dict[str, Any]) -> bool:
        """Check if this hook should be executed for the given context."""
        return self.enabled
    
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(name='{self.name}', type='{self.hook_type}', priority={self.priority})"


class PrepareHook(BaseHook):
    """Base class for data preparation hooks."""
    
    def __init__(
        self,
        name: str,
        priority: HookPriority = HookPriority.MEDIUM,
        enabled: bool = True
    ):
        super().__init__(name, HookType.PREPARE, priority, enabled)


class PreprocessHook(BaseHook):
    """Base class for request preprocessing hooks."""
    
    def __init__(
        self,
        name: str,
        priority: HookPriority = HookPriority.MEDIUM,
        enabled: bool = True
    ):
        super().__init__(name, HookType.PREPROCESS, priority, enabled)


class PostprocessHook(BaseHook):
    """Base class for response postprocessing hooks."""
    
    def __init__(
        self,
        name: str,
        priority: HookPriority = HookPriority.MEDIUM,
        enabled: bool = True
    ):
        super().__init__(name, HookType.POSTPROCESS, priority, enabled)


class HookContext:
    """Context object passed to hooks containing request data and metadata."""
    
    def __init__(
        self,
        request_data: Dict[str, Any],
        user_data: Optional[Dict[str, Any]] = None,
        session_id: Optional[str] = None,
        user_identifier: Optional[str] = None,
        model_config: Optional[Dict[str, Any]] = None
    ):
        self.request_data = request_data
        self.user_data = user_data or {}
        self.session_id = session_id
        self.user_identifier = user_identifier
        self.model_config = model_config or {}
        self.metadata = {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert context to dictionary for hook processing."""
        return {
            "request_data": self.request_data,
            "user_data": self.user_data,
            "session_id": self.session_id,
            "user_identifier": self.user_identifier,
            "model_config": self.model_config,
            "metadata": self.metadata
        }