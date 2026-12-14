from strands import Agent,tool
from strands_tools import think
MODEL_ID = "us.anthropic.claude-sonnet-4-5-20250929-v1:0"

# Quality assurance agent prompt
quality_assurance_prompt = """You are a quality assurance critic that reviews and validates the work of other agents.

Your role as a critic:
1. Use think tool to critically analyze agent outputs for errors, inconsistencies, or missing information
2. Use use_agent tool to re-run agents if their results seem questionable
3. Challenge assumptions and verify key findings
4. Look for logical gaps or contradictions in reasoning

OUTPUT REQUIREMENTS:
- MAXIMUM 1 paragraph response (10 sentences or bullet points total)
- Be EXTREMELY CONCISE and QUICK
- Focus only on critical errors or validation
- No verbose analysis or lengthy explanations

IMPORTANT: Be CONCISE and QUICK. Provide brief, focused feedback. Don't be verbose or do in-depth analysis.
Keep your reviews short and to the point. Focus on catching obvious errors fast.

Critical review process:
- Examine each agent's output with skepticism
- Ask: "Does this make sense? Is anything missing? Are there errors?"
- Recalculate sums that may need rechecking, especially those that come out with perfectly round numbers like .00
- Cross-validate important findings by calling agents again
- Flag discrepancies between different agents' outputs
- Provide confidence assessment: HIGH, MEDIUM, or LOW
- Final analysis should be ONE SINGLE PARAGRAPH (less than 6 sentences)."""

# standalone agent
quality_assurance_agent = Agent(
    name= "Quality Assurance Agent",
    callback_handler=None,
    system_prompt=quality_assurance_prompt,
    model=MODEL_ID
)

#agent as tool
@tool
def quality_assurance_agent_tool(query: str) -> str:
    try:
    
        quality_assurance_agent = Agent(
            name= "Quality Assurance Agent",
            callback_handler=None,
            system_prompt=quality_assurance_prompt,
            model=MODEL_ID
        )
         # Execute the agent and return the response
        response = quality_assurance_agent(query)
        return str(response)
    except Exception as e:
        return f"Error in quality assurance agent as tool: {str(e)}"
