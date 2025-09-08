from __future__ import annotations
import os
import uuid
from interfaces import State
from interfaces import (
    UserProfile, 
    RiskPolicy, 
    RiskTolerance, 
    PortfolioSnapshot, 
    StockPosition,
    Brokerage,
    AccountType,
    StrategyConfig,
    OptionsCapabilities
)
from adapters.snaptrade import get_snaptrade_client
from snaptrade_client import SnapTrade
from galileo import GalileoLogger
from nodes.rag_handler import UserProfileRAG

def user_profile_node(state: State):
    """
    profile builder and set in graph state with RAG-enhanced user profile
    """
    # Get logger from state
    logger = state.get("galileo_logger")
    
    if logger:
        try:
            trace = logger.start_trace(
                input="Loading user profile and portfolio data with RAG enhancement",
                name=f"user-profile-{state['id'][:8]}",
                tags=["trading", "user-profile", "snaptrade", "rag"],
                metadata={"node": "user_profile_node", "run_id": state["id"]}
            )
            print(f"Started user profile trace: {state['id'][:8]}")
        except Exception as e:
            print(f"Galileo trace error (continuing): {e}")
            trace = None
    else:
        trace = None
    
    try:
        # Initialize RAG system and get enhanced profile context
        user_id = "thunderpurtz"  # TODO: Make this configurable
        rag_profile_context = get_rag_user_profile(user_id, logger)
        
        # Build user profile with RAG enhancement
        profile = UserProfile(
            profile=rag_profile_context,  # RAG-enhanced profile context
            investment_goal="make me money",
            risk=get_risk_policy(),
            blacklist=[],
            portfolio=get_user_portfolio(),
            preferences=None
        )
        
        # Log the span
        if trace and logger:
            logger.add_workflow_span(
                name="user_profile_node",
                input="Loading user portfolio from SnapTrade/Robinhood API and RAG knowledge base",
                output=f"Profile loaded: {len(profile.portfolio)} accounts, {len(profile.portfolio[0].positions) if profile.portfolio else 0} positions, ${profile.portfolio[0].total if profile.portfolio else 0:,.2f} total, RAG context: {len(rag_profile_context)} chars",
                metadata={
                    "node_type": "data_loading",
                    "data_source": "snaptrade_api_and_rag", 
                    "portfolio_value": str(profile.portfolio[0].total if profile.portfolio else 0),
                    "positions_count": str(len(profile.portfolio[0].positions) if profile.portfolio else 0),
                    "risk_tolerance": profile.risk.tolerance.value,
                    "rag_context_length": str(len(rag_profile_context))
                }
            )
            logger.conclude(output="User profile node completed successfully with RAG enhancement")
            logger.flush()
        
        return {"profile": profile}
        
    except Exception as e:
        if trace and logger:
            logger.conclude(output=f"User profile node failed: {str(e)}")
            logger.flush()
        raise

def get_rag_user_profile(user_id: str, logger=None) -> str:
    """Get RAG-enhanced user profile context."""
    try:
        if logger:
            logger.add_workflow_span(
                name="rag_profile_retrieval",
                input=f"Retrieving RAG context for user: {user_id}",
                output="",  # Will be updated below
                metadata={
                    "user_id": user_id,
                    "rag_system": "faiss_openai"
                }
            )
        
        # Initialize RAG system
        rag_system = UserProfileRAG(knowledge_path="knowledge/files")
        
        # Build/load the index (only builds if not exists)
        rag_system.initialize(force_rebuild=False)
        
        # Get comprehensive profile context
        profile_context = rag_system.get_profile_context(user_id)
        
        if logger:
            # Update the span with output
            logger.add_workflow_span(
                name="rag_profile_retrieval_complete",
                input=f"RAG retrieval completed for user: {user_id}",
                output=f"Retrieved {len(profile_context)} characters of context",
                metadata={
                    "context_length": str(len(profile_context)),
                    "context_preview": profile_context[:200] + "..." if len(profile_context) > 200 else profile_context
                }
            )
        
        return profile_context
        
    except Exception as e:
        error_msg = f"RAG profile retrieval failed: {str(e)}"
        print(f"Warning: {error_msg}")
        
        if logger:
            logger.add_workflow_span(
                name="rag_profile_retrieval_failed",
                input=f"RAG retrieval failed for user: {user_id}",
                output=error_msg,
                metadata={
                    "error": str(e),
                    "fallback": "using_empty_context"
                }
            )
        
        # Return empty context if RAG fails
        return f"# User Profile Context (RAG Failed)\nUser ID: {user_id}\nError: {error_msg}\n\nUsing minimal profile context."

