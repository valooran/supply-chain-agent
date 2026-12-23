from supply_agent.memory import Conversation
from langfuse import get_client

convo = Conversation(max_turns=3, role="approver")  # small on purpose, so you see summarizing quickly
print("Ask about POs and inventory. Type 'quit' to exit.\n")

while True:
    question = input("You: ").strip()
    if question.lower() in {"quit", "exit"}:
        break
    if question:
        print("\nAgent:", convo.ask(question), "\n")

get_client().flush()