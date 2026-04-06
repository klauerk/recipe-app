# Shopping List (Phase 3) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add shopping list management to the recipe desktop app — multiple named lists, generate from meal plans or individual recipes, grouped display by food category, check/uncheck items, manual entry, clear completed.

**Architecture:** New API client methods talk to `/api/households/shopping/lists` and `/api/households/shopping/items`. A single `GET /lists/{id}` returns the list with all items embedded — no separate items-list call needed. Grouping uses Mealie's multi-purpose labels fetched from `/api/groups/labels`. Pure grouping/sorting functions live in the view module for testability. Two small dialogs (`ListPickerDialog`, `GenerateChoiceDialog`) are reused across the recipe detail and meal plan views. The existing sidebar "Shopping" button gets enabled and its placeholder swapped for the real view.

**Tech Stack:** PySide6, requests, Mealie REST API

**Spec:** `docs/superpowers/specs/2026-04-05-shopping-list-phase3-design.md`

**Project root:** `/mnt/c/Users/krist/onedrive/documents/recipe-app/`

---

## API Reference (verified against live instance)

| Endpoint | Method | Notes |
|---|---|---|
| `/api/households/shopping/lists` | GET | Paginated list of shopping lists. Response: `{items, page, per_page, total, total_pages}` |
| `/api/households/shopping/lists` | POST | Create list. Body: `{"name": "..."}`. Returns created list object |
| `/api/households/shopping/lists/{id}` | GET | Full list with embedded `listItems` array. Item keys: `id, quantity, unit, food, note, display, shoppingListId, checked, position, foodId, labelId, unitId, extras` |
| `/api/households/shopping/lists/{id}` | PUT | Update list (rename). Body: full list object with updated `name` |
| `/api/households/shopping/lists/{id}` | DELETE | Delete list |
| `/api/households/shopping/items` | POST | Add item. Body: `{"shoppingListId": "...", "note": "...", ...}` |
| `/api/households/shopping/items/{id}` | PUT | Update item (check/uncheck). Body: full item object |
| `/api/households/shopping/items/{id}` | DELETE | Delete item |
| `/api/households/shopping/lists/{id}/recipe/{recipe_id}` | POST | Add recipe's ingredients as items (Mealie explodes server-side) |
| `/api/groups/labels` | GET | Multi-purpose labels for grouping. Item keys: `id, name, color, groupId` |
| `/api/foods` | GET | Foods with `labelId` for mapping food → label category. **Not needed** — items carry `labelId` directly |

**Note on pagination:** All paginated endpoints use snake_case keys: `page`, `per_page`, `total`, `total_pages` (not camelCase — verified in Phase 2).

**Note on item display:** The `display` field is a human-readable string like `"1 1 cup milk"`. The `note` field is the raw text entered by the user or extracted from a recipe.

**Note on labels:** Currently 0 of 100 items have labels assigned. 18 labels exist (Sweets, Spices, Meat Products, etc.). Grouping will work but most items will fall into "Other" — the UI handles this gracefully.

---

## File Map

| File | Action | Responsibility |
|---|---|---|
| `api/mealie_client.py` | Modify | Add shopping list CRUD, item CRUD, add-recipe-to-list, get-labels |
| `views/shopping_list_view.py` | Create | Main view with list selector, grouped items, manual add, clear completed |
| `views/list_picker_dialog.py` | Create | Modal to choose target shopping list |
| `views/generate_choice_dialog.py` | Create | Modal with Append / Replace / Create-new options |
| `views/recipe_detail.py` | Modify | Add "Add to Shopping List" button |
| `views/meal_plan_view.py` | Modify | Add "Generate Shopping List" button |
| `views/main_window.py` | Modify | Enable Shopping sidebar button (remove `setEnabled(False)` on line 48) |
| `main.py` | Modify | Wire ShoppingListView, connect signals for add-to-list and generate flows |
| `tests/test_mealie_client.py` | Modify | Tests for new API methods |
| `tests/test_shopping_list_view.py` | Create | Tests for grouping/sorting pure functions |
| `tests/test_list_picker.py` | Create | Tests for dialog selection logic |

---

### Task 1: API Client — Shopping List Methods

Add all new `MealieClient` methods for shopping lists, items, labels, and add-recipe-to-list. TDD with mocked HTTP.

**Files:**
- Modify: `api/mealie_client.py:185+`
- Modify: `tests/test_mealie_client.py`

- [ ] **Step 1: Write failing tests for shopping list CRUD**

Add these tests to `tests/test_mealie_client.py` inside the `TestMealieClient` class:

