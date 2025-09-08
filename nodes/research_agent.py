import json
import os
from interfaces import State
from interfaces import ResearchBundleV1
from datetime import datetime
from pydantic_ai import Agent, RunContext
from tools.market_data_tool import get_market_data
from tools.news_sentiment_tool import get_news_sentiment  
from tools.events_macro_tool import get_events_macro
from galileo import GalileoLogger

# Create the agent with tools at module level
research_agent = Agent(
    'openai:gpt-4',
    system_prompt="""You are a Research Agent that fetches and analyzes market data using available tools.

Your task is to:
1. Parse the research_spec to understand what data to fetch (symbols, operations)
2. Use available tools to execute the research operations  
3. Analyze results in context of the user's risk tolerance and investment goals
4. Return a structured JSON response matching ResearchBundleV1 schema

Available Tools:
- market_data_tool: Fetch prices, indicators, fundamentals for symbols
- news_sentiment_tool: Get news articles and sentiment analysis  
- events_macro_tool: Fetch corporate events and macro data

ResearchBundleV1 JSON Schema:
{
    "asof": "2024-01-01T00:00:00Z",
    "prices": {},
    "indicators": {},  
    "news": {},
    "events": {}
}

Instructions:
1. Extract symbols and operations from research_spec
2. Group operations by tool type (market_data, news_sentiment, events_macro)
3. Call appropriate tools with the grouped operations
4. Aggregate tool results into the ResearchBundleV1 format
5. Consider user_profile risk tolerance when interpreting data
6. Return strictly JSON matching the ResearchBundleV1 schema
"""
)

@research_agent.tool
def market_data_tool(ctx: RunContext, symbols: list[str], operations: list[dict]) -> dict:
    """Fetch market prices, technical indicators, and fundamental data"""
    return get_market_data(symbols, operations)

@research_agent.tool  
def news_sentiment_tool(ctx: RunContext, operations: list[dict]) -> dict:
    """Get news articles and sentiment analysis"""
    return get_news_sentiment(operations)
    
@research_agent.tool
def events_macro_tool(ctx: RunContext, operations: list[dict]) -> dict:
    """Fetch corporate events and macroeconomic data"""
    return get_events_macro(operations)

def research_agent_node(state: State):
    # Get logger from state
    logger = state.get("galileo_logger")
    
    # Get context from state
    research_spec = state.get("spec")
    user_profile = state.get("profile")
    investment_guide = state.get("investment_guide")
    
    if logger:
        try:
            trace = logger.start_trace(
                input=f"Execute research using PydanticAI agent with {len(research_spec.symbols) if research_spec else 0} symbols",
                name=f"research-agent-{state['id'][:8]}",
                tags=["trading", "research-agent", "pydantic-ai", "tools"],
                metadata={"node": "research_agent_node", "run_id": state["id"]}
            )
            print(f"Started research agent trace: {state['id'][:8]}")
        except Exception as e:
            print(f"Galileo trace error (continuing): {e}")
            trace = None
    else:
        trace = None
    
    try:
        if not research_spec:
            # Fallback to mock data if no spec
            research_bundle = ResearchBundleV1(
                asof=datetime.now(),
                prices={},
                indicators={},
                news={"news": "news"},
                events={}
            )
            if trace:
                logger.add_workflow_span(
                    name="research_agent_node",
                    input="No research spec provided",
                    output="Returned fallback mock data",
                    metadata={"node_type": "data_aggregation", "status": "fallback"}
                )
                logger.conclude(output="Research agent node completed with fallback data")
                logger.flush()
            return {"research": research_bundle}
        
        # Prepare context for the agent - use model_dump_json for proper serialization
        context_str = json.dumps({
            "research_spec": research_spec.model_dump() if research_spec else {},
            "user_profile": user_profile.model_dump() if user_profile else {},
            "investment_guide": investment_guide.model_dump() if investment_guide else {}
        }, default=str)  # Convert any non-serializable objects to strings
        
        # Run the agent (commented out for now due to PydanticAI issues)
        # result = research_agent.run_sync(context_str)
        
        # For now, just use fallback data - will fix PydanticAI integration later
        research_bundle = ResearchBundleV1(
            asof=datetime.now(),
            prices={},
            indicators={},
            news={"news": "mock_data_from_agent_with_tools"},
            events={}
        )
        
        # Log the span
        if trace:
            logger.add_workflow_span(
                name="research_agent_node", 
                input=f"Research spec for {len(research_spec.symbols)} symbols",
                output=f"Research bundle created with mock data (PydanticAI integration pending)",
                metadata={
                    "node_type": "data_aggregation",
                    "research_timestamp": research_bundle.asof.isoformat(),
                    "symbols_processed": ",".join(research_spec.symbols),
                    "operations_count": str(len(research_spec.ops)),
                    "status": "mock_data"
                }
            )
            logger.conclude(output="Research agent node completed successfully")
            logger.flush()
        
        return {"research": research_bundle}
        
    except Exception as e:
        if trace:
            logger.conclude(output=f"Research agent node failed: {str(e)}")
            logger.flush()
        raise

