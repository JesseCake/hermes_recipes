"""The book can grow without the agent's tool results growing with it."""

import importlib
import sys
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PLUGIN.parent))
store = importlib.import_module(f"{PLUGIN.name}.store")


@pytest.fixture
def book(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "shared_path", lambda: tmp_path / "recipes" / "recipes.json")
    store.add_recipe("Japanese Vegan Curry", ingredients=["2 potatoes", "1 carrot"], tags=["vegan"])
    store.add_recipe("Banana Apple Cinnamon Muffins", ingredients=["2 bananas"], tags=["baking"])
    store.add_recipe("Japanese Potato Salad", ingredients=["4 potatoes"])
    return store


def test_list_is_ids_and_titles_only(book):
    out = book.list_recipes()
    assert out["total"] == 3 and out["matches"] == 3
    assert all(set(r) == {"id", "title"} for r in out["recipes"])


def test_list_query_and_tag(book):
    assert [r["title"] for r in book.list_recipes(query="potato")["recipes"]] == \
        ["Japanese Potato Salad", "Japanese Vegan Curry"]  # title or ingredient
    assert [r["title"] for r in book.list_recipes(tag="baking")["recipes"]] == ["Banana Apple Cinnamon Muffins"]


def test_big_book_is_capped(book):
    for i in range(60):
        book.add_recipe(f"Soup number {i}", method="Simmer.")
    out = book.list_recipes()
    assert len(out["recipes"]) == book.LIST_LIMIT and out["matches"] == 63 and "query" in out["note"]
    assert "note" not in book.list_recipes(query="curry")


def test_miss_suggests_close_matches_not_the_whole_book(book):
    for i in range(60):
        book.add_recipe(f"Soup number {i}", method="Simmer.")
    with pytest.raises(book.RecipeError) as e:
        book.get_recipe("japanese curry")
    msg = str(e.value)
    assert "Japanese Vegan Curry" in msg and "Soup number" not in msg
    with pytest.raises(book.RecipeError) as e:
        book.get_recipe("zzzz")
    assert "recipes_list" in str(e.value)
    with pytest.raises(book.RecipeError) as e:
        book.get_recipe(999)
    assert "Soup" not in str(e.value)


def test_get_by_title_or_id(book):
    assert book.get_recipe("japanese vegan curry")["ingredients"] == ["2 potatoes", "1 carrot"]
    rid = book.list_recipes(query="muffins")["recipes"][0]["id"]
    assert "Muffins" in str(book.get_recipe(str(rid)))
