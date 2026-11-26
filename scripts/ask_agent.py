import sys

from supply_agent.agent import run_agent

question = " ".join(sys.argv[1:]) or "Are we low on stock for the items in late POs?"
print("\n" + run_agent(question))