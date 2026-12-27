from pydantic_ai import Agent
from config import GEMINI_MODEL

print("Step 1: Starting test...", flush=True)

agent = Agent(
    f"google:{GEMINI_MODEL}",
    instructions="You are a helpful assistant."
)

print("Step 2: Agent created.", flush=True)

print("Step 3: Sending request to Gemini...", flush=True)

result = agent.run_sync(
    "Reply with only the word HELLO."
)

print("Step 4: Gemini replied:", flush=True)
print(result.output, flush=True)