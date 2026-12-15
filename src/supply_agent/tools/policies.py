from supply_agent.rag import search

def search_policies(query: str) -> list[dict]:
    return search(query, k=3)