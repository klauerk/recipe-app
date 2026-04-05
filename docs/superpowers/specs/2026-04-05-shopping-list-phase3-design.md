# Shopping List (Phase 3) — Design Spec

## Overview

Add shopping list management to the recipe desktop app. Users can maintain multiple named shopping lists, generate lists from meal plan weeks or individual recipes, group items by food category, and check items off while shopping. All state lives in Mealie via its shopping list API — no local persistence.

This phase completes the original three-phase roadmap from `2026-04-01-recipe-desktop-app-design.md`. The deferred Phase 2 items (drag-and-drop between meal slots, weekly summary) remain deferred.

## Scope

**In scope:**
- Multiple shopping lists with create / rename / delete
- Generate list from a meal plan week (with Append / Replace / New-list choice)
- Add a single recipe's ingredients to a list from the recipe detail view
- Manual item entry (free-text, for pantry items not tied to a recipe)
- Check / uncheck items, edit quantity, remove items
- Group items by Mealie food category with an "Other" bucket
- "Clear completed" to bulk-remove checked items

**Out of scope:**
- Drag-and-drop reordering within or between lists
- Quantity merging across recipes with different units
- Offline mode / local queueing
- Sharing lists between users
- Barcode scanning or any mobile-oriented feature

## Architecture

Follows the Phase 2 pattern: one main view + small dedicated dialogs + API methods added to the existing `MealieClient`. No separate model layer; grouping/sorting live as pure functions in the view module so they can be unit-tested without instantiating Qt widgets.

The sidebar "Shopping" button already exists in `main_window.py` (currently disabled, pointing to a "Coming Soon" placeholder `QLabel`). Phase 3 enables the button and swaps the placeholder for the real `ShoppingListView`.

### File Map

| File | Action | Responsibility |
|---|---|---|
| `api/mealie_client.py` | Modify | Shopping list CRUD, item CRUD, `add_recipe_to_list`, `get_foods` for category cache |
| `views/shopping_list_view.py` | Create | Main view: list selector, grouped item display, manual add, Clear completed |
| `views/list_picker_dialog.py` | Create | Modal dialog to pick a target list (reused by recipe detail and meal plan flows) |
| `views/generate_choice_dialog.py` | Create | Modal with Append / Replace / Create-new radio choice |
| `views/meal_plan_view.py` | Modify | Add "Generate Shopping List" button, wire through the two dialogs |
| `views/recipe_detail.py` | Modify | Add "Add to Shopping List" button that opens list picker |
| `views/main_window.py` | Modify | Enable Shopping sidebar button |
| `main.py` | Modify | Wire `ShoppingListView` into the stacked widget |
| `tests/test_mealie_client.py` | Modify | Mocked HTTP tests for new methods |
| `tests/test_shopping_list_view.py` | Create | Pure-function tests for `group_items_by_category` and `sort_within_group` |
| `tests/test_list_picker.py` | Create | Dialog selection tests with mocked client |

## UI

### Shopping List View

```
┌─ Shopping List ────────────────────────────────────┐
│ [Active list ▾ Weekly Groceries]  [+ New List] [⋯] │
│ ─────────────────────────────────────────────────  │
│ [+ Add item manually              ] [Add]          │
│ ─────────────────────────────────────────────────  │
│ Produce                                            │
│   ☐ 2 lbs tomatoes                          [x]    │
│   ☐ 1 bunch cilantro                        [x]    │
│ Dairy                                              │
│   ☐ 1 gal whole milk                        [x]    │
│   ☒ ~~1 lb butter~~                         [x]    │
│ Other                                              │
│   ☐ 1 cup chicken broth, low sodium         [x]    │
│ ─────────────────────────────────────────────────  │
│ 4 remaining · 1 completed       [Clear completed]  │
└────────────────────────────────────────────────────┘
```