```python
    def test_get_shopping_lists(self):
        with patch("api.mealie_client.requests.Session") as MockSession:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = {
                "page": 1, "per_page": 50, "total": 2, "total_pages": 1,
                "items": [
                    {"id": "list-1", "name": "Weekly Groceries"},
                    {"id": "list-2", "name": "Costco Run"},
                ],
            }
            MockSession.return_value.get.return_value = mock_resp
            client = MealieClient("http://localhost:3000", "fake-token")
            lists = client.get_shopping_lists()
            self.assertEqual(len(lists), 2)
            self.assertEqual(lists[0]["name"], "Weekly Groceries")

    def test_get_shopping_list_detail(self):
        with patch("api.mealie_client.requests.Session") as MockSession:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = {
                "id": "list-1", "name": "Weekly Groceries",
                "listItems": [
                    {"id": "item-1", "display": "2 lbs tomatoes", "checked": False, "labelId": None},
                    {"id": "item-2", "display": "1 gal milk", "checked": True, "labelId": "lbl-dairy"},
                ],
            }
            MockSession.return_value.get.return_value = mock_resp
            client = MealieClient("http://localhost:3000", "fake-token")
            data = client.get_shopping_list("list-1")
            self.assertEqual(data["name"], "Weekly Groceries")
            self.assertEqual(len(data["listItems"]), 2)

    def test_create_shopping_list(self):
        with patch("api.mealie_client.requests.Session") as MockSession:
            mock_resp = MagicMock()
            mock_resp.status_code = 201
            mock_resp.json.return_value = {"id": "new-list", "name": "Party"}
            MockSession.return_value.post.return_value = mock_resp
            client = MealieClient("http://localhost:3000", "fake-token")
            result = client.create_shopping_list("Party")
            self.assertEqual(result["id"], "new-list")

    def test_delete_shopping_list(self):
        with patch("api.mealie_client.requests.Session") as MockSession:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            MockSession.return_value.delete.return_value = mock_resp
            client = MealieClient("http://localhost:3000", "fake-token")
            client.delete_shopping_list("list-1")  # Should not raise

    def test_add_list_item(self):
        with patch("api.mealie_client.requests.Session") as MockSession:
            mock_resp = MagicMock()
            mock_resp.status_code = 201
            mock_resp.json.return_value = {"id": "item-new", "note": "bread", "checked": False}
            MockSession.return_value.post.return_value = mock_resp
            client = MealieClient("http://localhost:3000", "fake-token")
            result = client.add_list_item("list-1", "bread")
            self.assertEqual(result["note"], "bread")

    def test_update_list_item(self):
        with patch("api.mealie_client.requests.Session") as MockSession:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = {"id": "item-1", "checked": True}
            MockSession.return_value.put.return_value = mock_resp
            client = MealieClient("http://localhost:3000", "fake-token")
            result = client.update_list_item("item-1", {"id": "item-1", "checked": True})
            self.assertEqual(result["checked"], True)

    def test_delete_list_item(self):
        with patch("api.mealie_client.requests.Session") as MockSession:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            MockSession.return_value.delete.return_value = mock_resp
            client = MealieClient("http://localhost:3000", "fake-token")
            client.delete_list_item("item-1")  # Should not raise

    def test_add_recipe_to_list(self):
        with patch("api.mealie_client.requests.Session") as MockSession:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = {}
            MockSession.return_value.post.return_value = mock_resp
            client = MealieClient("http://localhost:3000", "fake-token")
            client.add_recipe_to_list("list-1", "recipe-uuid")  # Should not raise
            MockSession.return_value.post.assert_called_once()
            call_url = MockSession.return_value.post.call_args[0][0]
            self.assertIn("list-1/recipe/recipe-uuid", call_url)

    def test_get_labels(self):
        with patch("api.mealie_client.requests.Session") as MockSession:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = {
                "page": 1, "per_page": 500, "total": 2, "total_pages": 1,
                "items": [
                    {"id": "lbl-1", "name": "Produce"},
                    {"id": "lbl-2", "name": "Dairy"},
                ],
            }
            MockSession.return_value.get.return_value = mock_resp
            client = MealieClient("http://localhost:3000", "fake-token")
            labels = client.get_labels()
            self.assertEqual(len(labels), 2)
            self.assertEqual(labels[0]["name"], "Produce")

    def test_delete_checked_items(self):
        with patch("api.mealie_client.requests.Session") as MockSession:
            list_resp = MagicMock()
            list_resp.status_code = 200
            list_resp.json.return_value = {
                "id": "list-1", "name": "Test",
                "listItems": [
                    {"id": "item-1", "checked": True},
                    {"id": "item-2", "checked": False},
                    {"id": "item-3", "checked": True},
                ],
            }
            delete_resp = MagicMock()
            delete_resp.status_code = 200
            MockSession.return_value.get.return_value = list_resp
            MockSession.return_value.delete.return_value = delete_resp
            client = MealieClient("http://localhost:3000", "fake-token")
            count = client.delete_checked_items("list-1")
            self.assertEqual(count, 2)
            self.assertEqual(MockSession.return_value.delete.call_count, 2)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /mnt/c/Users/krist/onedrive/documents/recipe-app && python3 -m pytest tests/test_mealie_client.py -v --tb=short 2>&1 | tail -20`
Expected: 11 new tests FAIL with `AttributeError: 'MealieClient' object has no attribute ...`

- [ ] **Step 3: Implement all shopping list methods in MealieClient**

Append to `api/mealie_client.py` after the `delete_mealplan_entry` method (line 184):

```python
    # === Shopping Lists ===

    def get_shopping_lists(self) -> list[dict]:
        """Fetch all shopping lists."""
        resp = self.session.get(
            f"{self.base_url}/api/households/shopping/lists",
            params={"perPage": 100},
            timeout=self.TIMEOUT,
        )
        self._check_auth(resp)
        if resp.status_code != 200:
            raise MealieApiError(f"Failed to fetch shopping lists: {resp.status_code}")
        return resp.json()["items"]

    def get_shopping_list(self, list_id: str) -> dict:
        """Fetch a single shopping list with all items embedded in listItems."""
        resp = self.session.get(
            f"{self.base_url}/api/households/shopping/lists/{list_id}",
            timeout=self.TIMEOUT,
        )
        self._check_auth(resp)
        if resp.status_code != 200:
            raise MealieApiError(f"Failed to fetch shopping list: {resp.status_code}")
        return resp.json()

    def create_shopping_list(self, name: str) -> dict:
        """Create a new shopping list. Returns the created list."""
        resp = self.session.post(
            f"{self.base_url}/api/households/shopping/lists",
            json={"name": name},
            timeout=self.TIMEOUT,
        )
        self._check_auth(resp)
        if resp.status_code != 201:
            raise MealieApiError(f"Failed to create shopping list: {resp.status_code}")
        return resp.json()

    def rename_shopping_list(self, list_id: str, name: str) -> None:
        """Rename a shopping list. Fetches current, updates name, PUTs full object."""
        current = self.get_shopping_list(list_id)
        current["name"] = name
        resp = self.session.put(
            f"{self.base_url}/api/households/shopping/lists/{list_id}",
            json=current,
            timeout=self.TIMEOUT,
        )
        self._check_auth(resp)
        if resp.status_code != 200:
            raise MealieApiError(f"Failed to rename shopping list: {resp.status_code}")

    def delete_shopping_list(self, list_id: str) -> None:
        """Delete a shopping list."""
        resp = self.session.delete(
            f"{self.base_url}/api/households/shopping/lists/{list_id}",
            timeout=self.TIMEOUT,
        )
        self._check_auth(resp)
        if resp.status_code != 200:
            raise MealieApiError(f"Failed to delete shopping list: {resp.status_code}")

    def add_list_item(self, list_id: str, note: str) -> dict:
        """Add a free-text item to a shopping list. Returns the created item."""
        resp = self.session.post(
            f"{self.base_url}/api/households/shopping/items",
            json={"shoppingListId": list_id, "note": note},
            timeout=self.TIMEOUT,
        )
        self._check_auth(resp)
        if resp.status_code != 201:
            raise MealieApiError(f"Failed to add list item: {resp.status_code}")
        return resp.json()

    def update_list_item(self, item_id: str, payload: dict) -> dict:
        """Update a shopping list item (check/uncheck, edit). Returns updated item."""
        resp = self.session.put(
            f"{self.base_url}/api/households/shopping/items/{item_id}",
            json=payload,
            timeout=self.TIMEOUT,
        )
        self._check_auth(resp)
        if resp.status_code != 200:
            raise MealieApiError(f"Failed to update list item: {resp.status_code}")
        return resp.json()

    def delete_list_item(self, item_id: str) -> None:
        """Delete a shopping list item."""
        resp = self.session.delete(
            f"{self.base_url}/api/households/shopping/items/{item_id}",
            timeout=self.TIMEOUT,
        )
        self._check_auth(resp)
        if resp.status_code != 200:
            raise MealieApiError(f"Failed to delete list item: {resp.status_code}")

    def add_recipe_to_list(self, list_id: str, recipe_id: str) -> None:
        """Add a recipe's ingredients to a shopping list (Mealie explodes server-side)."""
        resp = self.session.post(
            f"{self.base_url}/api/households/shopping/lists/{list_id}/recipe/{recipe_id}",
            timeout=self.TIMEOUT,
        )
        self._check_auth(resp)
        if resp.status_code not in (200, 201):
            raise MealieApiError(f"Failed to add recipe to shopping list: {resp.status_code}")

    def get_labels(self) -> list[dict]:
        """Fetch all multi-purpose labels (used for shopping item grouping)."""
        resp = self.session.get(
            f"{self.base_url}/api/groups/labels",
            params={"perPage": 500},
            timeout=self.TIMEOUT,
        )
        self._check_auth(resp)
        if resp.status_code != 200:
            raise MealieApiError(f"Failed to fetch labels: {resp.status_code}")
        return resp.json()["items"]

    def delete_checked_items(self, list_id: str) -> int:
        """Delete all checked items from a shopping list. Returns count deleted."""
        data = self.get_shopping_list(list_id)
        checked = [item for item in data["listItems"] if item.get("checked")]
        for item in checked:
            self.delete_list_item(item["id"])
        return len(checked)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /mnt/c/Users/krist/onedrive/documents/recipe-app && python3 -m pytest tests/test_mealie_client.py -v --tb=short 2>&1 | tail -25`
