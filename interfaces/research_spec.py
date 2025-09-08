from __future__ import annotations
from pydantic import BaseModel, Field, ConfigDict, field_validator
from typing import Dict, Any
from enum import Enum
from typing import Literal, Union, Annotated, List, Optional

# ---- enums & small value types ------------------------------------------------

class Scope(str, Enum):
    GLOBAL = "GLOBAL"
    SECTOR = "SECTOR"
    SYMBOL = "SYMBOL"

class Interval(str, Enum):
    d1 = "1d"
    h1 = "1h"
    m30 = "30m"
    m5 = "5m"

class Indicator(str, Enum):
    RSI = "rsi"
    SMA50 = "sma50"
    SMA200 = "sma200"
    MACD = "macd"
    ATR = "atr"

class EventKind(str, Enum):
    EARNINGS = "earnings"
    DIVIDEND = "dividends"
    SPLIT = "splits"

class Topic(str, Enum):
    RATES = "rates"
    INFLATION = "inflation"
    EMPLOYMENT = "employment"
    GEOPOLITICS = "geopolitics"
    FOMC = "fomc"
    YIELDS = "yields"

# op interfaces

class OpBase(BaseModel):
    scope: Scope
    request_id: Optional[str]

#pricesop
#indicatorsop
#newsop
#eventsop
#macroop (supports global scope only)
#fundamentelsop
#sentimentop


class PricesOp(OpBase):
    cap: Literal["prices_ohlcv"]
    window: str = Field(..., description="Lookback window (e.g., '90d', '1y').")
    interval: Interval = Interval.d1
    adjusted: bool = True

    @field_validator("scope")
    @classmethod
    def prices_scope(cls, v: Scope) -> Scope:
        if v not in (Scope.SYMBOL,):
            raise ValueError("prices_ohlcv supports only scope=SYMBOL")
        return v


class IndicatorsOp(OpBase):
    cap: Literal["indicators"]
    # compute from already-fetched prices; no extra API cost if you cache prices
    indicators: List[Indicator] = [Indicator.RSI, Indicator.SMA50, Indicator.SMA200]

    @field_validator("scope")
    @classmethod
    def indicators_scope(cls, v: Scope) -> Scope:
        if v not in (Scope.SYMBOL,):
            raise ValueError("indicators supports only scope=SYMBOL")
        return v


class NewsOp(OpBase):
    cap: Literal["news"]
    lookback: str = "7d"
    limit: int = 50
    topics: Optional[List[Topic]] = None  # used for GLOBAL/SECTOR filtering

    @field_validator("scope")
    @classmethod
    def news_scope(cls, v: Scope) -> Scope:
        # news supports all scopes; SYMBOL/SECTOR/GLOBAL
        return v


class EventsOp(OpBase):
    cap: Literal["events"]
    kinds: List[EventKind] = [EventKind.EARNINGS]
    lookback: str = "60d"

    @field_validator("scope")
    @classmethod
    def events_scope(cls, v: Scope) -> Scope:
        if v not in (Scope.SYMBOL,):
            raise ValueError("events supports only scope=SYMBOL")
        return v


class MacroOp(OpBase):
    cap: Literal["macro"]
    topics: List[Topic] = [Topic.RATES, Topic.INFLATION, Topic.FOMC]
    lookback: str = "14d"

    @field_validator("scope")
    @classmethod
    def macro_scope(cls, v: Scope) -> Scope:
        if v != Scope.GLOBAL:
            raise ValueError("macro supports only scope=GLOBAL")
        return v


class FundamentalsOp(OpBase):
    cap: Literal["fundamentals"]
    fields: List[str] = Field(
        default_factory=lambda: ["market_cap", "pe_ttm", "revenue_growth_yoy"]
    )

    @field_validator("scope")
    @classmethod
    def fundamentals_scope(cls, v: Scope) -> Scope:
        if v not in (Scope.SYMBOL,):
            raise ValueError("fundamentals supports only scope=SYMBOL")
        return v


class SentimentOp(OpBase):
    cap: Literal["sentiment"]
    source: Literal["news", "social"] = "news"
    lookback: str = "7d"

    @field_validator("scope")
    @classmethod
    def sentiment_scope(cls, v: Scope) -> Scope:
        # symbol/sector/global all make sense depending on provider
        return v



# research spec interface

ResearchOp = Annotated[
    Union[
        PricesOp,
        IndicatorsOp,
        NewsOp,
        EventsOp,
        MacroOp,
        FundamentalsOp,
        SentimentOp,
    ],
    Field(discriminator="cap"),
]



# {
#   "symbols": ["NVDA","SPY","QQQ"],
#   "ops": [
#     {"cap":"prices_ohlcv","scope":"SYMBOL","params":{"window":"90d","interval":"1d"}},
#     {"cap":"indicators","scope":"SYMBOL","params":{"indicators":["rsi","sma50","sma200"]}},
#     {"cap":"news","scope":"SYMBOL","params":{"lookback":"7d","limit":50}},
#     {"cap":"news","scope":"GLOBAL","params":{"topics":["rates","inflation"],"lookback":"14d","limit":100}},
#     {"cap":"events","scope":"SYMBOL","params":{"kinds":["earnings"],"lookback":"60d"}}
#   ]
# }

class ResearchSpecV1(BaseModel):
    symbols: list[str]
    ops: list[ResearchOp] 