- **Top bar:** `QComboBox` of shopping lists, `+ New List` button, `⋯` menu with Rename and Delete actions
- **Manual add row:** `QLineEdit` + Add button → creates a free-text item via `POST /api/households/shopping/items` with `note` populated
- **Body:** `QScrollArea` containing category headers with items beneath; each item row is checkbox + text label + per-item remove `[x]`
- **Checked items:** stay in place within their group, label greyed and strikethrough (CSS via stylesheet), unchecked sorted above checked within each group
- **Footer:** counts of remaining/completed, `Clear completed` button (disabled when no checked items)
- **Empty states:**
  - No shopping lists exist → "No shopping lists yet — click + New List to start."
  - Active list has no items → "This list is empty."

### List Picker Dialog

Simple modal: `QListWidget` of all shopping lists + "Create new list…" option at the bottom. OK / Cancel buttons. Returns the chosen list's id (or triggers a create-new sub-flow that returns the new list's id).

Used in two places:
1. Recipe detail → "Add to Shopping List"
2. Meal plan view → "Generate Shopping List" (feeds into the Generate Choice Dialog when an existing list is picked)

### Generate Choice Dialog

Three radio buttons:
1. **Append to existing list** (default)
2. **Replace existing list** — shows confirmation text: "This will remove all {n} current items."
3. **Create a new list** — text input pre-filled with "Week of {Mon date}"

OK / Cancel. Only shown when an existing list was picked from the List Picker; if the user chose "Create new list…" in the picker, skip this dialog and go straight to creation.

## Data Flow

### Generate from Meal Plan

1. User clicks **Generate Shopping List** button on meal plan view
2. List Picker Dialog opens → user picks an existing list or "Create new list…"
3. If existing list chosen: Generate Choice Dialog opens → user picks Append / Replace / New
4. If Replace: client loops through current items and calls `delete_list_item` for each
5. For each meal-plan entry in the current week with a non-null `recipeId`:
   - Call `add_recipe_to_list(list_id, recipe_id)` — Mealie explodes the recipe's ingredients into list items server-side
6. Navigate to Shopping view with the target list active and items loaded

### Add from Recipe Detail

