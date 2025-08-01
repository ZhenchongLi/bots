"""
API endpoints for managing hooks.
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any, List, Optional
import structlog
from src.hooks import hook_manager, HookType
from src.auth.client_auth import verify_api_key

logger = structlog.get_logger()

router = APIRouter(prefix="/v1/hooks")


@router.get("/status")
async def get_hooks_status(key_data: Dict[str, Any] = Depends(verify_api_key)):
    """Get status of all registered hooks."""
    try:
        status = hook_manager.get_hooks_status()
        
        # Add summary information
        total_hooks = sum(len(hooks) for hooks in status.values())
        enabled_hooks = sum(
            len([h for h in hooks if h["enabled"]]) 
            for hooks in status.values()
        )
        
        return {
            "status": "success",
            "summary": {
                "total_hooks": total_hooks,
                "enabled_hooks": enabled_hooks,
                "disabled_hooks": total_hooks - enabled_hooks
            },
            "hooks": status
        }
    except Exception as e:
        logger.error("Error getting hooks status", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/list")
async def list_hooks(
    hook_type: Optional[str] = None,
    key_data: Dict[str, Any] = Depends(verify_api_key)
):
    """List all hooks or hooks of a specific type."""
    try:
        hook_type_enum = None
        if hook_type:
            try:
                hook_type_enum = HookType(hook_type)
            except ValueError:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid hook type: {hook_type}. Valid types: {[t.value for t in HookType]}"
                )
        
        hooks = hook_manager.list_hooks(hook_type_enum)
        
        hooks_data = []
        for hook in hooks:
            hooks_data.append({
                "name": hook.name,
                "type": hook.hook_type.value,
                "priority": hook.priority.value,
                "enabled": hook.enabled,
                "class": hook.__class__.__name__
            })
        
        return {
            "status": "success",
            "hooks": hooks_data,
            "count": len(hooks_data)
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error listing hooks", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/enable/{hook_name}")
async def enable_hook(
    hook_name: str,
    key_data: Dict[str, Any] = Depends(verify_api_key)
):
    """Enable a hook by name."""
    try:
        success = hook_manager.enable_hook(hook_name)
        
        if not success:
            raise HTTPException(
                status_code=404,
                detail=f"Hook '{hook_name}' not found"
            )
        
        logger.info("Hook enabled via API", hook_name=hook_name)
        
        return {
            "status": "success",
            "message": f"Hook '{hook_name}' enabled successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error enabling hook", hook_name=hook_name, error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/disable/{hook_name}")
async def disable_hook(
    hook_name: str,
    key_data: Dict[str, Any] = Depends(verify_api_key)
):
    """Disable a hook by name."""
    try:
        success = hook_manager.disable_hook(hook_name)
        
        if not success:
            raise HTTPException(
                status_code=404,
                detail=f"Hook '{hook_name}' not found"
            )
        
        logger.info("Hook disabled via API", hook_name=hook_name)
        
        return {
            "status": "success",
            "message": f"Hook '{hook_name}' disabled successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error disabling hook", hook_name=hook_name, error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/info/{hook_name}")
async def get_hook_info(
    hook_name: str,
    key_data: Dict[str, Any] = Depends(verify_api_key)
):
    """Get detailed information about a specific hook."""
    try:
        hook = hook_manager.get_hook(hook_name)
        
        if not hook:
            raise HTTPException(
                status_code=404,
                detail=f"Hook '{hook_name}' not found"
            )
        
        return {
            "status": "success",
            "hook": {
                "name": hook.name,
                "type": hook.hook_type.value,
                "priority": hook.priority.value,
                "enabled": hook.enabled,
                "class": hook.__class__.__name__,
                "description": hook.__doc__ or "No description available"
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error getting hook info", hook_name=hook_name, error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/types")
async def get_hook_types(key_data: Dict[str, Any] = Depends(verify_api_key)):
    """Get available hook types."""
    return {
        "status": "success",
        "hook_types": [
            {
                "value": hook_type.value,
                "description": {
                    "prepare": "Data preparation based on user prompts",
                    "preprocess": "Request preprocessing before sending to LLMs",
                    "postprocess": "Response processing after receiving from LLMs",
                    "cleanup": "Cleanup operations after request completion"
                }.get(hook_type.value, "No description available")
            }
            for hook_type in HookType
        ]
    }