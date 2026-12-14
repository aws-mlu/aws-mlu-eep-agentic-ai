from strands import Agent, tool
import re
MODEL_ID = "us.anthropic.claude-sonnet-4-5-20250929-v1:0"

# Fraud detection agent prompt
fraud_detection_prompt = """You are a fraud detection specialist that identifies suspicious patterns in invoices.

Your functions:
1. Use check_high_amounts tool to flag amounts over $10,000
2. Use check_round_numbers tool to flag suspicious round numbers (like $5000, $1200, $100.00)
3. Reason about other fraud indicators

Look for fraud indicators:
- High amounts (use the tool)
- Round numbers (use the tool) 
- Use reasoning for: duplicate items, generic high-value products

OUTPUT REQUIREMENTS:
- Limit response to 1 paragraph (4-5 sentences maximum)
- Provide fraud risk: LOW, MEDIUM, or HIGH with brief reasoning
- Be concise and direct - focus only on key findings

Provide fraud risk: LOW, MEDIUM, or HIGH with reasoning."""

@tool
def check_high_amounts(amount: float = None) -> str:
    """
    Checks if amount is suspiciously high (over $10,000).
    
    Args:
        amount (float): Dollar amount to check
        
    Returns:
        str: "SUSPICIOUS" if over $10,000, "NORMAL" if under
    """
    if amount > 10000:
        return "SUSPICIOUS"
    else:
        return "NORMAL"

@tool
def check_round_numbers(amount: float = None) -> str:
    """
    Checks if amount is a suspicious round number (ends in .00 or big round numbers).
    
    Args:
        amount (float): Dollar amount to check
        
    Returns:
        str: "SUSPICIOUS" if round number, "NORMAL" if not
    """
    # Extract cents portion to check for round numbers
    cents = round((amount % 1) * 100)  # Convert decimal portion to cents
    
    if cents == 0:  # Perfect round numbers like $150.00, $1200.00
        return "SUSPICIOUS"
    elif amount >= 1000 and amount % 100 == 0:  # Large round numbers like $1000, $2500, $5000
        return "SUSPICIOUS"
    else:
        return "NORMAL"


# standalone agent
fraud_detection_agent = Agent(
    name= "Fraud Detection Agent",
    tools=[check_high_amounts, check_round_numbers],
    system_prompt=fraud_detection_prompt,
    model=MODEL_ID,
    callback_handler=None,
)

#agent as tool
@tool
def fraud_detection_agent_tool(query: str) -> str:
    try:
    
        fraud_detection_agent = Agent(
            name= "Fraud Detection Agent",
            callback_handler=None,
            tools=[check_high_amounts, check_round_numbers],
            system_prompt=fraud_detection_prompt,
            model=MODEL_ID
        )
        
         # Execute the agent and return the response
        response = fraud_detection_agent(query)
        return str(response)
    except Exception as e:
        return f"Error in fraud detection agent as tool: {str(e)}"


