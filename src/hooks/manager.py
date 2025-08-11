"""
Hook manager for registering and executing hooks.
"""
from typing import Dict, List, Any, Optional, Type
import structlog
from .base import BaseHook, HookType, HookResult, HookContext

logger = structlog.get_logger()


class HookManager:
    """Manages registration and execution of hooks."""
    
    def __init__(self):
        self._hooks: Dict[HookType, List[BaseHook]] = {
            hook_type: [] for hook_type in HookType
        }
        self._hook_registry: Dict[str, BaseHook] = {}
    
    def register_hook(self, hook: BaseHook) -> None:
        """Register a hook with the manager."""
        if hook.name in self._hook_registry:
            logger.warning(
                "Hook with name already exists, replacing",
                hook_name=hook.name,
                hook_type=hook.hook_type
            )
        
        # Remove existing hook with same name if it exists
        self.unregister_hook(hook.name)
        
        # Add to registry
        self._hook_registry[hook.name] = hook
        
        # Add to type-specific list and sort by priority (highest first)
        self._hooks[hook.hook_type].append(hook)
        self._hooks[hook.hook_type].sort(key=lambda h: h.priority.value, reverse=True)
        
        logger.info(
            "Hook registered successfully",
            hook_name=hook.name,
            hook_type=hook.hook_type,
            priority=hook.priority
        )
    
    def unregister_hook(self, hook_name: str) -> bool:
        """Unregister a hook by name."""
        if hook_name not in self._hook_registry:
            return False
        
        hook = self._hook_registry[hook_name]
        
        # Remove from type-specific list
        if hook in self._hooks[hook.hook_type]:
            self._hooks[hook.hook_type].remove(hook)
        
        # Remove from registry
        del self._hook_registry[hook_name]
        
        logger.info("Hook unregistered successfully", hook_name=hook_name)
        return True
    
    def get_hook(self, hook_name: str) -> Optional[BaseHook]:
        """Get a hook by name."""
        return self._hook_registry.get(hook_name)
    
    def list_hooks(self, hook_type: Optional[HookType] = None) -> List[BaseHook]:
        """List all hooks or hooks of a specific type."""
        if hook_type:
            return self._hooks[hook_type].copy()
        
        all_hooks = []
        for hooks in self._hooks.values():
            all_hooks.extend(hooks)
        return all_hooks
    
    async def execute_hooks(
        self,
        hook_type: HookType,
        context: HookContext,
        **kwargs
    ) -> List[HookResult]:
        """Execute all hooks of a specific type."""
        hooks = self._hooks[hook_type]
        results = []
        
        logger.info(
            "Executing hooks",
            hook_type=hook_type,
            hook_count=len(hooks),
            session_id=context.session_id
        )
        
        for hook in hooks:
            context_dict = context.to_dict()
            is_applicable = hook.is_applicable(context_dict)
            
            logger.debug(
                "Checking hook applicability",
                hook_name=hook.name,
                hook_type=hook_type,
                is_applicable=is_applicable,
                hook_enabled=hook.enabled
            )
            
            if not is_applicable:
                logger.debug(
                    "Skipping hook - not applicable",
                    hook_name=hook.name,
                    hook_type=hook_type
                )
                continue
            
            try:
                logger.debug(
                    "Executing hook",
                    hook_name=hook.name,
                    hook_type=hook_type,
                    priority=hook.priority
                )
                
                result = await hook.execute(context.to_dict(), **kwargs)
                results.append(result)
                
                if result.success:
                    logger.debug(
                        "Hook executed successfully",
                        hook_name=hook.name,
                        has_data=bool(result.data)
                    )
                    
                    # Update context with hook result data
                    if result.data:
                        context.metadata[f"{hook.name}_result"] = result.data
                else:
                    logger.error(
                        "Hook execution failed",
                        hook_name=hook.name,
                        error=result.error
                    )
                
                # If hook requests to skip remaining hooks
                if result.skip_remaining:
                    logger.info(
                        "Hook requested to skip remaining hooks",
                        hook_name=hook.name
                    )
                    break
                    
            except Exception as e:
                logger.error(
                    "Hook execution raised exception",
                    hook_name=hook.name,
                    hook_type=hook_type,
                    error=str(e)
                )
                results.append(HookResult(success=False, error=str(e)))
        
        logger.info(
            "Hook execution completed",
            hook_type=hook_type,
            total_hooks=len(hooks),
            executed_hooks=len(results),
            successful_hooks=len([r for r in results if r.success])
        )
        
        return results
    
    def enable_hook(self, hook_name: str) -> bool:
        """Enable a hook by name."""
        hook = self.get_hook(hook_name)
        if hook:
            hook.enabled = True
            logger.info("Hook enabled", hook_name=hook_name)
            return True
        return False
    
    def disable_hook(self, hook_name: str) -> bool:
        """Disable a hook by name."""
        hook = self.get_hook(hook_name)
        if hook:
            hook.enabled = False
            logger.info("Hook disabled", hook_name=hook_name)
            return True
        return False
    
    def get_hooks_status(self) -> Dict[str, Any]:
        """Get status of all registered hooks."""
        status = {}
        for hook_type in HookType:
            hooks = self._hooks[hook_type]
            status[hook_type.value] = [
                {
                    "name": hook.name,
                    "enabled": hook.enabled,
                    "priority": hook.priority.value,
                    "class": hook.__class__.__name__
                }
                for hook in hooks
            ]
        return status


# Global hook manager instance
hook_manager = HookManager()