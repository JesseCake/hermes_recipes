"""Tool schemas for the recipes plugin (what the model sees).

One shared recipe book for every Hermes profile on this machine. The descriptions stay short and
never include the recipes themselves: the agent looks them up with recipes_list / recipes_get, so
the prompt doesn't grow with the book.
"""

RECIPE_REF = {
    "type": "string",
    "description": "Recipe title (any case) or its id from recipes_list.",
}


def _list(desc: str) -> dict:
    return {"type": "array", "items": {"type": "string"}, "description": desc}


_FIELDS = {
    "ingredients": _list("One line each, e.g. ['200g spaghetti', '2 eggs']."),
    "method": {"type": "string", "description": "Steps, ideally numbered."},
    "notes": {"type": "string", "description": "Tips or variations."},
    "tags": _list("e.g. ['vegetarian', 'quick']."),
    "servings": {"type": "string", "description": "e.g. '4' or '12 muffins'."},
    "prep_minutes": {"type": "integer"},
    "cook_minutes": {"type": "integer"},
    "source": {"type": "string", "description": "URL, book or person."},
    "cuisine": {"type": "string"},
}

TOOL_SCHEMAS = {
    "recipes_add": {
        "name": "recipes_add",
        "description": "Save a new recipe to the shared recipe book. Titles are unique; to change "
                       "an existing recipe use recipes_edit.",
        "parameters": {
            "type": "object",
            "properties": {"title": {"type": "string"}, **_FIELDS},
            "required": ["title"],
            "additionalProperties": False,
        },
    },
    "recipes_list": {
        "name": "recipes_list",
        "description": "Find recipes in the shared recipe book: returns ids and titles (up to 25). "
                       "'query' matches any text in a recipe (title, ingredient, tag...). Then use "
                       "recipes_get for the full recipe.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "e.g. 'chicken' or 'muffins'."},
                "tag": {"type": "string", "description": "One tag, e.g. 'vegetarian'."},
            },
            "additionalProperties": False,
        },
    },
    "recipes_get": {
        "name": "recipes_get",
        "description": "The full recipe: ingredients, method and notes.",
        "parameters": {
            "type": "object",
            "properties": {"recipe": RECIPE_REF},
            "required": ["recipe"],
            "additionalProperties": False,
        },
    },
    "recipes_edit": {
        "name": "recipes_edit",
        "description": "Change an existing recipe. Only the fields given change; lists "
                       "(ingredients, tags) are replaced whole. 'title' renames it.",
        "parameters": {
            "type": "object",
            "properties": {"recipe": RECIPE_REF, "title": {"type": "string"}, **_FIELDS},
            "required": ["recipe"],
            "additionalProperties": False,
        },
    },
    "recipes_remove": {
        "name": "recipes_remove",
        "description": "Delete a recipe for everyone. Can't be undone: unless the user clearly "
                       "asked to delete it, confirm first.",
        "parameters": {
            "type": "object",
            "properties": {"recipe": RECIPE_REF},
            "required": ["recipe"],
            "additionalProperties": False,
        },
    },
}
