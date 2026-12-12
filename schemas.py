"""Tool schemas for the recipes plugin (what the model sees).

All recipes live in ONE shared book visible to every Hermes profile on
this machine — there is no personal/shared distinction; everything is
shared by design.
"""

RECIPE_REF = {
    "type": "string",
    "description": (
        "The recipe to act on: its title (case-insensitive, e.g. 'Carbonara') "
        "OR its numeric id as shown by recipes_list (e.g. '3'). Pass one or "
        "the other, not both. If unsure it exists, call recipes_list first — "
        "don't guess a title."
    ),
}


def _opt_list(desc: str):
    return {
        "type": "array",
        "items": {"type": "string"},
        "description": desc,
    }


TOOL_SCHEMAS = {
    "recipes_add": {
        "name": "recipes_add",
        "description": (
            "Save a new recipe to the SHARED recipe book (visible to every "
            "Hermes profile on this machine). 'title' must be unique — if a "
            "title already exists this fails and lists the existing recipes; "
            "use recipes_edit to change one instead. Example: title='Chicken "
            "Biryani'. Provide ingredients as a list of short strings, each "
            "one line like '500g chicken thighs'."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "title": {
                    "type": "string",
                    "description": "Unique recipe name, e.g. 'Mum's lasagne'.",
                },
                "ingredients": _opt_list(
                    "Ingredient lines, e.g. ['200g spaghetti', '2 eggs', "
                    "'100g parmesan']. A bare string also works."
                ),
                "method": {
                    "type": "string",
                    "description": (
                        "Cooking method/steps as text, ideally numbered, e.g. "
                        "'1. Boil water. 2. Cook pasta...'."
                    ),
                },
                "notes": {
                    "type": "string",
                    "description": "Optional free-text notes, tips or variations.",
                },
                "tags": _opt_list(
                    "Optional short tags for filtering, e.g. ['vegetarian', "
                    "'quick', 'meal-prep']."
                ),
                "servings": {
                    "type": "string",
                    "description": "Optional, e.g. '4', 'serves 6', '12 muffins'.",
                },
                "prep_minutes": {
                    "type": "integer",
                    "description": "Optional prep time in minutes.",
                },
                "cook_minutes": {
                    "type": "integer",
                    "description": "Optional cook time in minutes.",
                },
                "source": {
                    "type": "string",
                    "description": "Optional origin: URL, book or 'Grandma'.",
                },
                "cuisine": {
                    "type": "string",
                    "description": "Optional cuisine, e.g. 'Italian', 'Thai'.",
                },
            },
            "required": ["title"],
            "additionalProperties": False,
        },
    },
    "recipes_list": {
        "name": "recipes_list",
        "description": (
            "List recipes in the shared book as summaries (id, title, tags, "
            "servings, times, ingredient count) — NOT full text. Optional "
            "'query' is a substring matched against title, ingredients, "
            "method, notes, tags, cuisine and source; optional 'tag' filters "
            "to one tag. Use recipes_get for the full recipe of any entry."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Optional substring filter, e.g. 'chicken'.",
                },
                "tag": {
                    "type": "string",
                    "description": "Optional single-tag filter, e.g. 'vegetarian'.",
                },
            },
            "additionalProperties": False,
        },
    },
    "recipes_get": {
        "name": "recipes_get",
        "description": (
            "Show the FULL recipe (ingredients, method, notes, all fields) "
            "for one recipe. Use recipes_list first if unsure of the title "
            "or id."
        ),
        "parameters": {
            "type": "object",
            "properties": {"recipe": RECIPE_REF},
            "required": ["recipe"],
            "additionalProperties": False,
        },
    },
    "recipes_edit": {
        "name": "recipes_edit",
        "description": (
            "Change fields on an existing recipe. Only the fields you pass "
            "are changed; omitted fields are untouched (pass the full new "
            "value for ingredients/tags — lists are replaced, not merged). "
            "Passing 'title' renames the recipe; renaming onto an existing "
            "title fails."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "recipe": RECIPE_REF,
                "title": {"type": "string", "description": "New unique title (renames)."},
                "ingredients": _opt_list("Full replacement ingredient list."),
                "method": {"type": "string", "description": "Full replacement method text."},
                "notes": {"type": "string", "description": "Full replacement notes."},
                "tags": _opt_list("Full replacement tag list."),
                "servings": {"type": "string", "description": "New servings text."},
                "prep_minutes": {"type": "integer", "description": "New prep time (minutes)."},
                "cook_minutes": {"type": "integer", "description": "New cook time (minutes)."},
                "source": {"type": "string", "description": "New source."},
                "cuisine": {"type": "string", "description": "New cuisine."},
            },
            "required": ["recipe"],
            "additionalProperties": False,
        },
    },
    "recipes_remove": {
        "name": "recipes_remove",
        "description": (
            "Delete a recipe from the shared book (gone for ALL profiles). "
            "Irreversible. Confirm with the user before removing when they "
            "haven't clearly asked for deletion."
        ),
        "parameters": {
            "type": "object",
            "properties": {"recipe": RECIPE_REF},
            "required": ["recipe"],
            "additionalProperties": False,
        },
    },
}