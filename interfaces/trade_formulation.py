from pydantic import BaseModel
from datetime import datetime
from typing import Literal, Any

class TradePlanV1(BaseModel):
    plan_id: str
    timestamp: datetime
    universe: list[str]
    rationale: str
    # orders: list[OrderSpec]
    orders: list[Any]
    horizon: Literal["hours","days","weeks"]
    confidence: float
    review_required: bool