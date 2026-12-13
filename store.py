"""Persistence and recipe operations for the recipes plugin.

Single SHARED store — every Hermes profile on this machine reads and
writes the same file, as the user explicitly asked for one shared
recipe book:

* **shared** — ``<shared-root>/recipes/recipes.json``, where shared-root
  is the nearest ancestor of the profile home containing a ``profiles/``
  directory (so every profile resolves the same file; falls back to the
  profile home when there is no profiles tree). Override with
  ``HERMES_SHARED_RECIPES_DIR``.

Document format:

    {"version": 1, "next_id": 1,
     "recipes": {"<slug>": {"id", "title", "ingredients": [...],
                            "method", "notes", "tags": [...],
                            "servings", "prep_minutes", "cook_minutes",
                            "source", "cuisine", "created", "updated"}}}
"""

from __future__ import annotations

import contextlib
import fcntl
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

try:  # profile-safe path resolution (inside and outside the gateway)
    from hermes_constants import get_hermes_home
except ImportError:  # fallback for bare-python testing
    def get_hermes_home() -> Path:
        return Path(os.environ.get("HERMES_HOME", str(Path.home() / ".hermes")))


class RecipeError(Exception):
    """User-facing error: bad title, missing recipe, bad field, ..."""


# ---------------------------------------------------------------- paths

def _shared_root() -> Path:
    override = os.environ.get("HERMES_SHARED_RECIPES_DIR", "").strip()
    if override:
        return Path(override)
    home = Path(get_hermes_home())
    for candidate in (home, *home.parents):
        if (candidate / "profiles").is_dir():
            return candidate
    return home


def shared_path() -> Path:
    return _shared_root() / "recipes" / "recipes.json"


# ---------------------------------------------------------------- io

@contextlib.contextmanager
def _file_lock(path: Path):
    lock = path.with_name(path.name + ".lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    with open(lock, "w") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _slug(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")
    return slug or "recipe"


def _read(path: Path) -> dict:
    """The stored document. A missing file is empty; a file that exists but can't be read is an
    error, never "empty": saving over it would wipe everything in it."""
    if not path.exists():
        return {"version": 1, "next_id": 1, "recipes": {}}
    problem = None
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        problem = f"it isn't valid JSON ({exc})"
    except OSError as exc:
        problem = f"it can't be opened ({exc})"
    else:
        if not isinstance(data, dict) or not isinstance(data.get("recipes"), dict):
            problem = "it doesn't have the expected layout"
    if problem:
        raise RecipeError(
            f"The file {path} can't be read: {problem}. Nothing was changed. Tell the user: "
            "it needs fixing by hand or restoring from a backup before it can be used again."
        )
    data.setdefault("next_id", 1)
    return data


def _write(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


# ---------------------------------------------------------------- helpers

def _as_list(value, field: str) -> list:
    """Accept a bare string or a list; blank strings are dropped."""
    if value is None:
        return []
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, (list, tuple)):
        raise RecipeError(f"'{field}' must be a list of strings or a single string.")
    return [str(v).strip() for v in value if str(v).strip()]


def _as_int(value, field: str):
    if value is None:
        return None
    if isinstance(value, bool):
        raise RecipeError(f"'{field}' must be a number of minutes, not true/false.")
    try:
        n = int(value)
    except (TypeError, ValueError):
        raise RecipeError(f"'{field}' must be a whole number of minutes, got {value!r}.")
    if n < 0:
        raise RecipeError(f"'{field}' must not be negative.")
    return n


LIST_LIMIT = 25  # recipes_list shows at most this many; a query narrows a big book down
SUGGESTIONS = 5   # a recipe that isn't found suggests at most this many near matches


