"""Agent 状态图：agent 节点与 tools 节点循环，带步数上限。"""

from typing import TypedDict

from langchain.tools import BaseTool

from app.agent.tools import TOOLS

MAX_STEPS = 12
LLM_TIMEOUT = 60

TOOL_MAP = dict[str, BaseTool] = {tool.name: tool for tool in TOOLS}


class AgentState(TypedDict):
    """状态图的共享状态"""
