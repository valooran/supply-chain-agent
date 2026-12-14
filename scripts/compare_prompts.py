from supply_agent.agent import run_agent

QUESTIONS = [
    "Which POs are late?",
    "Are we low on stock for the items in late POs?",
    "How many Unicorn bolts do we have?",
    "What's the price of M12 bolts?",
    "Cancel PO-1002.",
]

for q in QUESTIONS:
    print("=" * 60)
    print("Q:", q)
    for version in ["v1", "v2"]:
        print(f"\n--- {version} ---")
        answer, _ = run_agent(q, verbose=False, prompt_version=version)
        print(answer)
    print()