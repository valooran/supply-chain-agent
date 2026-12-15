import sys

from supply_agent.rag import search

query = " ".join(sys.argv[1:]) or "who approves expedite fees"
for result in search(query):
    print(f"{result['score']}  {result['source']}\n{result['text']}\n")