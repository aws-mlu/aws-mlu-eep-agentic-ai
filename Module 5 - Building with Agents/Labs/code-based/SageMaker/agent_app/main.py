"""MLU hello agent — a minimal Strands agent served on AgentCore Runtime."""
from bedrock_agentcore.runtime import BedrockAgentCoreApp
from strands import Agent
from strands.models import BedrockModel

app = BedrockAgentCoreApp()

# One model, one agent, created once at container start.
model = BedrockModel(model_id="global.anthropic.claude-haiku-4-5-20251001-v1:0")
agent = Agent(
    model=model,
    system_prompt="You are a concise, friendly teaching assistant for a course on Agentic AI.",
)


@app.entrypoint
def invoke(payload):
    """Entrypoint AgentCore calls on every invocation.

    payload is the JSON body sent to the runtime; we expect {'prompt': '...'}.
    """
    user_prompt = payload.get("prompt", "Hello! What can you do?")
    result = agent(user_prompt)
    return {"result": result.message}


if __name__ == "__main__":
    # Lets you run the server locally with: python main.py
    app.run()
