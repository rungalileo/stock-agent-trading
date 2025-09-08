from pydantic import BaseModel
from datetime import datetime
from typing import Any

class ResearchBundleV1(BaseModel):
    asof: datetime
    prices: dict[str, Any]
    indicators: dict[str, dict[str, float]]
    news: dict[str, Any]            # {GLOBAL/SECTOR/SYMBOL: ...}
    # events: dict[str, list[CorpEvent]]
    events: dict[str, Any]