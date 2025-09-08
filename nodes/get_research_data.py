from __future__ import annotations
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode
from langchain_core.tools import tool


@tool
def get_research_info():
    return {
        "research": "research"
    }

def get_research_info_tool_node():
    node = ToolNode([get_research_info])
    return node