def get_risk_policy():
    risk_policy = RiskPolicy(
        tolerance=RiskTolerance.HI,
        description="MAKE ME MONEHHH",
        params={}
    )
    return risk_policy

def get_user_portfolio(cash: float=1000.0) -> list[PortfolioSnapshot]:
    #hard code logic to get from my personal robinhood, eventually make everything configurable
    portfolio_snapshots = []
    #import snaptrade client
    user_id = "thunderpurtz"
    user_secret = "bf7b3d3d-f581-40da-aa24-0a3c9867ceec"
    snaptrade_client = get_snaptrade_client(user_id, user_secret)

    portfolio_snapshots = _process_snaptrade_account_positions(snaptrade_client)
        
    return portfolio_snapshots

def _process_snaptrade_account_positions(client: SnapTrade, brokerage: Brokerage = Brokerage.ROBINHOOD) -> list[PortfolioSnapshot]:
        portfolio_snapshots = []
        accounts = client.get_accounts()
        account_ids = []
        for account in accounts:
            account_ids.append(
                {
                    "id": account["id"],
                    "brokerage": account["institution_name"],
                    "margin": True if account["meta"]["type"].lower() == "margin" else False,
                    "name": account["name"],
                    "total": account["balance"]["total"]["amount"]
                }
            )
        
        #get account holdings/positions with account ids

        #loop over account ids and top level info to set the config for each account
        for account_id in account_ids:
            # cash = account_id.get("total", None)
            account_type = AccountType.TAXABLE
            margin_enabled = account_id.get("margin")
            paper_trading = False
            broker_level_label = None
            options = OptionsCapabilities(
                covered_calls=True,
                covered_puts=True,
                long_calls_puts=True,
                cash_secured_puts=True
            )
            total = account_id.get("total", None)
            strategy_config = StrategyConfig(
                account_type=AccountType.TAXABLE,
                margin_enabled=margin_enabled,
                paper_trading=False,
                broker_level_label=None,
                options=options
            )
            account_positions = client.get_account_positions(account_id["id"])

            parsed_positions = parse_stock_positions(account_positions)

            portfolio_snapshot = PortfolioSnapshot(
                brokerage=Brokerage.ROBINHOOD,
                positions=parsed_positions,
                strategy_config=strategy_config,
                total=total
            )
            portfolio_snapshots.append(portfolio_snapshot)
        return portfolio_snapshots

def parse_stock_positions(account_positions) -> list[StockPosition]:

    positions = []
    tickers = []
    ticker_names = []
    shares = []
    cost_basis = []

    for account_position in account_positions:
        ticker = account_position["symbol"]["symbol"]["symbol"]
        name = account_position["symbol"]["symbol"]["description"]
        num_shares = account_position["units"]
        avg_price = account_position["average_purchase_price"]

        tickers.append(ticker)
        ticker_names.append(name)
        shares.append(num_shares)
        cost_basis.append(avg_price)

    for ticker, name, shares, basis in zip(tickers, ticker_names, shares, cost_basis):
        position = StockPosition(
            ticker=ticker,
            full_name=name,
            shares=shares,
            average_cost=basis
        )
        positions.append(position)
    return positions