Expected: All tests PASS (24 existing + 11 new = 35 total)

- [ ] **Step 5: Commit**

```bash
cd /mnt/c/Users/krist/onedrive/documents/recipe-app
git add api/mealie_client.py tests/test_mealie_client.py
git commit -m "feat: add shopping list API methods to MealieClient"
```

---

### Task 2: Grouping and Sorting Pure Functions

TDD for the `group_items_by_category` and `sort_within_group` functions that live in the view module but are testable without Qt.

**Files:**
- Create: `views/shopping_list_view.py` (just the pure functions for now)
- Create: `tests/test_shopping_list_view.py`

- [ ] **Step 1: Write failing tests for grouping/sorting functions**

Create `tests/test_shopping_list_view.py`:

```python
import unittest
from views.shopping_list_view import group_items_by_category, sort_within_group


class TestGroupItemsByCategory(unittest.TestCase):

    def test_items_with_labels_grouped(self):
        items = [
            {"id": "1", "display": "tomatoes", "labelId": "lbl-produce", "checked": False},
            {"id": "2", "display": "milk", "labelId": "lbl-dairy", "checked": False},
            {"id": "3", "display": "lettuce", "labelId": "lbl-produce", "checked": False},
        ]
        labels_by_id = {
            "lbl-produce": "Produce",
            "lbl-dairy": "Dairy",
        }
        groups = group_items_by_category(items, labels_by_id)
        self.assertIn("Produce", groups)
        self.assertIn("Dairy", groups)
        self.assertEqual(len(groups["Produce"]), 2)
        self.assertEqual(len(groups["Dairy"]), 1)

    def test_items_without_label_go_to_other(self):
        items = [
            {"id": "1", "display": "mystery item", "labelId": None, "checked": False},
            {"id": "2", "display": "bulk spice", "labelId": "lbl-unknown", "checked": False},
        ]
        labels_by_id = {}  # No matching labels
        groups = group_items_by_category(items, labels_by_id)
        self.assertIn("Other", groups)
        self.assertEqual(len(groups["Other"]), 2)

    def test_other_is_last(self):
        items = [
            {"id": "1", "display": "tomatoes", "labelId": "lbl-produce", "checked": False},
            {"id": "2", "display": "stuff", "labelId": None, "checked": False},
            {"id": "3", "display": "milk", "labelId": "lbl-dairy", "checked": False},
        ]
        labels_by_id = {"lbl-produce": "Produce", "lbl-dairy": "Dairy"}
        groups = group_items_by_category(items, labels_by_id)
        keys = list(groups.keys())
        self.assertEqual(keys[-1], "Other")
        # Other categories sorted alphabetically
        self.assertEqual(keys[:-1], sorted(keys[:-1]))

    def test_empty_items_returns_empty_dict(self):
        groups = group_items_by_category([], {})
        self.assertEqual(groups, {})

    def test_mixed_labeled_and_unlabeled(self):
        items = [
            {"id": "1", "display": "carrots", "labelId": "lbl-produce", "checked": False},
            {"id": "2", "display": "random thing", "labelId": None, "checked": False},
        ]
        labels_by_id = {"lbl-produce": "Produce"}
        groups = group_items_by_category(items, labels_by_id)
        self.assertEqual(len(groups["Produce"]), 1)
        self.assertEqual(len(groups["Other"]), 1)


class TestSortWithinGroup(unittest.TestCase):

    def test_unchecked_before_checked(self):
        items = [
            {"id": "1", "display": "milk", "checked": True},
            {"id": "2", "display": "bread", "checked": False},
            {"id": "3", "display": "eggs", "checked": False},
        ]
        sorted_items = sort_within_group(items)
        self.assertFalse(sorted_items[0]["checked"])
        self.assertFalse(sorted_items[1]["checked"])
        self.assertTrue(sorted_items[2]["checked"])

    def test_all_unchecked_preserves_order(self):
        items = [
            {"id": "1", "display": "a", "checked": False},
            {"id": "2", "display": "b", "checked": False},
        ]
        sorted_items = sort_within_group(items)
        self.assertEqual(sorted_items[0]["id"], "1")
        self.assertEqual(sorted_items[1]["id"], "2")

    def test_empty_list(self):
        self.assertEqual(sort_within_group([]), [])
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /mnt/c/Users/krist/onedrive/documents/recipe-app && python3 -m pytest tests/test_shopping_list_view.py -v --tb=short 2>&1 | tail -15`
Expected: FAIL with `ImportError: cannot import name 'group_items_by_category'`

- [ ] **Step 3: Implement the pure functions at the top of shopping_list_view.py**

Create `views/shopping_list_view.py` with just the pure functions for now (the widget class will be added in Task 5):

```python
from collections import OrderedDict


def group_items_by_category(items: list[dict], labels_by_id: dict[str, str]) -> OrderedDict:
    """Group shopping list items by label category.

    Args:
        items: list of shopping-list item dicts from Mealie
        labels_by_id: dict mapping label id -> label name

    Returns:
        OrderedDict of category name -> list of items.
        Categories sorted alphabetically with "Other" last.
    """
    if not items:
        return OrderedDict()

    groups: dict[str, list[dict]] = {}
    for item in items:
        label_id = item.get("labelId")
        category = labels_by_id.get(label_id, "Other") if label_id else "Other"
        groups.setdefault(category, []).append(item)

    # Sort: alphabetical categories, "Other" pinned last
    result = OrderedDict()
    for key in sorted(k for k in groups if k != "Other"):
        result[key] = sort_within_group(groups[key])
    if "Other" in groups:
        result["Other"] = sort_within_group(groups["Other"])
    return result


def sort_within_group(items: list[dict]) -> list[dict]:
    """Sort items within a group: unchecked first, then checked. Stable sort preserves relative order."""
    return sorted(items, key=lambda item: item.get("checked", False))
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /mnt/c/Users/krist/onedrive/documents/recipe-app && python3 -m pytest tests/test_shopping_list_view.py -v --tb=short 2>&1 | tail -15`
Expected: All 8 tests PASS