def _suggest(text: str, data: dict) -> str:
    """A few titles close to *text*, so a miss never lists the whole (growing) book."""
    import difflib

    titles = [r["title"] for r in data["recipes"].values()]
    lower = {t.lower(): t for t in titles}
    needle = text.lower()
    close = difflib.get_close_matches(needle, list(lower), n=SUGGESTIONS, cutoff=0.5)
    words = [w for w in needle.split() if len(w) > 2]
    for t in sorted(lower):
        if len(close) >= SUGGESTIONS:
            break
        if t not in close and any(w in t for w in words):
            close.append(t)
    if close:
        return "Close matches: " + ", ".join(lower[t] for t in close) + "."
    return "Use recipes_list with a query to find it."


def _resolve(query, data: dict):
    """Resolve a recipe by numeric id or by case-insensitive title."""
    recipes = data["recipes"]
    if not recipes:
        raise RecipeError("The recipe book is empty. Use recipes_add to add one.")
    if isinstance(query, bool):
        raise RecipeError(
            "'recipe' must be a recipe title (case-insensitive) or its numeric id "
            "from recipes_list — not a boolean."
        )
    if isinstance(query, int):
        for slug, rec in recipes.items():
            if rec["id"] == query:
                return slug, rec
        raise RecipeError(f"No recipe with id {query}. Use recipes_list to see ids.")
    text = str(query or "").strip()
    if not text:
        raise RecipeError(
            "'recipe' must be a recipe title (e.g. 'Carbonara') or its numeric id."
        )
    slug = _slug(text)
    if slug in recipes:
        return slug, recipes[slug]
    # exact title match ignoring case, in case slugging mangled punctuation
    needle = text.lower()
    for slug2, rec in recipes.items():
        if rec["title"].strip().lower() == needle:
            return slug2, rec
    if text.lstrip("-").isdigit():  # model sent "3" as a string
        return _resolve(int(text), data)
    raise RecipeError(f"No recipe called '{text}'. {_suggest(text, data)}")


def _full(rec: dict) -> dict:
    out = dict(rec)
    out["ingredients"] = list(rec.get("ingredients", []))
    out["tags"] = list(rec.get("tags", []))
    return out


# editable fields on recipes_edit: (getter type, cleaner)
_EDITABLE = {
    "title": str,
    "ingredients": lambda v, field: _as_list(v, field),
    "method": str,
    "notes": str,
    "tags": lambda v, field: _as_list(v, field),
    "servings": str,
    "prep_minutes": lambda v, field: _as_int(v, field),
    "cook_minutes": lambda v, field: _as_int(v, field),
    "source": str,
    "cuisine": str,
}


# ---------------------------------------------------------------- operations

def add_recipe(
    title: str,
    ingredients=None,
    method: str = "",
    notes: str = "",
    tags=None,
    servings: str = "",
    prep_minutes=None,
    cook_minutes=None,
    source: str = "",
    cuisine: str = "",
) -> dict:
    title = (title or "").strip() if isinstance(title, str) else str(title).strip()
    if not title:
        raise RecipeError("'title' must not be empty.")
    ingredients = _as_list(ingredients, "ingredients")
    tags = _as_list(tags, "tags")
    if not ingredients and not method:
        raise RecipeError(
            "A recipe needs at least ingredients or a method. "
            "Provide 'ingredients' (list of strings) and/or 'method' (text)."
        )
    prep_minutes = _as_int(prep_minutes, "prep_minutes")
    cook_minutes = _as_int(cook_minutes, "cook_minutes")

    with _file_lock(shared_path()):
        data = _read(shared_path())
        slug = _slug(title)
        existing = data["recipes"].get(slug)
        if existing is not None:
            raise RecipeError(
                f"A recipe called '{existing['title']}' already exists "
                "(this book is shared by all profiles). Use recipes_edit to "
                f"change it (id {existing['id']}) or pick a different title."
            )
        now = _now()
        rec = {
            "id": data["next_id"],
            "title": title,
            "ingredients": ingredients,
            "method": (method or "").strip(),
            "notes": (notes or "").strip(),
            "tags": tags,
            "servings": (servings or "").strip(),
            "prep_minutes": prep_minutes,
            "cook_minutes": cook_minutes,
            "source": (source or "").strip(),
            "cuisine": (cuisine or "").strip(),
            "created": now,
            "updated": now,
        }
        data["next_id"] += 1
        data["recipes"][slug] = rec
        _write(shared_path(), data)
    return {"added": _full(rec), "scope": "shared"}


