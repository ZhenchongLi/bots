#!/bin/bash

# Simple script to run hooks-related tests

echo "🪝 Running Hooks System Tests..."
echo "=================================="

# Set test environment
export TESTING=true
export LOG_LEVEL=warning

# Run hooks tests
echo "📋 Running basic hooks tests..."
uv run pytest tests/test_hooks.py -v

echo ""
echo "🔧 Running hooks configuration tests..."
uv run pytest tests/test_hooks_config.py -v

echo ""
echo "⚡ Running hooks performance tests..."
uv run pytest tests/test_hooks_performance.py -v

echo ""
echo "🚀 Running extended hooks tests..."
uv run pytest tests/test_hooks_extended.py -v

echo ""
echo "🎯 Running hooks demo..."
uv run python examples/hooks_demo.py

echo ""
echo "✅ All hooks tests completed!"