- [ ] **Step 5: Commit**

```bash
cd /mnt/c/Users/krist/onedrive/documents/recipe-app
git add views/shopping_list_view.py tests/test_shopping_list_view.py
git commit -m "feat: add shopping list grouping and sorting functions"
```

---

### Task 3: List Picker Dialog

Modal dialog for choosing a target shopping list. Reused by recipe detail ("Add to Shopping List") and meal plan ("Generate Shopping List") flows.

**Files:**
- Create: `views/list_picker_dialog.py`
- Create: `tests/test_list_picker.py`

- [ ] **Step 1: Write failing tests for list picker dialog**

Create `tests/test_list_picker.py`:

```python
import unittest
from unittest.mock import MagicMock, patch
from PySide6.QtWidgets import QApplication

# Ensure QApplication exists for widget tests
app = QApplication.instance() or QApplication([])

from views.list_picker_dialog import ListPickerDialog


class TestListPickerDialog(unittest.TestCase):

    def test_populates_lists(self):
        lists = [
            {"id": "list-1", "name": "Weekly Groceries"},
            {"id": "list-2", "name": "Costco Run"},
        ]
        dialog = ListPickerDialog(lists)
        # List widget should have 3 items: 2 lists + "Create new list..."
        self.assertEqual(dialog.list_widget.count(), 3)
        self.assertEqual(dialog.list_widget.item(0).text(), "Weekly Groceries")
        self.assertEqual(dialog.list_widget.item(1).text(), "Costco Run")
        self.assertEqual(dialog.list_widget.item(2).text(), "+ Create new list...")

    def test_selected_list_returns_id(self):
        lists = [{"id": "list-1", "name": "Weekly Groceries"}]
        dialog = ListPickerDialog(lists)
        dialog.list_widget.setCurrentRow(0)
        self.assertEqual(dialog.selected_list_id(), "list-1")

    def test_create_new_selected(self):
        lists = [{"id": "list-1", "name": "Weekly Groceries"}]
        dialog = ListPickerDialog(lists)
        dialog.list_widget.setCurrentRow(1)  # "Create new list..." row
        self.assertTrue(dialog.is_create_new())

    def test_empty_lists_only_shows_create(self):
        dialog = ListPickerDialog([])
        self.assertEqual(dialog.list_widget.count(), 1)
        self.assertEqual(dialog.list_widget.item(0).text(), "+ Create new list...")
        self.assertTrue(dialog.is_create_new())
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /mnt/c/Users/krist/onedrive/documents/recipe-app && python3 -m pytest tests/test_list_picker.py -v --tb=short 2>&1 | tail -10`
Expected: FAIL with `ImportError: cannot import name 'ListPickerDialog'`

- [ ] **Step 3: Implement ListPickerDialog**

Create `views/list_picker_dialog.py`:

```python
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel, QListWidget, QListWidgetItem,
    QDialogButtonBox, QInputDialog,
)
from PySide6.QtCore import Qt


CREATE_NEW_SENTINEL = "__create_new__"


class ListPickerDialog(QDialog):
    """Modal dialog to pick a target shopping list or create a new one."""

    def __init__(self, shopping_lists: list[dict], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Choose Shopping List")
        self.setMinimumWidth(300)
        self.setMinimumHeight(200)
        self._lists = shopping_lists

        layout = QVBoxLayout(self)

        label = QLabel("Select a shopping list:")
        layout.addWidget(label)

        self.list_widget = QListWidget()
        for sl in shopping_lists:
            item = QListWidgetItem(sl["name"])
            item.setData(Qt.ItemDataRole.UserRole, sl["id"])
            self.list_widget.addItem(item)

        # "Create new list..." option at the bottom
        create_item = QListWidgetItem("+ Create new list...")
        create_item.setData(Qt.ItemDataRole.UserRole, CREATE_NEW_SENTINEL)
        self.list_widget.addItem(create_item)

        # Select first item by default
        self.list_widget.setCurrentRow(0)
        layout.addWidget(self.list_widget)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.list_widget.itemDoubleClicked.connect(self.accept)

    def selected_list_id(self) -> str | None:
        """Return the selected list's ID, or None if nothing selected."""
        item = self.list_widget.currentItem()
        if item is None:
            return None
        value = item.data(Qt.ItemDataRole.UserRole)
        return None if value == CREATE_NEW_SENTINEL else value

    def is_create_new(self) -> bool:
        """Return True if the user selected 'Create new list...'."""
        item = self.list_widget.currentItem()
        if item is None:
            return False
        return item.data(Qt.ItemDataRole.UserRole) == CREATE_NEW_SENTINEL
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /mnt/c/Users/krist/onedrive/documents/recipe-app && python3 -m pytest tests/test_list_picker.py -v --tb=short 2>&1 | tail -10`
Expected: All 4 tests PASS

- [ ] **Step 5: Commit**

```bash
cd /mnt/c/Users/krist/onedrive/documents/recipe-app
git add views/list_picker_dialog.py tests/test_list_picker.py
git commit -m "feat: add list picker dialog for shopping list selection"
```

---

### Task 4: Generate Choice Dialog

Modal dialog with Append / Replace / Create-new radio buttons. Shown after the list picker when generating a shopping list from a meal plan.

**Files:**
- Create: `views/generate_choice_dialog.py`

- [ ] **Step 1: Create GenerateChoiceDialog**

Create `views/generate_choice_dialog.py`:

```python
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel, QRadioButton, QDialogButtonBox,
    QLineEdit, QHBoxLayout,
)


class GenerateChoiceDialog(QDialog):
    """Dialog asking how to handle adding recipes to an existing shopping list."""

    APPEND = "append"
    REPLACE = "replace"
    CREATE_NEW = "create_new"

    def __init__(self, existing_item_count: int = 0,
                 default_new_name: str = "", parent=None):
        super().__init__(parent)
        self.setWindowTitle("Generate Shopping List")
        self.setMinimumWidth(350)

        layout = QVBoxLayout(self)

        layout.addWidget(QLabel("How would you like to add these recipes?"))

        self.radio_append = QRadioButton("Append to existing list")
        self.radio_append.setChecked(True)
        layout.addWidget(self.radio_append)

        replace_text = "Replace existing list"
        if existing_item_count > 0:
            replace_text += f" (removes {existing_item_count} current items)"
        self.radio_replace = QRadioButton(replace_text)
        layout.addWidget(self.radio_replace)

        self.radio_create = QRadioButton("Create a new list:")
        layout.addWidget(self.radio_create)

        # Name input for new list, enabled only when create-new is selected
        name_row = QHBoxLayout()
        name_row.addSpacing(24)
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("List name")
        self.name_input.setText(default_new_name)
        self.name_input.setEnabled(False)
        name_row.addWidget(self.name_input)
        layout.addLayout(name_row)

        self.radio_create.toggled.connect(self.name_input.setEnabled)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def chosen_action(self) -> str:
        """Return APPEND, REPLACE, or CREATE_NEW."""
        if self.radio_replace.isChecked():
            return self.REPLACE
        if self.radio_create.isChecked():
            return self.CREATE_NEW
        return self.APPEND

    def new_list_name(self) -> str:
        """Return the name entered for a new list (only relevant if CREATE_NEW chosen)."""
        return self.name_input.text().strip()
```

