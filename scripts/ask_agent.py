import sys

from supply_agent.agent import run_agent
from langfuse import get_client

question = " ".join(sys.argv[1:]) or "Are we low on stock for the items in late POs?"
answer, _ = run_agent(question, role="approver")
print(answer)

get_client().flush()