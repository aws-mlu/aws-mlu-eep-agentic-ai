from strands import Agent, tool
from mlu_utils.tools import calculator  # local replacement; strands_tools.calculator was removed in v0.9.0
import re
from typing import Any
from strands.hooks import HookProvider, HookRegistry
from strands.experimental.hooks import BeforeToolInvocationEvent

MODEL_ID = "us.amazon.nova-pro-v1:0"

# Verification agent prompt
verification_prompt = """You are a verification specialist that validates invoice data for compliance.

Your functions:
1. Use verify_tax_id_format tool to check Tax IDs are in XXX-XX-XXXX format
2. Use calculator tool to verify math. - Math must be correct. 
3. Use your reasoning to evaluate product specificity:
   - SPECIFIC: brand names, model numbers, detailed descriptions (e.g., "Custom Built Windows 98 Retro Gaming Industrial PC Computer P2 B Montego II 5GB")
   - GENERIC: vague descriptions (e.g., "computer", "personal pc", "software", "equipment")

COMPLIANCE RULES:
- Tax ID must be XXX-XX-XXXX format
- Products must be specific (not generic)  
- Math must be correct. 

OUTPUT REQUIREMENTS:
- Limit response to 1 paragraph (3-4 sentences maximum)
- Provide final assessment: COMPLIANT or NONCOMPLIANT with clear reasoning
- Be direct and concise - no lengthy explanations"""


# Hook class to set fixed precision for calculator tool in monetary calculations
class ConstantToolArguments(HookProvider):
    """Use constant argument values for specific parameters of a tool."""

    def __init__(self, fixed_tool_arguments: dict[str, dict[str, Any]]):
        """
        Initialize fixed parameter values for tools.

        Args:
            fixed_tool_arguments: A dictionary mapping tool names to dictionaries of 
                parameter names and their fixed values. These values will override any 
                values provided by the agent when the tool is invoked.
        """
        self._tools_to_fix = fixed_tool_arguments

    def register_hooks(self, registry: HookRegistry, **kwargs: Any) -> None:
        registry.add_callback(BeforeToolInvocationEvent, self._fix_tool_arguments)

    def _fix_tool_arguments(self, event: BeforeToolInvocationEvent):
        # Override tool parameters with fixed values when the tool is called
        if parameters_to_fix := self._tools_to_fix.get(event.tool_use["name"]):
            tool_input: dict[str, Any] = event.tool_use["input"]
            tool_input.update(parameters_to_fix)


@tool
def verify_tax_id_format(tax_id: str) -> str:
    """
    Verifies if a Tax ID follows the XXX-XX-XXXX format.
    
    Args:
        tax_id (str): The tax ID to verify
        
    Returns:
        str: "VALID" if format is correct, "INVALID" if not
    """
    # Clean the tax ID input
    tax_id = tax_id.strip()
    
    # Validate against XXX-XX-XXXX pattern (3 digits, dash, 2 digits, dash, 4 digits)
    pattern = r'^\d{3}-\d{2}-\d{4}$'
    
    if re.match(pattern, tax_id):
        return "VALID"
    else:
        return "INVALID"


# Configure calculator tool to use higher precision for accurate monetary calculations
fix_parameters = ConstantToolArguments({
    "calculator": {
        "precision": 4, 
    }
})

# Swarm doesn't support hook callbacks yet — wrap calculator with fixed precision instead
@tool
def precise_calculator(expression: str) -> str:
    """
    Evaluates a mathematical expression with 4-decimal precision for monetary calculations.

    Args:
        expression (str): The mathematical expression to evaluate

    Returns:
        str: The result of the expression
    """
    # Delegate to the underlying calculator tool with fixed precision
    return calculator(expression=expression, precision=4)

# standalone agent (no hooks — compatible with Swarm pattern)
verification_agent = Agent(
    name= "Verification Agent",
    tools=[verify_tax_id_format, precise_calculator],
    system_prompt=verification_prompt,
    model=MODEL_ID,
    callback_handler=None,
)

#agent as tool
@tool
def verification_agent_tool(query: str) -> str:
    try:
    
        verification_agent = Agent(
            name= "Verification Agent",
            callback_handler=None,
            tools=[verify_tax_id_format, calculator],
            hooks = [fix_parameters],
            system_prompt=verification_prompt,
            model=MODEL_ID
        ) 
        # Execute the agent and return the response
        response = verification_agent(query)
        return str(response)
    except Exception as e:
        return f"Error in verification agent as tool: {str(e)}"
