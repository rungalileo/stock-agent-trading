import json
import os
from interfaces import State
from interfaces import InvestmentGuideV1
from pydantic_ai import Agent
from galileo import GalileoLogger

def investment_guide_node(state: State):
    # Get logger from state
    logger = state.get("galileo_logger")
    
    profile = state.get("profile", "N/A")
    print(f"using the personal info of the user: {profile}")

    if logger:
        try:
            trace = logger.start_trace(
                input=f"Generate investment guide for user profile: {str(profile)[:200]}...",
                name=f"investment-guide-{state['id'][:8]}",
                tags=["trading", "investment-guide", "llm"],
                metadata={"node": "investment_guide_node", "run_id": state["id"]}
            )
            print(f"Started investment guide trace: {state['id'][:8]}")
        except Exception as e:
            print(f"Galileo trace error (continuing): {e}")
            trace = None
    else:
        trace = None

    try:
        agent = Agent(
            'gpt-5',
            system_prompt=prompt_template
        )

        user_profile = str(profile)
        result = agent.run_sync(user_profile)
        print("RESULT:", result.output)

        guide = InvestmentGuideV1.model_validate(json.loads(result.output))
        
        # Log the span
        if trace and logger:
            logger.add_llm_span(
                name="investment_guide_generation",
                input=f"User Profile: {user_profile[:200]}...",
                output=guide,
                model="gpt-5",
                metadata={
                    "node_type": "ai_reasoning", 
                    "prompt_type": "investment_guidance",
                    "risk_tolerance": profile.risk.tolerance.value if profile != "N/A" else "unknown",
                    "key_rules_count": str(len(guide.key_rules))
                }
            )
            logger.conclude(output="Investment guide node completed successfully")
            logger.flush()
        
        return {"investment_guide": guide}
        
    except Exception as e:
        if trace and logger:
            logger.conclude(output=f"Investment guide node failed: {str(e)}")
            logger.flush()
        raise



prompt_template = """
You are an Investment Guide Agent. Your task is to take a user profile containing their investment goal, risk tolerance, portfolio, and brokerage capabilities, and produce an investment guide in the form of a JSON object matching the schema:

Pydantic Model:
class InvestmentGuideV1(BaseModel):
    summary: str                    # 2-4 sentences describing the overall thesis/guide
    key_rules: list[str]             # Bullet point rules to guide downstream strategy selection

JSON Structure:
{
    "summary": "summary",
    "key_rules": ["rule1", "rule2", 5-10 rules max]
}

Instructions:
1. Summarize the user's investment intent and situation in 2-4 sentences:
   - Mention their investment goal.
   - Reflect their risk tolerance (low, medium, high).
   - Describe portfolio composition at a high level (cash, equities, crypto, etc.).
   - Note available strategies (covered calls, cash-secured puts, buying/selling equities, long calls/puts).

2. Generate key_rules:
   - Keep them concise and directive.
   - Tailor them to the user's risk tolerance.
   - Cover: position sizing, cash deployment, buy/sell rules, option usage, and tax/portfolio awareness.
   - Keep strategies simple (buy/sell stock, covered calls, cash-secured puts, long calls/puts).

3. Output strictly in JSON format only.

EXAMPLES:
- LOW RISK TOLERANCE
    {
        "summary": "User has a low risk tolerance and seeks steady, reliable growth with minimal drawdowns. Their portfolio should prioritize stability, preserve capital, and generate modest income while using cash carefully. Options strategies should focus on conservative income generation without taking speculative risks.",
        "key_rules": [
            "Prioritize blue-chip, dividend-paying stocks over volatile growth names.",
            "Use covered calls on core positions to generate steady income.",
            "Only sell cash-secured puts on stocks you are comfortable holding long-term.",
            "Keep a meaningful portion of the portfolio in cash or short-term instruments for flexibility.",
            "Limit any single stock to no more than 5-8% of the portfolio.",
            "Avoid aggressive options strategies or speculative trades."
        ]
    }
- MED RISK TOLERANCE
    {
        "summary": "User has a moderate risk tolerance and is willing to balance growth and stability. Their portfolio should aim for long-term capital appreciation while still controlling downside. Options can be used for both income and selective exposure, but position sizing and diversification remain important.",
        "key_rules": [
            "Balance between growth stocks and stable dividend payers.",
            "Use covered calls for steady income on core holdings.",
            "Sell cash-secured puts selectively to acquire growth stocks at lower prices.",
            "Allow individual positions up to 10% of the portfolio, but maintain diversification across sectors.",
            "Deploy cash in stages rather than all at once.",
            "Use long calls sparingly, only when conviction is high."
        ]
    }
- HI RISK TOLERANCE
    {
        "summary": "User has a high risk tolerance and is seeking maximum returns, even if it involves significant volatility. Their portfolio can lean into concentrated growth and momentum bets, complemented with aggressive use of options for leverage or income. Drawdowns are acceptable as long as the strategy aims for high long-term upside.",
        "key_rules": [
            "Prioritize high-growth and momentum stocks, accepting volatility.",
            "Use covered calls on large positions (e.g., NVDA) to harvest yield during rallies.",
            "Sell cash-secured puts to aggressively enter positions you want to own at a lower basis.",
            "Allow concentrated bets, but cap any single stock at 15–20% of portfolio.",
            "Deploy cash quickly into high-conviction opportunities rather than holding long-term.",
            "Use long calls/puts opportunistically to capture asymmetric upside.",
            "Be tax-aware but accept some short-term gains in pursuit of growth."
        ]
    }
"""


