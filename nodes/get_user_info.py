from __future__ import annotations
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langchain_core.messages import AIMessage
from langchain_core.tools import tool

from interfaces.user_profile import RiskTolerance, Brokerage


# {
#     "name": 
#     "dob": 
#     "age": 
#     "investment goal:
#     "risk": {
#         "tolerance": 
#         "description":
#     }
#     "brokerages": "" #rh #fidelity
# }

# class UserProfile(BaseModel): #output contract from personal info agent
#     investment_goal: str
#     risk: RiskPolicy     # caps, max_daily_risk_bps, stops, leverage
#     blacklist: list[str]
#     portfolio: list[PortfolioSnapshot]
#     preferences: dict[str, Any] | None    
#user info to pull

#name
#dob
#age

@tool
def get_user_info():
    return {
        "name": "Mason",
        "dob": "March 28th, 1996",
        "age": 29,
        "investment_goal": "5m net worth in 20 years",
        "risk": {
            "tolerance": RiskTolerance.MED,
            "description": "moderate risk ok, playing options with smaller amounts of money is fine willing to make some risky bets"
        },
        "brokerages": [Brokerage.FIDELITY, Brokerage.ROBINHOOD]
    }
    #load a local file storing this info

def get_user_info_tool_node():
    node = ToolNode([get_user_info])
    return node