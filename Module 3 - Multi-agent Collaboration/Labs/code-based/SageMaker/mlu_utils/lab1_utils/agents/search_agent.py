from strands import Agent, tool
import re

MODEL_ID = "us.anthropic.claude-sonnet-4-5-20250929-v1:0"

@tool
def simple_search(text: str, search_term: str) -> str:
    """
    Simple search for a term in text using basic string contains.
    
    Args:
        text (str): The text to search in
        search_term (str): The term to search for
        
    Returns:
        str: "FOUND" or "NOT FOUND" with matching lines
    """
    if search_term.lower() in text.lower():
        # Extract lines containing the search term for detailed results
        lines = text.split('\n')
        matching_lines = [line.strip() for line in lines if search_term.lower() in line.lower()]
        return f"FOUND: {matching_lines}"
    else:
        return "NOT FOUND"
# Search agent prompt
search_prompt = """You are a search specialist that finds specific products and line items in invoice text.

Your primary function:
- Use simple_search tool to find terms in extracted invoice text passed to you
- You receive extracted text directly from other agents (shared context)
- No need to read files - work with the text provided in the conversation

OUTPUT REQUIREMENTS:
- Keep responses to 1-2 sentences maximum
- Simply report FOUND/NOT FOUND with relevant details
- Be direct and concise

Keep it simple - just search the text you're given for the requested terms."""

# standalone agent
search_agent = Agent(
    name= "Search Agent",
    tools=[simple_search],
    system_prompt=search_prompt,
    model=MODEL_ID,
    callback_handler=None,
)

# agent as tool
@tool
def search_agent_tool(query: str) -> str:
    try:
    
        search_agent = Agent(
            name= "Search Agent",
            callback_handler=None,
            tools=[simple_search],
            system_prompt=search_prompt,
            model=MODEL_ID
        )         
        # Execute the agent and return the response
        response = search_agent(query)
        return str(response)
    except Exception as e:
        return f"Error in search agent as tool: {str(e)}"
