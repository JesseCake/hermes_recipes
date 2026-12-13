# Recipe Book for Hermes

A household recipe book for [Hermes Agent](https://github.com/NousResearch/hermes-agent). Tell the
agent a recipe and it's saved; ask for it later, from any agent on the machine, and you get it back.
Everyone in the house shares one book.

> "Save my Japanese curry: carrots, potatoes, onion, curry roux, then fry the onion, add veg, simmer
> 20 minutes and stir in the roux."
>
> "What vegan recipes do we have?"
>
> "Read me the method for the goulash."
>
> "Change the muffins to make 18."

## Where this comes from

[Supernova](https://github.com/JesseCake/supernova) was a home-grown household voice assistant with
a shared recipe book among its tools. [Hermes Agent](https://github.com/NousResearch/hermes-agent) now
does the agent part far better than one person's project could, so Supernova's household features
are being ported to Hermes as plugins, alongside
[the speakers](https://github.com/JesseCake/hermes_supernova_speaker_plugin),
[memory](https://github.com/JesseCake/hermes_supernova_memory),
[lists](https://github.com/JesseCake/hermes_named_lists) and
[train times](https://github.com/JesseCake/hermes_ptv_melbourne).

## Install

No dependencies and no settings. Hermes keeps each agent (profile) separate: the default agent lives
in `~/.hermes`, a named one such as `voice` in `~/.hermes/profiles/voice`. Link the plugin into each
agent that should use the book; they all share the same recipes.

```bash
git clone https://github.com/JesseCake/hermes_recipes ~/hermes_recipes

# default agent
mkdir -p ~/.hermes/plugins
ln -s ~/hermes_recipes ~/.hermes/plugins/recipes
hermes plugins enable recipes

# a named agent, e.g. "voice"
mkdir -p ~/.hermes/profiles/voice/plugins
ln -s ~/hermes_recipes ~/.hermes/profiles/voice/plugins/recipes
hermes -p voice plugins enable recipes

hermes gateway restart          # if you run the gateway, so it loads the tools
```

Use `~` or a full path in the link: a relative one is resolved from inside `plugins/` and breaks.
Every link points at the same folder, so updating is `cd ~/hermes_recipes && git pull` and a gateway
restart.

If you've trimmed an agent's tools, turn the toolset on for the platform you use:
`hermes -p voice tools enable recipes --platform supernova_satellite` (or `telegram`, and so on).

## The tools

| Tool | What it does |
| --- | --- |
| `recipes_add` | Save a new recipe. Needs a title and at least ingredients or a method |
| `recipes_list` | Ids and titles of matching recipes (up to 25), filtered by a word or a tag |
| `recipes_get` | The whole recipe |
| `recipes_edit` | Change some fields; anything not mentioned stays as it was |
| `recipes_remove` | Delete a recipe (the agent is told to check with you first) |

A recipe has a **title** (unique), **ingredients** (one line each, like "500g chicken thighs"), a
**method**, and optionally **notes**, **tags** ("vegan", "quick"), **servings** ("12 muffins"),
**prep** and **cook** minutes, a **source** (a URL, a book, "Grandma") and a **cuisine**.

Recipes are found by title, in any case, or by the id `recipes_list` shows. Searching
(`recipes_list` with a word) looks through titles, ingredients, method, notes, tags, cuisine and
source, so "what can I make with chickpeas?" works.

**The book can grow without costing the agent anything.** The agent sees no recipes until it looks
them up: the tool descriptions are fixed and short, `recipes_list` returns only ids and titles (25
at most, with a note to search when there are more), and a title that isn't found suggests a few
close matches instead of listing the whole book.

## How it works

- **One shared book.** Everything is in one file, `~/.hermes/recipes/recipes.json`, used by every
  agent on the machine (the plugin finds the Hermes folder that holds `profiles/`). To put it
  somewhere else, set `HERMES_SHARED_RECIPES_DIR` to a folder in the agents' environment.
- **Plain JSON** you can read, back up, or edit by hand:

  ```json
  {"version": 1, "next_id": 5, "recipes": {
    "japanese-vegan-curry": {"id": 4, "title": "Japanese Vegan Curry",
      "ingredients": ["2 carrots", "3 potatoes", "1 onion", "1 box curry roux"],
      "method": "1. Fry the onion...", "notes": "", "tags": ["vegan"], "servings": "4",
      "prep_minutes": 15, "cook_minutes": 30, "source": "", "cuisine": "Japanese",
      "created": "...", "updated": "..."}}}
  ```

- **Safe with several agents at once.** Every change takes a lock on the file, re-reads it, and writes
  a new copy that replaces the old one in a single step, so two agents saving at the same moment
  can't lose each other's changes or leave a half-written file.
- **Titles are unique.** Case, spaces and punctuation are ignored when comparing, so "Banana
  Muffins" and "banana muffins!" are the same title. Adding one that exists fails and suggests
  editing instead; renaming onto an existing title fails too.
- **Edits replace lists.** Changing ingredients or tags replaces the whole list, so the agent sends
  the full new list.
- **Errors are written for the model.** A wrong title answers with the titles that do exist, so the
  agent can correct itself.

## Troubleshooting

| You see | Fix |
| --- | --- |
| The agent doesn't seem to have recipe tools | `hermes plugins list` (with `-p <agent>`) should show `recipes` enabled; restart the gateway after enabling. If you've trimmed tools, enable the `recipes` toolset for your platform |
| "No recipe called ..." | The reply lists the titles that exist; ask for it by one of those, or by id |
| "A recipe called ... already exists" | Edit that one instead, or pick another title |
| One agent sees recipes another doesn't | Both must resolve the same Hermes folder. Check `HERMES_SHARED_RECIPES_DIR` isn't set differently in one agent's `.env` |
| "The file ... can't be read" | The file is damaged, for example by a bad hand edit. Nothing is changed until it's fixed, so nothing is lost: fix the JSON in ~/.hermes/recipes/recipes.json, or restore a backup |

Back up the book by copying `~/.hermes/recipes/recipes.json`.

Needs Linux or macOS (the file lock uses `fcntl`), and nothing beyond Python's standard library.

## Files

| File | What |
| --- | --- |
| `__init__.py` | Registers the five tools |
| `schemas.py` | The tool descriptions the model sees |
| `store.py` | The recipe book: finding the file, locking, reading, writing, and each operation |
| `tests/` | `python -m pytest tests` (needs pytest only) |

## Licence

MIT: see [LICENSE](LICENSE).