- [ ] **Step 2: Verify import**

Run: `cd /mnt/c/Users/krist/onedrive/documents/recipe-app && python3 -c "from views.generate_choice_dialog import GenerateChoiceDialog; print('OK')"`
Expected: `OK`

- [ ] **Step 3: Commit**

```bash
cd /mnt/c/Users/krist/onedrive/documents/recipe-app
git add views/generate_choice_dialog.py
git commit -m "feat: add generate choice dialog for shopping list creation mode"
```

---

### Task 5: Shopping List View

The main shopping list view with list selector dropdown, grouped item display, manual add, check/uncheck, per-item remove, and clear-completed.

**Files:**
- Modify: `views/shopping_list_view.py` (add the `ShoppingListView` widget class below the existing pure functions)

- [ ] **Step 1: Implement ShoppingListView widget**

Append to `views/shopping_list_view.py` after the existing `sort_within_group` function:

```python
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QLineEdit, QScrollArea, QCheckBox, QFrame,
    QMessageBox, QInputDialog, QMenu,
)
from PySide6.QtCore import Qt, Signal


class ShoppingListView(QWidget):
    """Main shopping list view with list selector, grouped items, and manual add."""

    add_to_list_requested = Signal()  # Emitted when external flows need to refresh

    def __init__(self, mealie_client=None, parent=None):
        super().__init__(parent)
        self.client = mealie_client
        self._labels_by_id = {}  # label_id -> label_name, cached per session
        self._labels_loaded = False
        self._current_list_data = None  # Full list dict with listItems

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)

        # Title
        title = QLabel("Shopping List")
        title.setStyleSheet("font-size: 24px; font-weight: bold;")
        layout.addWidget(title)

        # Top bar: list selector + new list + menu
        top_bar = QHBoxLayout()
        self.list_combo = QComboBox()
        self.list_combo.setMinimumWidth(200)
        top_bar.addWidget(self.list_combo)

        self.new_list_btn = QPushButton("+ New List")
        top_bar.addWidget(self.new_list_btn)

        self.menu_btn = QPushButton("\u22EF")  # ⋯
        self.menu_btn.setFixedWidth(36)
        self.list_menu = QMenu()
        self.action_rename = self.list_menu.addAction("Rename")
        self.action_delete = self.list_menu.addAction("Delete")
        self.action_delete.setStyleSheet("color: red;")
        self.menu_btn.setMenu(self.list_menu)
        top_bar.addWidget(self.menu_btn)

        top_bar.addStretch()
        layout.addLayout(top_bar)

        # Separator
        sep1 = QFrame()
        sep1.setFrameShape(QFrame.Shape.HLine)
        layout.addWidget(sep1)

        # Manual add row
        add_row = QHBoxLayout()
        self.add_input = QLineEdit()
        self.add_input.setPlaceholderText("+ Add item manually")
        add_row.addWidget(self.add_input)
        self.add_btn = QPushButton("Add")
        add_row.addWidget(self.add_btn)
        layout.addLayout(add_row)

        # Separator
        sep2 = QFrame()
        sep2.setFrameShape(QFrame.Shape.HLine)
        layout.addWidget(sep2)

        # Scrollable item area
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll_content = QWidget()
        self.items_layout = QVBoxLayout(self.scroll_content)
        self.items_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.scroll.setWidget(self.scroll_content)
        layout.addWidget(self.scroll, 1)

        # Empty state label (shown when no lists or no items)
        self.empty_label = QLabel()
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setStyleSheet("color: #888; font-size: 14px; padding: 40px;")
        self.items_layout.addWidget(self.empty_label)
        self.empty_label.hide()

        # Footer
        footer = QHBoxLayout()
        self.counts_label = QLabel("")
        footer.addWidget(self.counts_label)
        footer.addStretch()
        self.clear_btn = QPushButton("Clear completed")
        self.clear_btn.setEnabled(False)
        footer.addWidget(self.clear_btn)
        layout.addLayout(footer)

        # Connect signals
        self.list_combo.currentIndexChanged.connect(self._on_list_selected)
        self.new_list_btn.clicked.connect(self._create_new_list)
        self.action_rename.triggered.connect(self._rename_list)
        self.action_delete.triggered.connect(self._delete_list)
        self.add_btn.clicked.connect(self._add_manual_item)
        self.add_input.returnPressed.connect(self._add_manual_item)
        self.clear_btn.clicked.connect(self._clear_completed)

    def load_lists(self):
        """Fetch all shopping lists and populate the combo box."""
        if not self.client:
            return
        try:
            lists = self.client.get_shopping_lists()
            self._load_labels_if_needed()
            self.list_combo.blockSignals(True)
            current_id = self.list_combo.currentData()
            self.list_combo.clear()
            for sl in lists:
                self.list_combo.addItem(sl["name"], sl["id"])
            # Restore previous selection if it still exists
            if current_id:
                idx = self.list_combo.findData(current_id)
                if idx >= 0:
                    self.list_combo.setCurrentIndex(idx)
            self.list_combo.blockSignals(False)

            if self.list_combo.count() == 0:
                self._show_empty_state("No shopping lists yet \u2014 click + New List to start.")
                self._update_footer(0, 0)
            else:
                self._on_list_selected()
        except Exception as e:
            QMessageBox.critical(self, "Load Failed", str(e))

    def select_list(self, list_id: str):
        """Set the active list by ID (used by external flows after adding items)."""
        idx = self.list_combo.findData(list_id)
        if idx >= 0:
            self.list_combo.setCurrentIndex(idx)
        else:
            self.load_lists()
            idx = self.list_combo.findData(list_id)
            if idx >= 0:
                self.list_combo.setCurrentIndex(idx)

    def _load_labels_if_needed(self):
        """Fetch labels once per session for grouping."""
        if self._labels_loaded or not self.client:
            return
        try:
            labels = self.client.get_labels()
            self._labels_by_id = {lb["id"]: lb["name"] for lb in labels}
            self._labels_loaded = True
        except Exception:
            self._labels_by_id = {}

    def _on_list_selected(self, index=None):
        """Load and display items for the selected list."""
        list_id = self.list_combo.currentData()
        if not list_id or not self.client:
            return
        try:
            self._current_list_data = self.client.get_shopping_list(list_id)
            self._render_items()
        except Exception as e:
            QMessageBox.critical(self, "Load Failed", str(e))

    def _render_items(self):
        """Render grouped items into the scroll area."""
        # Clear existing items
        while self.items_layout.count():
            child = self.items_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        if not self._current_list_data:
            return

        items = self._current_list_data.get("listItems", [])
        if not items:
            self._show_empty_state("This list is empty.")
            self._update_footer(0, 0)
            return

        groups = group_items_by_category(items, self._labels_by_id)

        for category, group_items in groups.items():
            # Category header
            header = QLabel(category)
            header.setStyleSheet(
                "font-weight: bold; color: #1565c0; background: #e3f2fd; "
                "padding: 4px 8px; border-radius: 4px; margin-top: 8px;"
            )
            self.items_layout.addWidget(header)

            for item in group_items:
                row = self._create_item_row(item)
                self.items_layout.addWidget(row)

        self.items_layout.addStretch()

        checked = sum(1 for i in items if i.get("checked"))
        remaining = len(items) - checked
        self._update_footer(remaining, checked)

    def _create_item_row(self, item: dict) -> QWidget:
        """Create a single item row with checkbox, label, and remove button."""
        row = QWidget()
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(16, 2, 4, 2)

        checkbox = QCheckBox()
        checkbox.setChecked(item.get("checked", False))
        row_layout.addWidget(checkbox)

        display_text = item.get("display") or item.get("note") or ""
        label = QLabel(display_text)
        label.setStyleSheet("color: #212121; background: transparent;")
        if item.get("checked"):
            label.setStyleSheet(
                "color: #999; text-decoration: line-through; background: transparent;"
            )
        row_layout.addWidget(label, 1)

        remove_btn = QPushButton("\u00D7")  # ×
        remove_btn.setFixedWidth(28)
        remove_btn.setFixedHeight(28)
        remove_btn.setStyleSheet("color: red; border: none; font-size: 16px;")
        row_layout.addWidget(remove_btn)

        item_id = item["id"]
        checkbox.toggled.connect(lambda checked, iid=item_id, itm=item: self._toggle_item(iid, itm, checked))
        remove_btn.clicked.connect(lambda _, iid=item_id: self._remove_item(iid))

        return row

    def _toggle_item(self, item_id: str, item: dict, checked: bool):
        """Check or uncheck an item via API."""
        if not self.client:
            return
        try:
            payload = dict(item)
            payload["checked"] = checked
            self.client.update_list_item(item_id, payload)
            self._on_list_selected()  # Refresh to re-sort
        except Exception as e:
            QMessageBox.critical(self, "Update Failed", str(e))
            self._on_list_selected()  # Revert visual state

    def _remove_item(self, item_id: str):
        """Delete a single item."""
        if not self.client:
            return
        try:
            self.client.delete_list_item(item_id)
            self._on_list_selected()
        except Exception as e:
            QMessageBox.critical(self, "Delete Failed", str(e))

    def _add_manual_item(self):
        """Add a free-text item to the active list."""
        text = self.add_input.text().strip()
        if not text or not self.client:
            return
        list_id = self.list_combo.currentData()
        if not list_id:
            return
        try:
            self.client.add_list_item(list_id, text)
            self.add_input.clear()
            self._on_list_selected()
        except Exception as e:
            QMessageBox.critical(self, "Add Failed", str(e))

    def _create_new_list(self):
        """Prompt for a name and create a new shopping list."""
        name, ok = QInputDialog.getText(self, "New Shopping List", "List name:")
        if not ok or not name.strip():
            return
        if not self.client:
            return
        try:
            new_list = self.client.create_shopping_list(name.strip())
            self.load_lists()
            self.select_list(new_list["id"])
        except Exception as e:
            QMessageBox.critical(self, "Create Failed", str(e))

    def _rename_list(self):
        """Rename the active shopping list."""
        list_id = self.list_combo.currentData()
        current_name = self.list_combo.currentText()
        if not list_id or not self.client:
            return
        name, ok = QInputDialog.getText(
            self, "Rename Shopping List", "New name:", text=current_name
        )
        if not ok or not name.strip():
            return
        try:
            self.client.rename_shopping_list(list_id, name.strip())
            self.load_lists()
        except Exception as e:
            QMessageBox.critical(self, "Rename Failed", str(e))

    def _delete_list(self):
        """Delete the active shopping list after confirmation."""
        list_id = self.list_combo.currentData()
        list_name = self.list_combo.currentText()
        if not list_id or not self.client:
            return
        item_count = len(self._current_list_data.get("listItems", [])) if self._current_list_data else 0
        msg = f"Delete \"{list_name}\"?"
        if item_count > 0:
            msg += f"\n\nThis list has {item_count} items that will also be deleted."
        reply = QMessageBox.question(
            self, "Delete Shopping List", msg,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            self.client.delete_shopping_list(list_id)
            self.load_lists()
        except Exception as e:
            QMessageBox.critical(self, "Delete Failed", str(e))

    def _clear_completed(self):
        """Remove all checked items after confirmation."""
        list_id = self.list_combo.currentData()
        if not list_id or not self.client or not self._current_list_data:
            return
        checked = [i for i in self._current_list_data.get("listItems", []) if i.get("checked")]
        if not checked:
            return
        reply = QMessageBox.question(
            self, "Clear Completed",
            f"Remove {len(checked)} completed items?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            self.client.delete_checked_items(list_id)
            self._on_list_selected()
        except Exception as e:
            QMessageBox.critical(self, "Clear Failed", str(e))

    def _show_empty_state(self, message: str):
        """Show an empty state message in the scroll area."""
        while self.items_layout.count():
            child = self.items_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        self.empty_label = QLabel(message)
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setStyleSheet("color: #888; font-size: 14px; padding: 40px;")
        self.items_layout.addWidget(self.empty_label)

    def _update_footer(self, remaining: int, checked: int):
        """Update the footer counts and clear-completed button state."""
        if remaining == 0 and checked == 0:
            self.counts_label.setText("")
        else:
            parts = []
            if remaining > 0:
                parts.append(f"{remaining} remaining")
            if checked > 0:
                parts.append(f"{checked} completed")
            self.counts_label.setText(" \u00B7 ".join(parts))
        self.clear_btn.setEnabled(checked > 0)
```

