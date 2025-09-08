from __future__ import annotations
from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field, ConfigDict


class Brokerage(str, Enum):
    FIDELITY = "fidelity"
    SCHWAB = "schwab"
    ETRADE = "etrade"
    ROBINHOOD = "robinhood"
    OTHER = "other"

class AccountType(str, Enum):
    TAXABLE = "taxable"
    IRA = "ira"
    ROTH_IRA = "roth_ira"

class OptionsCapabilities(BaseModel):
    """Broker-agnostic rights toggles."""
    model_config = ConfigDict(extra="forbid")
    # covered & long
    covered_calls: bool = False
    covered_puts: bool = False
    long_calls_puts: bool = False            # buy calls/puts
    cash_secured_puts: bool = False

    # spreads & multi-leg (require margin @ many brokers)
    vertical_spreads: bool = False
    calendar_spreads: bool = False
    diagonal_spreads: bool = False
    iron_condors: bool = False
    butterflies: bool = False

    # highest risk
    naked_calls: bool = False
    naked_puts: bool = False