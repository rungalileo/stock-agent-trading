from typing import TypedDict, Annotated, Any
from interfaces import (
    UserProfile, 
    InvestmentGuideV1, 
    ResearchBundleV1, 
    TradePlanV1, 
    ResearchSpecV1
)
from langgraph.graph.message import add_messages

class State(TypedDict):
    id: str
    messages: Annotated[list, add_messages]
    intent: None
    profile: UserProfile | None
    universe: None
    investment_guide: InvestmentGuideV1 | None
    spec: ResearchSpecV1 | None
    research: ResearchBundleV1 | None
    research_summary: str | None
    plan: TradePlanV1 | None
    galileo_logger: Any | None  # GalileoLogger instance
