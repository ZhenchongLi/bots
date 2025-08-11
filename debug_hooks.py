#!/usr/bin/env python3
"""
Debug script to check registered hooks
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.hooks import hook_manager, HookType

def main():
    print("=== Debugging Hook Manager ===")
    
    # List all hooks
    all_hooks = hook_manager.list_hooks()
    print(f"\nTotal registered hooks: {len(all_hooks)}")
    
    for hook in all_hooks:
        print(f"  - {hook.name} ({hook.hook_type.value}) - Priority: {hook.priority.value} - Enabled: {hook.enabled}")
    
    # Check postprocess hooks specifically
    postprocess_hooks = hook_manager.list_hooks(HookType.POSTPROCESS)
    print(f"\nPostprocess hooks: {len(postprocess_hooks)}")
    
    for hook in postprocess_hooks:
        print(f"  - {hook.name} - Enabled: {hook.enabled}")
        print(f"    Class: {hook.__class__.__name__}")
        print(f"    Priority: {hook.priority}")
        print()

if __name__ == "__main__":
    main()