from supply_agent.rag import chunk_markdown, cosine

def test_one_chunk_per_section_with_title():
    text = "# Policy\n\n## A\nalpha\n\n## B\nbeta"
    chunks = chunk_markdown(text, "p.md")
    assert len(chunks) == 2
    assert all(c["text"].startswith("Policy") for c in chunks)
    assert "beta" in chunks[1]["text"]

def test_identical_vectors_score_one():
    assert abs(cosine([1, 2, 3], [1, 2, 3]) - 1) < 1e-9