def list_recipes(query: str = "", tag: str = "") -> dict:
    data = _read(shared_path())
    recipes = data["recipes"]
    q = (query or "").strip().lower()
    tag_filter = (tag or "").strip().lower()

    out = []
    for rec in recipes.values():
        if tag_filter and tag_filter not in [t.lower() for t in rec.get("tags", [])]:
            continue
        if q:
            haystack = " ".join(
                [
                    rec.get("title", ""),
                    rec.get("method", ""),
                    rec.get("notes", ""),
                    rec.get("cuisine", ""),
                    rec.get("source", ""),
                    " ".join(rec.get("ingredients", [])),
                    " ".join(rec.get("tags", [])),
                ]
            ).lower()
            if q not in haystack:
                continue
        out.append({"id": rec["id"], "title": rec["title"]})
    out.sort(key=lambda s: s["title"].lower())
    result = {"recipes": out[:LIST_LIMIT], "matches": len(out), "total": len(recipes)}
    if len(out) > LIST_LIMIT:
        result["note"] = (f"Showing {LIST_LIMIT} of {len(out)}. Narrow it down with a query "
                          "(a word from the title or an ingredient) or a tag.")
    return result


def get_recipe(recipe) -> dict:
    data = _read(shared_path())
    slug, rec = _resolve(recipe, data)
    return _full(rec)


def edit_recipe(recipe, **updates) -> dict:
    unknown = [k for k in updates if k not in _EDITABLE]
    if unknown:
        raise RecipeError(
            f"Unknown field(s): {', '.join(unknown)}. Editable fields: "
            f"{', '.join(sorted(_EDITABLE))}."
        )
    changes = {k: v for k, v in updates.items() if v is not None}
    if not changes:
        raise RecipeError(
            "Nothing to change: no field values were provided. "
            "Pass at least one of: " + ", ".join(sorted(_EDITABLE)) + "."
        )

    with _file_lock(shared_path()):
        data = _read(shared_path())
        slug, rec = _resolve(recipe, data)
        new_slug = slug
        if "title" in changes:
            new_title = str(changes["title"]).strip()
            if not new_title:
                raise RecipeError("'title' must not be empty.")
            new_slug = _slug(new_title)
            if new_slug != slug and new_slug in data["recipes"]:
                clash = data["recipes"][new_slug]["title"]
                raise RecipeError(f"A recipe called '{clash}' already exists — cannot rename.")
            changes["title"] = new_title
        for field, value in changes.items():
            cleaner = _EDITABLE[field]
            if field in ("ingredients", "tags"):
                rec[field] = cleaner(value, field)
            elif field in ("prep_minutes", "cook_minutes"):
                rec[field] = cleaner(value, field)
            else:
                rec[field] = str(value).strip() if isinstance(value, str) else value
        if new_slug != slug:
            del data["recipes"][slug]
        data["recipes"][new_slug] = rec
        rec["updated"] = _now()
        _write(shared_path(), data)
    return {"edited": _full(rec), "scope": "shared"}


def remove_recipe(recipe) -> dict:
    with _file_lock(shared_path()):
        data = _read(shared_path())
        slug, rec = _resolve(recipe, data)
        title = rec["title"]
        del data["recipes"][slug]
        _write(shared_path(), data)
    return {
        "removed": title,
        "scope": "shared",
        "note": "removed from the shared recipe book for ALL profiles",
        "remaining": len(data["recipes"]),
    }