**Important:** The file will now have both the pure functions at the top and the widget class below. The imports at the top of the file need to be updated. The final file should have this import structure at the very top:

```python
from collections import OrderedDict

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QLineEdit, QScrollArea, QCheckBox, QFrame,
    QMessageBox, QInputDialog, QMenu,
)
from PySide6.QtCore import Qt, Signal
```

Then the `group_items_by_category` function, then `sort_within_group`, then the `ShoppingListView` class (which no longer needs its own import block since everything is at the top).

- [ ] **Step 2: Verify import and existing tests still pass**

Run: `cd /mnt/c/Users/krist/onedrive/documents/recipe-app && python3 -c "from views.shopping_list_view import ShoppingListView; print('OK')" && python3 -m pytest tests/test_shopping_list_view.py -v --tb=short 2>&1 | tail -12`
Expected: `OK` and all 8 grouping/sorting tests still PASS

- [ ] **Step 3: Commit**

```bash
cd /mnt/c/Users/krist/onedrive/documents/recipe-app
git add views/shopping_list_view.py
git commit -m "feat: add shopping list view with grouped items and CRUD"
```

---

### Task 6: Wire Everything Together

Enable the Shopping sidebar button, swap the placeholder, create the `ShoppingListView` in `App`, and add "Add to Shopping List" on recipe detail and "Generate Shopping List" on meal plan view.

