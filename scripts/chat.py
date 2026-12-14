from supply_agent.memory import Conversation

convo = Conversation(max_turns=3)  # small on purpose, so you see summarizing quickly
print("Ask about POs and inventory. Type 'quit' to exit.\n")

while True:
    question = input("You: ").strip()
    if question.lower() in {"quit", "exit"}:
        break
    if question:
        print("\nAgent:", convo.ask(question), "\n")