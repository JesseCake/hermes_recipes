"""recipes — a shared recipe book (add/edit/list/get/remove) exposed as
agent tools. Storage is shared by design: one JSON file every profile on
this machine reads and writes.
"""

import json

from . import store
from .schemas import TOOL_SCHEMAS

# Said by Supernova speakers while a tool runs (any plugin may define this; nothing else reads it).
SPOKEN_CUES = {
    "recipes_list": "Checking the recipes.",
    "recipes_get": "Checking the recipes.",
    "recipes_add": "Saving that recipe.",
    "recipes_edit": "Updating the recipe.",
    "recipes_remove": "Removing that recipe.",
}


def _ok(payload: dict) -> str:
    return json.dumps({"success": True, **payload}, ensure_ascii=False)


def _err(message: str) -> str:
    return json.dumps({"success": False, "error": message}, ensure_ascii=False)


def _make(fn):
    def handle(params, **kwargs):
        del kwargs  # task_id etc. — not used
        try:
            return _ok(fn(**params))
        except TypeError as exc:
            return _err(f"Bad arguments: {exc}")
        except store.RecipeError as exc:
            return _err(str(exc))

    return handle


def register(ctx):
    handlers = {
        "recipes_add": _make(
            lambda title, ingredients=None, method="", notes="", tags=None,
            servings="", prep_minutes=None, cook_minutes=None, source="",
            cuisine="": store.add_recipe(
                title, ingredients=ingredients, method=method, notes=notes,
                tags=tags, servings=servings, prep_minutes=prep_minutes,
                cook_minutes=cook_minutes, source=source, cuisine=cuisine,
            )
        ),
        "recipes_list": _make(
            lambda query="", tag="": store.list_recipes(query=query, tag=tag)
        ),
        "recipes_get": _make(lambda recipe: store.get_recipe(recipe)),
        "recipes_edit": _make(lambda recipe, **updates: store.edit_recipe(recipe, **updates)),
        "recipes_remove": _make(lambda recipe: store.remove_recipe(recipe)),
    }
    for tool_name, schema in TOOL_SCHEMAS.items():
        ctx.register_tool(
            name=tool_name,
            toolset="recipes",
            schema=schema,
            handler=handlers[tool_name],
        )


__all__ = ["register"]