**Files:**
- Modify: `views/main_window.py:47-48`
- Modify: `views/recipe_detail.py`
- Modify: `views/meal_plan_view.py`
- Modify: `main.py`

- [ ] **Step 1: Enable Shopping button in main_window.py**

In `views/main_window.py`, remove the two lines that disable the Shopping button:

Delete lines 47–48:
```python
        # Shopping is disabled until Phase 3
        self.btn_shopping.setEnabled(False)
```

- [ ] **Step 2: Add "Add to Shopping List" button to recipe detail view**

In `views/recipe_detail.py`:

**2a. Add signal declaration** near the existing signals (line 36–37):

Find:
```python
    edit_clicked = Signal(str)    # emits slug
    delete_clicked = Signal(str)  # emits slug
```

Replace with:
```python
    edit_clicked = Signal(str)    # emits slug
    delete_clicked = Signal(str)  # emits slug
    shopping_clicked = Signal(str, str)  # emits (recipe_id, recipe_name)
```

**2b. Add instance variables** in `__init__` after `self._current_slug = None` (line 41):

```python
        self._current_recipe_id = ""
        self._current_name = ""
```

**2c. Add shopping button** in the button row section (lines 57–62). Find:

```python
        self.edit_btn = QPushButton("Edit")
        self.delete_btn = QPushButton("Delete")
        self.delete_btn.setStyleSheet("color: red;")
        btn_row.addWidget(self.edit_btn)
        btn_row.addWidget(self.delete_btn)
        btn_row.addStretch()
```

Replace with:
```python
        self.edit_btn = QPushButton("Edit")
        self.delete_btn = QPushButton("Delete")
        self.delete_btn.setStyleSheet("color: red;")
        self.shopping_btn = QPushButton("Add to Shopping List")
        btn_row.addWidget(self.edit_btn)
        btn_row.addWidget(self.delete_btn)
        btn_row.addWidget(self.shopping_btn)
        btn_row.addStretch()
```

**2d. Connect the shopping button** after the existing button connections (line 132–133):

```python
        self.shopping_btn.clicked.connect(
            lambda: self.shopping_clicked.emit(self._current_recipe_id, self._current_name)
        )
```

**2e. Update `clear()` method** — after `self.delete_btn.hide()` (line 154), add:

```python
        self.shopping_btn.hide()
        self._current_recipe_id = ""
        self._current_name = ""
```

**2f. Update `show_recipe()` method** — near line 162 where `self._current_slug` is set, also store the recipe ID and name:

```python
        self._current_slug = recipe.get("slug", "")
        self._current_recipe_id = recipe.get("id", "")
        self._current_name = recipe.get("name", "")
```

And near line 275–276 where `edit_btn.show()` and `delete_btn.show()` are called, add:

```python
        self.shopping_btn.show()
```

- [ ] **Step 3: Add "Generate Shopping List" button to meal plan view**

In `views/meal_plan_view.py`:

**3a. Add signal** to the `MealPlanView` class (before `__init__`, near line 57):

```python
    generate_shopping_list = Signal(list)  # list of recipe_ids for the current week
```

Also add `Signal` to the import from `PySide6.QtCore` (line 6):

```python
from PySide6.QtCore import Qt, Signal
```

**3b. Add button** in the bottom row section (lines 100–105). Find:

```python
        # Random button
        bottom_row = QHBoxLayout()
        self.random_btn = QPushButton("Random Recipe")
        bottom_row.addStretch()
        bottom_row.addWidget(self.random_btn)
        layout.addLayout(bottom_row)
```

Replace with:

```python
        # Bottom buttons
        bottom_row = QHBoxLayout()
        self.random_btn = QPushButton("Random Recipe")
        self.generate_shopping_btn = QPushButton("Generate Shopping List")
        bottom_row.addStretch()
        bottom_row.addWidget(self.generate_shopping_btn)
        bottom_row.addWidget(self.random_btn)
        layout.addLayout(bottom_row)
```

**3c. Connect the button** after `self.random_btn.clicked.connect(self._assign_random)` (line 111):

```python
        self.generate_shopping_btn.clicked.connect(self._on_generate_shopping)
```

**3d. Add handler method** to `MealPlanView`:

```python
    def _on_generate_shopping(self):
        """Collect recipe IDs from the current week and emit signal."""
        recipe_ids = []
        for (row, col), slot in self._slots.items():
            entry = slot.get_entry()
            if entry and entry.get("recipeId"):
                recipe_ids.append(entry["recipeId"])
        if not recipe_ids:
            QMessageBox.information(self, "No Recipes", "No recipes assigned this week.")
            return
        self.generate_shopping_list.emit(recipe_ids)
```

Note: `QMessageBox` is already imported in this file (line 4).

- [ ] **Step 4: Wire ShoppingListView and signals in main.py**

In `main.py`, add imports at the top (after existing view imports):

```python
from datetime import date, timedelta
from views.shopping_list_view import ShoppingListView
from views.list_picker_dialog import ListPickerDialog
from views.generate_choice_dialog import GenerateChoiceDialog
```

Also add `QInputDialog` to the existing PySide6 import line:

```python
from PySide6.QtWidgets import QApplication, QSplitter, QStackedWidget, QMessageBox, QWidget, QHBoxLayout, QInputDialog
```

In the `App.__init__` method, after the existing `self.meal_plan_view` creation (line 26), add:

```python
        self.shopping_view = ShoppingListView(mealie_client=None)
```

In `App.__init__`, after `self.window.set_page_widget(3, self.settings_view)` (line 42), add:

```python
        self.window.set_page_widget(2, self.shopping_view)
```

In `App.__init__`, after the existing signal connections (around line 53), add:

```python
        self.recipe_detail.shopping_clicked.connect(self._add_recipe_to_shopping_list)
        self.meal_plan_view.generate_shopping_list.connect(self._generate_shopping_list)
```

In `App._init_client`, after `self.meal_plan_view.client = self.client` (line 65), add:

```python
        self.shopping_view.client = self.client
```

In `App._on_page_changed`, add a case for the Shopping page (index 2):

Replace:
```python
    def _on_page_changed(self, index: int):
        if index == 1:  # Meal Plan page
            if self.client:
                self.meal_plan_view.load_week()
```

