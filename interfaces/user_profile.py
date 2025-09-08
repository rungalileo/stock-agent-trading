from __future__ import annotations
from pydantic import BaseModel
from typing import Dict, Any, Optional
from enum import Enum
from interfaces.stocks import Brokerage, AccountType, OptionsCapabilities

class UserProfile(BaseModel): #output contract from personal info agent
    profile: str
    investment_goal: str
    risk: RiskPolicy     # caps, max_daily_risk_bps, stops, leverage
    blacklist: list[str]
    portfolio: list[PortfolioSnapshot]
    preferences: dict[str, Any] | None       # horizon, sectors, etc.

class RiskTolerance(Enum):
    LOW = "LOW"
    MED = "MED"
    HI = "HI"

class RiskPolicy(BaseModel):
    tolerance: RiskTolerance
    description: str
    params: dict # caps, max daily risk bps, stops, leverage (specific non specified but possible)

class StockPosition(BaseModel): 
    ticker: str
    full_name: str
    shares: float 
    average_cost: float | None

class PortfolioSnapshot(BaseModel):
    brokerage: Brokerage
    # cash: float
    positions: list[StockPosition]
    strategy_config: StrategyConfig
    total: float | None

class StrategyConfig(BaseModel):
    account_type: AccountType
    margin_enabled: bool = False
    paper_trading: bool = True

    # Keep broker's raw level for provenance/debug, but don't route on it.
    broker_level_label: Optional[str] = None   # e.g., "Schwab L2" / "Fidelity Level 3"
    options: OptionsCapabilities = OptionsCapabilities()
    #add shorting later?
 
# State = {
#   "run_id": str,                                  # set once at START
#   "messages": list[Message],                      # add_messages reducer; only agent nodes touch this
#   "research_spec": ResearchSpecV1 | None,         # what to fetch (symbols, windows, sources)
#   "research": ResearchBundleV1 | None,            # fetched market/news/events data
#   "profile": UserProfileV1 | None,                # risk limits, blacklist, portfolio snapshot
#   "plan": TradePlanV1 | None,                     # proposed trade plan (typed)
#   "risk": RiskResultV1 | None,                    # pass/fail + normalized plan + violations
#   "approval": ApprovalDecisionV1 | None,          # human gate result
#   "execution": ExecutionReportV1 | None,          # orders/fills/rejections/alerts
#   "positions": PositionsSnapshotV1 | None,        # post-trade portfolio snapshot
#   "outcome": OutcomeLogV1 | None,                 # ex-post labels for analytics/evals
#   # optional helpers
#   "trace": {"trace_id": str, "span_ids": dict} | None,
#   "errors": list[ErrorEvent] | None,
# }

# class ResearchSpecV1(BaseModel):
#     symbols: list[str]
#     sources: list[Literal["prices","news","events","technicals"]]
#     window: str         # "30d" | "1y"
#     interval: str | None  # "1d" | "1h" etc.

# class ResearchBundleV1(BaseModel):
#     asof: datetime
#     prices: dict[str, list[OHLCV]]
#     technicals: dict[str, dict[str, float]]  # e.g., rsi, sma
#     news: list[NewsItem]
#     events: list[CorpEvent]

# class UserProfileV1(BaseModel):
#     risk: RiskPolicy     # caps, max_daily_risk_bps, stops, leverage
#     blacklist: list[str]
#     portfolio: PortfolioSnapshot
#     preferences: dict[str, Any] | None       # horizon, sectors, etc.

# class TradePlanV1(BaseModel):
#     plan_id: str
#     timestamp: datetime
#     universe: list[str]
#     rationale: str
#     constraints_considered: list[str]
#     orders: list[OrderSpec]                   # size as % equity, stops/targets, tif
#     horizon: Literal["hours","days","weeks"]
#     confidence: float
#     review_required: bool

# class RiskResultV1(BaseModel):
#     status: Literal["ok","violations"]
#     normalized_plan: TradePlanV1 | None       # sizes/limits adjusted to policy
#     violations: list[Violation]               # codes + details

# class ApprovalDecisionV1(BaseModel):
#     plan_id: str
#     approved: bool
#     actor: str | None
#     channel: Literal["slack","web","cli"]
#     ts: datetime
#     reason: str | None

# class ExecutionReportV1(BaseModel):
#     plan_id: str
#     status: Literal["REJECTED","CANCELLED","PARTIALLY_FILLED","FILLED","SUBMITTED","ERROR"]
#     client_order_ids: list[str]
#     fills: list[Fill]
#     rejections: list[Reject]
#     alerts: list[str]
#     next_check_at: datetime | None

# class PositionsSnapshotV1(BaseModel):
#     ts: datetime
#     cash: float
#     positions: list[Position]

# class OutcomeLogV1(BaseModel):
#     plan_id: str
#     realized_pnl: float
#     duration_sec: int
#     hit_stop: bool
#     hit_target: bool
#     max_drawdown_bps: int