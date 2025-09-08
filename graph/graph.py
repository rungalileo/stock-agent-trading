from __future__ import annotations
from typing import Annotated
from typing_extensions import TypedDict

from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from pydantic_ai import Agent
from interfaces import (
    UserProfile, 
    InvestmentGuideV1, 
    ResearchSpecV1,
    ResearchBundleV1,
    TradePlanV1,
    State
)
from nodes.investment_guide import investment_guide_node
from nodes.research_agent import research_agent_node
from nodes.research_spec import research_spec_builder_node
from nodes.user_profile import user_profile_node
from nodes.trade_formulation import trade_formulation_node

# def stream_graph_updates(user_input: str):
#     for event in graph.astream({"messages": [{"role": "user", "content": user_input}]}):
#         for value in event.values():
#             print("Assistant:", value["messages"][-1].content)




def configure_graph():
    graph_builder = StateGraph(State)

    # set up individual top level nodes
    graph_builder.add_node("user_profile_node", user_profile_node)
    graph_builder.add_node("investment_guide_node", investment_guide_node)
    graph_builder.add_node("research_spec_node", research_spec_builder_node)
    graph_builder.add_node("research_agent_node", research_agent_node)
    graph_builder.add_node("trade_formulation_agent_node", trade_formulation_node)

    # set up edges
    graph_builder.add_edge(START, "user_profile_node")
    graph_builder.add_edge("user_profile_node", "investment_guide_node")
    graph_builder.add_edge("investment_guide_node", "research_spec_node")
    graph_builder.add_edge("research_spec_node", "research_agent_node")
    graph_builder.add_edge("research_agent_node", "trade_formulation_agent_node")
    graph_builder.add_edge("trade_formulation_agent_node", END)


    # The first argument is the unique node name
    # The second argument is the function or object that will be called whenever
    # the node is used.

    graph = graph_builder.compile()
    return graph