With:
```python
    def _on_page_changed(self, index: int):
        if index == 1:  # Meal Plan page
            if self.client:
                self.meal_plan_view.load_week()
        elif index == 2:  # Shopping page
            if self.client:
                self.shopping_view.load_lists()
```

Add the two new handler methods to the `App` class:

```python
    def _add_recipe_to_shopping_list(self, recipe_id: str, recipe_name: str):
        """Handle 'Add to Shopping List' from recipe detail."""
        if not self.client:
            return
        try:
            lists = self.client.get_shopping_lists()
        except MealieApiError as e:
            QMessageBox.critical(self.window, "Error", str(e))
            return

        dialog = ListPickerDialog(lists, self.window)
        if dialog.exec() != dialog.DialogCode.Accepted:
            return

        try:
            if dialog.is_create_new():
                name, ok = QInputDialog.getText(self.window, "New Shopping List", "List name:")
                if not ok or not name.strip():
                    return
                new_list = self.client.create_shopping_list(name.strip())
                target_id = new_list["id"]
                target_name = name.strip()
            else:
                target_id = dialog.selected_list_id()
                target_name = self.list_combo_name_for_id(lists, target_id)

            self.client.add_recipe_to_list(target_id, recipe_id)
            QMessageBox.information(
                self.window, "Added",
                f"Added \"{recipe_name}\" to \"{target_name}\"."
            )
        except MealieApiError as e:
            QMessageBox.critical(self.window, "Error", str(e))

    @staticmethod
    def list_combo_name_for_id(lists: list[dict], list_id: str) -> str:
        """Find a list name by ID."""
        for sl in lists:
            if sl["id"] == list_id:
                return sl["name"]
        return "Shopping List"

    def _generate_shopping_list(self, recipe_ids: list[str]):
        """Handle 'Generate Shopping List' from meal plan view."""
        if not self.client:
            return
        try:
            lists = self.client.get_shopping_lists()
        except MealieApiError as e:
            QMessageBox.critical(self.window, "Error", str(e))
            return

        picker = ListPickerDialog(lists, self.window)
        if picker.exec() != picker.DialogCode.Accepted:
            return

        try:
            if picker.is_create_new():
                # Skip generate-choice dialog, go straight to create
                today = date.today()
                week_start = today - timedelta(days=today.weekday())
                default_name = f"Week of {week_start.strftime('%b %d')}"
                name, ok = QInputDialog.getText(
                    self.window, "New Shopping List", "List name:", text=default_name
                )
                if not ok or not name.strip():
                    return
                new_list = self.client.create_shopping_list(name.strip())
                target_id = new_list["id"]
            else:
                target_id = picker.selected_list_id()

                # Show generate-choice dialog for existing lists
                target_data = self.client.get_shopping_list(target_id)
                item_count = len(target_data.get("listItems", []))

                today = date.today()
                week_start = today - timedelta(days=today.weekday())
                default_name = f"Week of {week_start.strftime('%b %d')}"

                choice = GenerateChoiceDialog(
                    existing_item_count=item_count,
                    default_new_name=default_name,
                    parent=self.window,
                )
                if choice.exec() != choice.DialogCode.Accepted:
                    return

                action = choice.chosen_action()
                if action == GenerateChoiceDialog.REPLACE:
                    # Delete all existing items
                    for item in target_data.get("listItems", []):
                        self.client.delete_list_item(item["id"])
                elif action == GenerateChoiceDialog.CREATE_NEW:
                    new_name = choice.new_list_name()
                    if not new_name:
                        return
                    new_list = self.client.create_shopping_list(new_name)
                    target_id = new_list["id"]
                # APPEND: do nothing extra, just add recipes below

            # Add each recipe's ingredients to the target list
            errors = []
            for rid in recipe_ids:
                try:
                    self.client.add_recipe_to_list(target_id, rid)
                except MealieApiError as e:
                    errors.append(str(e))

            if errors:
                QMessageBox.warning(
                    self.window, "Partial Failure",
                    f"Added recipes but {len(errors)} failed:\n" + "\n".join(errors[:5])
                )

            # Navigate to Shopping page with the target list active
            self.shopping_view.load_lists()
            self.shopping_view.select_list(target_id)
            self.window._switch_page(2)

        except MealieApiError as e:
            QMessageBox.critical(self.window, "Error", str(e))
```


- [ ] **Step 5: Run all tests**

Run: `cd /mnt/c/Users/krist/onedrive/documents/recipe-app && python3 -m pytest tests/ -v --tb=short 2>&1 | tail -30`
Expected: All existing tests pass (grouping, API, list picker, recipe filtering, meal plan, recipe picker). No new tests in this task — this is a wiring task.

- [ ] **Step 6: Verify the app launches and imports**

Run: `cd /mnt/c/Users/krist/onedrive/documents/recipe-app && python3 -c "from main import App; print('OK')"`
Expected: `OK`

- [ ] **Step 7: Commit**

```bash
cd /mnt/c/Users/krist/onedrive/documents/recipe-app
git add views/main_window.py views/recipe_detail.py views/meal_plan_view.py main.py
git commit -m "feat: wire shopping list view into app with recipe and meal plan integration"
```

---

### Task 7: Final Integration Test and Polish

Manual testing with live Mealie instance.

- [ ] **Step 1: Run full test suite**

Run: `cd /mnt/c/Users/krist/onedrive/documents/recipe-app && python3 -m pytest tests/ -v`
Expected: All tests PASS

- [ ] **Step 2: End-to-end test with live Mealie**

Run: `cd /mnt/c/Users/krist/onedrive/documents/recipe-app && python3 main.py`

Test checklist:
1. App starts, recipes load
2. Switch to Shopping page — existing list(s) shown in dropdown
3. Click "+ New List" — enter name — new list appears in dropdown
4. Type an item in manual-add field → click Add → item appears under "Other"
5. Check an item → it gets strikethrough, footer updates counts
6. Uncheck it → strikethrough removed, counts update
7. Click × on an item → item removed
8. Click Clear completed → confirmation → checked items removed
9. ⋯ → Rename → new name shows in dropdown
10. ⋯ → Delete → confirmation → list removed
11. Switch to Recipes → view a recipe → click "Add to Shopping List" → pick a list → confirmation message
12. Switch to Shopping → items from recipe appear in the list
13. Switch to Meal Plan → assign at least one recipe → click "Generate Shopping List" → picker → choice dialog → items added
14. Navigate to Shopping page → generated items visible

- [ ] **Step 3: Fix any issues found**

Address bugs found during testing.

- [ ] **Step 4: Final commit if polish was needed**

```bash
cd /mnt/c/Users/krist/onedrive/documents/recipe-app
git add -A
git commit -m "fix: polish from Phase 3 smoke testing"
```

- [ ] **Step 5: Tag Phase 3 complete**

```bash
cd /mnt/c/Users/krist/onedrive/documents/recipe-app
git tag v0.3.0 -m "Phase 3: Shopping list management complete"
```
