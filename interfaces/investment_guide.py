from pydantic import BaseModel
from typing import Dict, Any, Literal
from enum import Enum

class InvestmentGuideV1(BaseModel):
    summary: str                    # 2–4 sentences
    key_rules: list[str]