1. User clicks **Add to Shopping List** on a recipe detail view
2. List Picker Dialog opens → user picks a list or creates a new one
3. Client calls `add_recipe_to_list(list_id, recipe_id)`
4. Status message: "Added to {list name}" (stays in recipe view, doesn't auto-navigate)

### Check / Uncheck an Item

1. User toggles an item's checkbox
2. Client calls `update_list_item(item_id, {checked: true/false, ...})` with the full item payload (Mealie requires full object on PUT)
3. On success: re-apply sort within the group (unchecked → checked), update footer counts
4. On failure: revert the checkbox and show error

### Clear Completed

1. User clicks Clear completed (only enabled when at least one item is checked)
2. Confirmation dialog: "Remove {n} completed items?"
3. On confirm: client loops through checked items and calls `delete_list_item` for each
4. Re-fetch list items to refresh view

### Grouping (pure function, testable)

```python
def group_items_by_category(items, foods_by_id):
    """
    items: list of shopping-list item dicts from Mealie
    foods_by_id: dict mapping food id -> {name, labelId, labelName}
    Returns: dict of category name -> list of items, "Other" key present if any
    items lack a food or label. Keys sorted alphabetically with "Other" last.
    """
```

Rules:
- Item with a `foodId` whose food has a `label` → grouped by that label's name
- Item with a `foodId` whose food has no label, or no `foodId` at all → "Other"
- Items within a group sorted: unchecked first, then checked

## API

### New `MealieClient` Methods

**Endpoint base path:** `/api/households/shopping` (verified at plan-writing time against the live instance; spec document uses `/api/groups/` which is out of date — Phase 2 already confirmed `households` is correct for meal plans. Plan's Task 1 will do a live probe to confirm before implementation).

| Method | HTTP | Path | Notes |
|---|---|---|---|
| `get_shopping_lists()` | GET | `/api/households/shopping/lists` | Paginated; returns list of `{id, name, ...}` |
| `create_shopping_list(name)` | POST | `/api/households/shopping/lists` | Body: `{"name": name}` |
| `rename_shopping_list(list_id, name)` | PUT | `/api/households/shopping/lists/{id}` | Body: full list object with updated name |
| `delete_shopping_list(list_id)` | DELETE | `/api/households/shopping/lists/{id}` | |
| `get_list_items(list_id)` | GET | `/api/households/shopping/items?queryFilter=shoppingListId={id}&perPage=200` | Paginated if >200 |
| `add_list_item(list_id, note, quantity=None, unit=None, food_id=None)` | POST | `/api/households/shopping/items` | For manual entry |
| `add_recipe_to_list(list_id, recipe_id, scale=1)` | POST | `/api/households/shopping/lists/{id}/recipe/{recipe_id}` | Mealie explodes ingredients server-side |
| `update_list_item(item_id, payload)` | PUT | `/api/households/shopping/items/{id}` | Full item object (for check/uncheck and quantity edits) |
| `delete_list_item(item_id)` | DELETE | `/api/households/shopping/items/{id}` | |
| `get_foods()` | GET | `/api/foods?perPage=500` | Cached once per session for grouping |

### Client-Side Composites

- `delete_checked_items(list_id)` — filters items by `checked=true`, loops `delete_list_item`
- `replace_list_with_recipes(list_id, recipe_ids)` — used by the Replace path: delete all, then add each recipe

### Data Loading Strategy

- **Shopping lists collection:** fetched on first entry to Shopping view, refreshed after any list-level mutation
- **Active list items:** fetched on list selection change and after any item mutation
- **Foods map:** fetched once per session when Shopping view is first opened, cached on the `MealieClient` instance; used by the grouping function

## Error Handling

Follows Phase 1/2 patterns:

- **API failures:** `QMessageBox.critical` with error message; view state reverts to pre-action state where possible
- **Endpoint probe failure:** plan will include a fallback probe of `/api/groups/` paths if `/api/households/` returns 404 on the first attempt (defensive; expected to succeed on first try per Phase 2 evidence)
- **Check/uncheck failure:** checkbox visually reverts, error shown
- **Delete list with items:** confirmation dialog shows item count before delete
- **Mid-generate failure:** if one of N `add_recipe_to_list` calls fails, surface which recipe failed, leave partially-built list in place (no auto-rollback — user can decide to Replace or continue)
- **Empty shopping lists collection:** empty-state message prompts user to click New List

## Testing

All tests mocked HTTP (no live Mealie dependency):

**`tests/test_mealie_client.py` additions:**
- `test_get_shopping_lists` — paginated response handling
- `test_create_shopping_list` — POST body shape
- `test_rename_shopping_list`, `test_delete_shopping_list`
- `test_get_list_items_filters_by_list_id` — query parameter
- `test_add_list_item_manual` — free-text note body
- `test_add_recipe_to_list` — endpoint shape
- `test_update_list_item_check_uncheck`
- `test_delete_list_item`
- `test_delete_checked_items_loops` — verifies it only deletes checked items
- `test_get_foods_caches` — second call doesn't re-fetch

**`tests/test_shopping_list_view.py`:**
- `test_group_items_by_category_with_labels`
- `test_group_items_without_food_go_to_other`
- `test_group_items_without_label_go_to_other`
- `test_other_is_last_alphabetically`
- `test_sort_within_group_unchecked_first`
- `test_group_empty_items_returns_empty_dict`

**`tests/test_list_picker.py`:**
- `test_picker_lists_all_shopping_lists`
- `test_picker_returns_selected_list_id`
- `test_picker_create_new_flow_returns_new_id`
- `test_picker_cancel_returns_none`

Final manual smoke-test checklist deferred to the implementation plan's polish task, same pattern as Phase 1/2.

## Deferred

- Drag-and-drop reordering of items
- Quantity merging across recipes with different units/foods
- Recurring / template lists
- Notes attached to individual items
- Sort modes other than category → unchecked-first
