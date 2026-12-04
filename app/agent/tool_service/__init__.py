"""World tools: registry, gates and the budget-keeping wrapper."""

from app.agent.tool_service.service import ToolManager

__all__ = ["ToolManager", "get_tool_manager"]

_manager = ToolManager()


def get_tool_manager() -> ToolManager:
    return _manager
