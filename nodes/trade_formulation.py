from interfaces import TradePlanV1
from interfaces import State
from datetime import datetime
from pydantic_ai import Agent
import os
from galileo import GalileoLogger

def trade_formulation_node(state: State):
    # Get logger from state  
    logger = state.get("galileo_logger")
    
    # Get context from state
    research_bundle = state.get("research")
    investment_guide = state.get("investment_guide")
    user_profile = state.get("profile")
    
    if logger:
        try:
            trace = logger.start_trace(
                input="Generate trade plan from investment guide and research data",
                name=f"trade-formulation-{state['id'][:8]}",
                tags=["trading", "trade-formulation", "decision-making"],
                metadata={"node": "trade_formulation_node", "run_id": state["id"]}
            )
            print(f"Started trade formulation trace: {state['id'][:8]}")
        except Exception as e:
            print(f"Galileo trace error (continuing): {e}")
            trace = None
    else:
        trace = None
    
    try:
        trade_plan = TradePlanV1(
            plan_id=f"plan_{state['id'][:8]}",
            timestamp=datetime.now(),
            universe=["SPY", "QQQ", "NVDA"],  # Mock universe based on common symbols
            rationale="Mock trade plan generated based on investment guide and research data",
            orders=[],  # No orders for now
            horizon='hours',
            confidence=0.9,
            review_required=True
        )
        
        # Log the span
        if trace:
            logger.add_workflow_span(
                name="trade_formulation_node",
                input="Investment guide + research data",
                output=f"Trade plan created: {len(trade_plan.orders)} orders, {trade_plan.horizon} horizon, {trade_plan.confidence} confidence",
                metadata={
                    "node_type": "decision_generation", 
                    "plan_id": trade_plan.plan_id,
                    "confidence_score": str(trade_plan.confidence),
                    "review_required": str(trade_plan.review_required),
                    "orders_count": str(len(trade_plan.orders)),
                    "universe_size": str(len(trade_plan.universe)),
                    "horizon": trade_plan.horizon
                }
            )
            logger.conclude(output="Trade formulation node completed successfully")
            logger.flush()
        
        return {"plan": trade_plan}
        
    except Exception as e:
        if trace:
            logger.conclude(output=f"Trade formulation node failed: {str(e)}")
            logger.flush()
        raise