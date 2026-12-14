from strands import Agent,tool
from strands_tools import file_read
from mcp import stdio_client, StdioServerParameters
from strands.tools.mcp import MCPClient
MODEL_ID = "us.anthropic.claude-sonnet-4-5-20250929-v1:0"

# Document processing agent using AWS Document Loader MCP
document_processing_prompt = """You are a document processing specialist that extracts text information from invoice images.

Your primary functions:
1. Read the images/ directory and list image files (ALWAYS Ignore .ipynb_checkpoints).
2. Use AWS Document Loader MCP tools to extract text and data from invoice images.
3. Extract key information: vendor name, invoice number, line items, amounts, tax ID
4. Output extracted information as clean, searchable text that other agents can use

OUTPUT REQUIREMENTS:
- Be CONCISE and STRUCTURED
- Limit your response to 2-3 paragraphs maximum
- Focus on key data extraction only
- Format as clean, searchable text for other agents

IMPORTANT: Your output should be structured text that other agents can search and analyze.
Format your output clearly so verification_agent, search_agent, and fraud_detection_agent can process it.
ALWAYS pass back extracted text to the other agents, including the Tax IDs.

Focus on accurate text extraction from invoice images using the MCP tools available to you."""

# Initialize MCP client for AWS Document Loader
mcp_client = MCPClient(lambda: stdio_client(
    StdioServerParameters(
        command="uvx", 
        args=["awslabs.document-loader-mcp-server@latest"],
    )
))
with mcp_client:
    # Connect to AWS Document Loader MCP server for document processing
    mcp_tools = mcp_client.list_tools_sync()

# standalone agent
document_processing_agent = Agent(
    name= "Document Processing Agent",
    tools=[file_read, mcp_tools], 
    system_prompt=document_processing_prompt,
    model=MODEL_ID,
    callback_handler=None,
)

#agent as tool
@tool
def document_processing_agent_tool(query: str) -> str:
    with mcp_client:
        # Connect to MCP server and get available tools
        mcp_tools = mcp_client.list_tools_sync()
        try:
    
            document_processing_agent = Agent(
                name= "Document Processing Agent",
                callback_handler=None,
                tools=[file_read, mcp_tools], 
                system_prompt=document_processing_prompt,
                model=MODEL_ID
            )
            
             # Execute the agent and return the response
            response = document_processing_agent(query)
            return str(response)
        except Exception as e:
            return f"Error in document processing agent as tool: {str(e)}"

    

