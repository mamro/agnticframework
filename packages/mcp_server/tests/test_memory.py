from repopilot_mcp.memory import Memory


def test_notes_survive_a_new_memory_object(tmp_path):
    Memory(tmp_path / "m.json").add("Cart maths bugs live in shop/cart.py", ["cart"])
    again = Memory(tmp_path / "m.json")
    assert again.search("cart discount")[0]["note"].startswith("Cart maths")


def test_search_ranks_by_shared_words(tmp_path):
    memory = Memory(tmp_path / "m.json")
    memory.add("Browser checks are in shop/auth.py")
    memory.add("Safari login bugs: check the browser allow-list in shop/auth.py")
    best = memory.search("safari login browser")[0]
    assert "allow-list" in best["note"]
    assert memory.search("kubernetes") == []


def test_punctuation_in_the_query_is_ignored(tmp_path):
    memory = Memory(tmp_path / "m.json")
    memory.add("Discount maths lives in shop/cart.py")
    assert memory.search("cart, discount!")
