# Meal Planning (Phase 2) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a weekly meal planning calendar that lets users assign recipes to days/meals using Mealie's meal plan API.

**Architecture:** New API client methods talk to `/api/households/mealplans` with date-range filtering. A weekly calendar grid view (Mon–Sun columns × meal-type rows) displays entries. A recipe picker dialog provides searchable selection. The existing sidebar "Meal Plan" button gets enabled and wired to the new view.

**Tech Stack:** PySide6 (QGridLayout, QDialog), requests, Mealie REST API

**Deferred:** Drag-and-drop between slots and weekly summary overview are deferred to a future iteration.

**Note:** The spec references `/api/groups/mealplans` but the correct endpoint (verified against live API) is `/api/households/mealplans`.

---

## File Map

| File | Action | Responsibility |
|------|--------|---------------|
| `api/mealie_client.py` | Modify | Add meal plan CRUD methods |
| `views/meal_plan_view.py` | Create | Weekly calendar grid with navigation |
| `views/recipe_picker_dialog.py` | Create | Modal dialog for searching/selecting a recipe |
| `views/main_window.py` | Modify | Enable Meal Plan sidebar button |
| `main.py` | Modify | Wire meal plan view, load data |
| `tests/test_mealie_client.py` | Modify | Tests for new API methods |
| `tests/test_meal_plan_view.py` | Create | Tests for date logic and calendar state |

---

### Task 1: Meal Plan API Client Methods

Add methods to `MealieClient` for fetching, creating, and deleting meal plan entries.

**Files:**
- Modify: `api/mealie_client.py:117+`
- Test: `tests/test_mealie_client.py`

**Mealie Meal Plan API reference:**
- `GET /api/households/mealplans?start_date=YYYY-MM-DD&end_date=YYYY-MM-DD&perPage=50` → paginated list of entries
- `POST /api/households/mealplans` with `{"date": "YYYY-MM-DD", "entryType": "dinner", "title": "", "text": "", "recipeId": "uuid-or-null"}` → 201, returns entry
- `PUT /api/households/mealplans/{id}` with full entry object → 200
- `DELETE /api/households/mealplans/{id}` → 200

Entry response shape:
```json
{
  "date": "2026-04-07",
  "entryType": "dinner",
  "title": "",
  "text": "",
  "recipeId": "uuid-or-null",
  "id": 13,
  "groupId": "...",
  "userId": "...",
  "householdId": "...",
  "recipe": { "name": "...", "slug": "...", ... } or null
}
```

Valid `entryType` values: `"breakfast"`, `"lunch"`, `"dinner"`, `"snack"`, `"side"`

- [ ] **Step 1: Write failing tests for meal plan API methods**

Add these tests to `tests/test_mealie_client.py`:

```python
def test_get_mealplan_week(self):
    with patch("api.mealie_client.requests.Session") as MockSession:
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "page": 1, "total_pages": 1,
            "items": [
                {"id": 1, "date": "2026-04-06", "entryType": "dinner",
                 "title": "", "text": "", "recipeId": "abc-123",
                 "recipe": {"name": "Pasta", "slug": "pasta"}},
            ],
        }
        MockSession.return_value.get.return_value = mock_resp
        client = MealieClient("http://localhost:3000", "fake-token")
        entries = client.get_mealplan("2026-04-06", "2026-04-12")
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["entryType"], "dinner")
        MockSession.return_value.get.assert_called_once()
        call_kwargs = MockSession.return_value.get.call_args
        self.assertIn("start_date", call_kwargs.kwargs.get("params", call_kwargs[1].get("params", {})))

def test_create_mealplan_entry(self):
    with patch("api.mealie_client.requests.Session") as MockSession:
        mock_resp = MagicMock()
        mock_resp.status_code = 201
        mock_resp.json.return_value = {
            "id": 5, "date": "2026-04-07", "entryType": "dinner",
            "recipeId": "abc-123", "recipe": {"name": "Pasta", "slug": "pasta"},
        }
        MockSession.return_value.post.return_value = mock_resp
        client = MealieClient("http://localhost:3000", "fake-token")
        entry = client.create_mealplan_entry("2026-04-07", "dinner", recipe_id="abc-123")
        self.assertEqual(entry["id"], 5)
        self.assertEqual(entry["entryType"], "dinner")

def test_delete_mealplan_entry(self):
    with patch("api.mealie_client.requests.Session") as MockSession:
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        MockSession.return_value.delete.return_value = mock_resp
        client = MealieClient("http://localhost:3000", "fake-token")
        client.delete_mealplan_entry(5)
        MockSession.return_value.delete.assert_called_once()
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /mnt/c/Users/krist/onedrive/documents/recipe-app && python3 -m pytest tests/test_mealie_client.py -v -k "mealplan"`
Expected: FAIL — `MealieClient` has no `get_mealplan`, `create_mealplan_entry`, `delete_mealplan_entry`

- [ ] **Step 3: Implement meal plan API methods**

Add to `api/mealie_client.py` after the `get_image_url` method (after line 142):

```python
def get_mealplan(self, start_date: str, end_date: str) -> list[dict]:
    """Fetch meal plan entries for a date range (YYYY-MM-DD)."""
    resp = self.session.get(
        f"{self.base_url}/api/households/mealplans",
        params={"start_date": start_date, "end_date": end_date, "perPage": 200},
        timeout=self.TIMEOUT,
    )
    self._check_auth(resp)
    if resp.status_code != 200:
        raise MealieApiError(f"Failed to fetch meal plan: {resp.status_code}")
    return resp.json()["items"]

def create_mealplan_entry(self, date: str, entry_type: str,
                          recipe_id: str = None, title: str = "",
                          text: str = "") -> dict:
    """Create a meal plan entry. Returns the created entry."""
    resp = self.session.post(
        f"{self.base_url}/api/households/mealplans",
        json={
            "date": date,
            "entryType": entry_type,
            "title": title,
            "text": text,
            "recipeId": recipe_id,
        },
        timeout=self.TIMEOUT,
    )
    self._check_auth(resp)
    if resp.status_code != 201:
        raise MealieApiError(f"Failed to create meal plan entry: {resp.status_code}")
    return resp.json()

def delete_mealplan_entry(self, entry_id: int) -> None:
    """Delete a meal plan entry by ID."""
    resp = self.session.delete(
        f"{self.base_url}/api/households/mealplans/{entry_id}",
        timeout=self.TIMEOUT,
    )
    self._check_auth(resp)
    if resp.status_code != 200:
        raise MealieApiError(f"Failed to delete meal plan entry: {resp.status_code}")
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /mnt/c/Users/krist/onedrive/documents/recipe-app && python3 -m pytest tests/test_mealie_client.py -v`
Expected: All tests PASS (existing + 3 new)

- [ ] **Step 5: Commit**

```bash
git add api/mealie_client.py tests/test_mealie_client.py
git commit -m "feat: add meal plan API methods (get, create, delete)"
```

---

### Task 2: Recipe Picker Dialog

A modal dialog for searching and selecting a recipe. Reuses the same recipe data already loaded by the app.

**Files:**
- Create: `views/recipe_picker_dialog.py`
- Test: `tests/test_recipe_picker.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_recipe_picker.py`:

```python
import unittest
from unittest.mock import MagicMock, patch
from PySide6.QtWidgets import QApplication
from views.recipe_picker_dialog import RecipePickerDialog

app = QApplication.instance() or QApplication([])


class TestRecipePickerDialog(unittest.TestCase):

    def _make_recipes(self):
        return [
            {"slug": "pasta", "name": "Pasta Carbonara", "tags": [], "recipeCategory": []},
            {"slug": "tacos", "name": "Fish Tacos", "tags": [], "recipeCategory": []},
            {"slug": "soup", "name": "Tomato Soup", "tags": [], "recipeCategory": []},
        ]

    def test_filters_recipes_by_search(self):
        dlg = RecipePickerDialog(self._make_recipes())
        dlg.search_input.setText("taco")
        self.assertEqual(dlg.list_widget.count(), 1)
        from PySide6.QtCore import Qt
        self.assertEqual(dlg.list_widget.item(0).data(Qt.ItemDataRole.UserRole), "tacos")

    def test_shows_all_when_search_empty(self):
        dlg = RecipePickerDialog(self._make_recipes())
        dlg.search_input.setText("")
        self.assertEqual(dlg.list_widget.count(), 3)

    def test_selected_recipe_returns_slug(self):
        dlg = RecipePickerDialog(self._make_recipes())
        dlg.list_widget.setCurrentRow(0)
        self.assertIsNotNone(dlg.selected_slug())
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /mnt/c/Users/krist/onedrive/documents/recipe-app && python3 -m pytest tests/test_recipe_picker.py -v`
Expected: FAIL — module not found

- [ ] **Step 3: Implement RecipePickerDialog**

Create `views/recipe_picker_dialog.py`:

```python
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QLineEdit, QListWidget,
    QListWidgetItem, QDialogButtonBox,
)
from PySide6.QtCore import Qt


class RecipePickerDialog(QDialog):
    """Modal dialog for searching and selecting a recipe."""

    def __init__(self, recipes: list[dict], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Select Recipe")
        self.setMinimumSize(400, 500)
        self._recipes = recipes

        layout = QVBoxLayout(self)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search recipes...")
        self.search_input.setClearButtonEnabled(True)
        layout.addWidget(self.search_input)

        self.list_widget = QListWidget()
        layout.addWidget(self.list_widget)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.search_input.textChanged.connect(self._filter)
        self.list_widget.doubleClicked.connect(self.accept)

        self._filter()

    def _filter(self):
        search = self.search_input.text().strip().lower()
        self.list_widget.clear()
        for recipe in self._recipes:
            if search and search not in recipe["name"].lower():
                continue
            item = QListWidgetItem(recipe["name"])
            item.setData(Qt.ItemDataRole.UserRole, recipe["slug"])
            self.list_widget.addItem(item)

    def selected_slug(self) -> str | None:
        item = self.list_widget.currentItem()
        if item:
            return item.data(Qt.ItemDataRole.UserRole)
        return None
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /mnt/c/Users/krist/onedrive/documents/recipe-app && python3 -m pytest tests/test_recipe_picker.py -v`
Expected: All 3 tests PASS

- [ ] **Step 5: Commit**

```bash
git add views/recipe_picker_dialog.py tests/test_recipe_picker.py
git commit -m "feat: add recipe picker dialog with search"
```

---

### Task 3: Meal Plan View — Weekly Calendar Grid

The main meal plan UI: a weekly calendar grid with navigation arrows, day columns, and meal type rows. Each cell shows the assigned recipe name (or is empty/clickable).

**Files:**
- Create: `views/meal_plan_view.py`
- Test: `tests/test_meal_plan_view.py`

**Layout:**

```
  ◀  Week of Apr 6 – Apr 12, 2026  ▶

           Mon    Tue    Wed    Thu    Fri    Sat    Sun
Breakfast  [ ]    [ ]    [ ]    [ ]    [ ]    [ ]    [ ]
Lunch      [ ]    [ ]    [ ]    [ ]    [ ]    [ ]    [ ]
Dinner     [ ]    [ ]    [ ]    [ ]    [ ]    [ ]    [ ]
Snack      [ ]    [ ]    [ ]    [ ]    [ ]    [ ]    [ ]
```

Each cell is a clickable widget. Clicking an empty cell opens the recipe picker. Clicking a filled cell shows a context menu with "Change" and "Remove" options.

- [ ] **Step 1: Write failing tests for date logic**

Create `tests/test_meal_plan_view.py`:

```python
import unittest
from datetime import date, timedelta
from views.meal_plan_view import MealPlanView
from PySide6.QtWidgets import QApplication

app = QApplication.instance() or QApplication([])


class TestMealPlanDateLogic(unittest.TestCase):

    def test_week_start_is_monday(self):
        view = MealPlanView(mealie_client=None)
        # Whatever today is, week_start should be a Monday
        self.assertEqual(view._week_start.weekday(), 0)  # 0 = Monday

    def test_navigate_forward(self):
        view = MealPlanView(mealie_client=None)
        original = view._week_start
        view._next_week()
        self.assertEqual(view._week_start, original + timedelta(days=7))

    def test_navigate_backward(self):
        view = MealPlanView(mealie_client=None)
        original = view._week_start
        view._prev_week()
        self.assertEqual(view._week_start, original - timedelta(days=7))

    def test_week_dates_returns_seven_days(self):
        view = MealPlanView(mealie_client=None)
        dates = view._week_dates()
        self.assertEqual(len(dates), 7)
        self.assertEqual(dates[0].weekday(), 0)  # Monday
        self.assertEqual(dates[6].weekday(), 6)  # Sunday

    def test_today_button_resets_to_current_week(self):
        view = MealPlanView(mealie_client=None)
        view._next_week()
        view._next_week()
        view._go_today()
        today = date.today()
        monday = today - timedelta(days=today.weekday())
        self.assertEqual(view._week_start, monday)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /mnt/c/Users/krist/onedrive/documents/recipe-app && python3 -m pytest tests/test_meal_plan_view.py -v`
Expected: FAIL — module not found

- [ ] **Step 3: Implement MealPlanView**

Create `views/meal_plan_view.py`:

```python
from datetime import date, timedelta
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QFrame, QMenu, QMessageBox,
)
from PySide6.QtCore import Qt, Signal
from views.recipe_picker_dialog import RecipePickerDialog


# "side" is a valid Mealie entryType but omitted from the grid for simplicity
MEAL_TYPES = ["breakfast", "lunch", "dinner", "snack"]
DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


class MealSlotWidget(QFrame):
    """A single cell in the meal plan grid."""
    clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.Box)
        self.setMinimumHeight(60)
        self.setMinimumWidth(100)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        self._label = QLabel("")
        self._label.setWordWrap(True)
        self._label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._label)

        self._entry = None

    def set_entry(self, entry: dict | None):
        self._entry = entry
        if entry and entry.get("recipe"):
            self._label.setText(entry["recipe"]["name"])
            self.setStyleSheet("MealSlotWidget { background: #e8f5e9; border: 1px solid #a5d6a7; }")
        elif entry and entry.get("title"):
            self._label.setText(entry["title"])
            self.setStyleSheet("MealSlotWidget { background: #fff3e0; border: 1px solid #ffcc80; }")
        else:
            self._label.setText("+")
            self.setStyleSheet("MealSlotWidget { background: #fafafa; border: 1px dashed #ccc; }")

    def get_entry(self) -> dict | None:
        return self._entry

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)


class MealPlanView(QWidget):
    """Weekly meal planning calendar."""

    def __init__(self, mealie_client=None, parent=None):
        super().__init__(parent)
        self.client = mealie_client
        self._recipes = []
        self._slots = {}  # (row, col) -> MealSlotWidget

        today = date.today()
        self._week_start = today - timedelta(days=today.weekday())  # Monday

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)

        # Title
        title = QLabel("Meal Plan")
        title.setStyleSheet("font-size: 24px; font-weight: bold;")
        layout.addWidget(title)

        # Navigation row
        nav = QHBoxLayout()
        self.prev_btn = QPushButton("◀")
        self.prev_btn.setFixedWidth(40)
        self.next_btn = QPushButton("▶")
        self.next_btn.setFixedWidth(40)
        self.today_btn = QPushButton("Today")
        self.week_label = QLabel("")
        self.week_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.week_label.setStyleSheet("font-size: 16px; font-weight: bold;")

        nav.addWidget(self.prev_btn)
        nav.addWidget(self.today_btn)
        nav.addWidget(self.week_label, 1)
        nav.addWidget(self.next_btn)
        layout.addLayout(nav)

        # Grid
        self._grid_widget = QWidget()
        self._grid_layout = QGridLayout(self._grid_widget)
        self._grid_layout.setSpacing(4)
        layout.addWidget(self._grid_widget, 1)

        # Random button
        bottom_row = QHBoxLayout()
        self.random_btn = QPushButton("🎲 Random Recipe")
        bottom_row.addStretch()
        bottom_row.addWidget(self.random_btn)
        layout.addLayout(bottom_row)

        # Connect navigation
        self.prev_btn.clicked.connect(self._prev_week)
        self.next_btn.clicked.connect(self._next_week)
        self.today_btn.clicked.connect(self._go_today)
        self.random_btn.clicked.connect(self._assign_random)

        self._build_grid()
        self._update_header()

    def _week_dates(self) -> list[date]:
        return [self._week_start + timedelta(days=i) for i in range(7)]

    def _update_header(self):
        dates = self._week_dates()
        start_str = f"{dates[0].strftime('%b')} {dates[0].day}"
        end_str = f"{dates[6].strftime('%b')} {dates[6].day}, {dates[6].year}"
        self.week_label.setText(f"Week of {start_str} – {end_str}")

    def _build_grid(self):
        # Clear existing
        while self._grid_layout.count():
            item = self._grid_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._slots.clear()

        dates = self._week_dates()

        today = date.today()

        # Column headers (day names + dates)
        for col, d in enumerate(dates):
            header = QLabel(f"{DAY_NAMES[col]}\n{d.month}/{d.day}")
            header.setAlignment(Qt.AlignmentFlag.AlignCenter)
            if d == today:
                header.setStyleSheet("font-weight: bold; color: #1565c0; background: #e3f2fd; padding: 4px; border-radius: 4px;")
            else:
                header.setStyleSheet("font-weight: bold;")
            self._grid_layout.addWidget(header, 0, col + 1)

        # Row headers (meal types) + slots
        for row, meal_type in enumerate(MEAL_TYPES):
            label = QLabel(meal_type.capitalize())
            label.setStyleSheet("font-weight: bold;")
            label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self._grid_layout.addWidget(label, row + 1, 0)

            for col in range(7):
                slot = MealSlotWidget()
                slot.set_entry(None)
                slot.clicked.connect(
                    lambda r=row, c=col: self._on_slot_clicked(r, c)
                )
                self._grid_layout.addWidget(slot, row + 1, col + 1)
                self._slots[(row, col)] = slot

    def _prev_week(self):
        self._week_start -= timedelta(days=7)
        self._build_grid()
        self._update_header()
        self._load_entries()

    def _next_week(self):
        self._week_start += timedelta(days=7)
        self._build_grid()
        self._update_header()
        self._load_entries()

    def _go_today(self):
        today = date.today()
        self._week_start = today - timedelta(days=today.weekday())
        self._build_grid()
        self._update_header()
        self._load_entries()

    def set_recipes(self, recipes: list[dict]):
        """Cache the recipe list for the picker dialog."""
        self._recipes = recipes

    def load_week(self):
        """Public method to trigger loading the current week's entries."""
        self._load_entries()

    def _load_entries(self):
        if not self.client:
            return
        try:
            dates = self._week_dates()
            start = dates[0].isoformat()
            end = dates[6].isoformat()
            entries = self.client.get_mealplan(start, end)
            self._populate_slots(entries)
        except Exception as e:
            QMessageBox.warning(self, "Load Failed", f"Could not load meal plan: {e}")

    def _populate_slots(self, entries: list[dict]):
        # Clear all slots first
        for slot in self._slots.values():
            slot.set_entry(None)

        dates = self._week_dates()
        date_to_col = {d.isoformat(): col for col, d in enumerate(dates)}
        type_to_row = {t: row for row, t in enumerate(MEAL_TYPES)}

        for entry in entries:
            col = date_to_col.get(entry["date"])
            row = type_to_row.get(entry["entryType"])
            if col is not None and row is not None:
                self._slots[(row, col)].set_entry(entry)

    def _on_slot_clicked(self, row: int, col: int):
        slot = self._slots[(row, col)]
        entry = slot.get_entry()

        if entry:
            # Slot is filled — show context menu
            menu = QMenu(self)
            change_action = menu.addAction("Change Recipe")
            remove_action = menu.addAction("Remove")
            action = menu.exec(slot.mapToGlobal(slot.rect().center()))
            if action == change_action:
                self._pick_recipe_for_slot(row, col, replace_entry=entry)
            elif action == remove_action:
                self._remove_entry(entry, row, col)
        else:
            # Empty slot — open recipe picker
            self._pick_recipe_for_slot(row, col)

    def _pick_recipe_for_slot(self, row: int, col: int, replace_entry: dict = None):
        if not self._recipes:
            QMessageBox.information(self, "No Recipes", "No recipes loaded. Go to Recipes and refresh first.")
            return

        dialog = RecipePickerDialog(self._recipes, parent=self)
        if dialog.exec():
            slug = dialog.selected_slug()
            if not slug:
                return
            # Find recipe ID from slug
            recipe = next((r for r in self._recipes if r["slug"] == slug), None)
            if not recipe:
                return

            recipe_id = recipe.get("id")
            meal_date = self._week_dates()[col].isoformat()
            meal_type = MEAL_TYPES[row]

            try:
                # If replacing, delete old entry first
                if replace_entry:
                    self.client.delete_mealplan_entry(replace_entry["id"])

                entry = self.client.create_mealplan_entry(
                    date=meal_date,
                    entry_type=meal_type,
                    recipe_id=recipe_id,
                )
                self._slots[(row, col)].set_entry(entry)
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Failed to add meal: {e}")

    def _remove_entry(self, entry: dict, row: int, col: int):
        try:
            self.client.delete_mealplan_entry(entry["id"])
            self._slots[(row, col)].set_entry(None)
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to remove meal: {e}")

    def _assign_random(self):
        """Assign a random recipe to a random empty slot."""
        import random
        empty = [(r, c) for (r, c), slot in self._slots.items() if slot.get_entry() is None]
        if not empty:
            QMessageBox.information(self, "Full Week", "All meal slots are filled!")
            return
        if not self._recipes:
            QMessageBox.information(self, "No Recipes", "No recipes loaded.")
            return

        row, col = random.choice(empty)
        recipe = random.choice(self._recipes)
        recipe_id = recipe.get("id")
        meal_date = self._week_dates()[col].isoformat()
        meal_type = MEAL_TYPES[row]

        try:
            entry = self.client.create_mealplan_entry(
                date=meal_date,
                entry_type=meal_type,
                recipe_id=recipe_id,
            )
            self._slots[(row, col)].set_entry(entry)
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to assign random meal: {e}")
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /mnt/c/Users/krist/onedrive/documents/recipe-app && python3 -m pytest tests/test_meal_plan_view.py -v`
Expected: All 5 tests PASS

- [ ] **Step 5: Commit**

```bash
git add views/meal_plan_view.py tests/test_meal_plan_view.py
git commit -m "feat: add meal plan weekly calendar view with recipe picker"
```

---

### Task 4: Wire Meal Plan Into the App

Enable the Meal Plan sidebar button, install the meal plan view, and pass data between views.

**Files:**
- Modify: `views/main_window.py:48-49` (enable button)
- Modify: `main.py` (create view, wire signals, load data)

- [ ] **Step 1: Enable the Meal Plan sidebar button**

In `views/main_window.py`, remove line 48 (`self.btn_mealplan.setEnabled(False)`):

```python
# Before:
        # Meal Plan and Shopping are disabled until Phase 2/3
        self.btn_mealplan.setEnabled(False)
        self.btn_shopping.setEnabled(False)

# After:
        # Shopping is disabled until Phase 3
        self.btn_shopping.setEnabled(False)
```

- [ ] **Step 2: Add MealPlanView to main.py**

In `main.py`, add the import and create/wire the meal plan view:

Add import at top:
```python
from views.meal_plan_view import MealPlanView
```

In `App.__init__`, after `self.settings_view = SettingsView()` (line 24), add:
```python
self.meal_plan_view = MealPlanView(mealie_client=None)
```

After `self.window.set_page_widget(0, self.recipe_splitter)` (line 38), add:
```python
self.window.set_page_widget(1, self.meal_plan_view)
```

In `_init_client`, after `self.recipe_form.client = self.client` (line 60), add:
```python
self.meal_plan_view.client = self.client
```

In `_load_recipes`, after `self.recipe_list.set_categories(categories)` (line 87), add:
```python
self.meal_plan_view.set_recipes(recipes)
```

Add a new method after `_on_settings_changed`:
```python
def _on_mealplan_page_shown(self):
    """Load meal plan data when switching to the meal plan page."""
    if self.client:
        self.meal_plan_view.load_week()
```

Connect the sidebar page switch to load meal plan data. In `App.__init__`, after the existing signal connections (after line 49), add:
```python
self.window.stack.currentChanged.connect(self._on_page_changed)
```

And add the handler:
```python
def _on_page_changed(self, index: int):
    if index == 1:  # Meal Plan page
        self._on_mealplan_page_shown()
```

- [ ] **Step 3: Run the app to verify**

Run: `cd /mnt/c/Users/krist/onedrive/documents/recipe-app && python3 main.py`

Verify:
1. "Meal Plan" sidebar button is clickable
2. Clicking it shows the weekly calendar grid
3. Week navigation (◀ ▶ Today) works
4. Clicking an empty slot opens the recipe picker
5. Selecting a recipe fills the slot with the recipe name
6. Clicking a filled slot shows Change/Remove context menu
7. "Random Recipe" button fills a random empty slot

- [ ] **Step 4: Run all tests**

Run: `cd /mnt/c/Users/krist/onedrive/documents/recipe-app && python3 -m pytest tests/ -v`
Expected: All tests PASS

- [ ] **Step 5: Commit**

```bash
git add views/main_window.py main.py
git commit -m "feat: wire meal plan view into app, enable sidebar button"
```

---

### Task 5: Final Integration Test and Polish

Manual testing with live Mealie instance and cleanup.

- [ ] **Step 1: End-to-end test with live Mealie**

Run: `cd /mnt/c/Users/krist/onedrive/documents/recipe-app && python3 main.py`

Test checklist:
1. App starts, recipes load
2. Switch to Meal Plan page — current week shown
3. Click empty dinner slot for Monday — recipe picker opens
4. Search "pasta", select a result — slot fills with recipe name (green background)
5. Navigate to next week (▶) — empty grid appears
6. Navigate back (◀) — previously assigned meal still shows
7. Click filled slot → Change → pick different recipe — slot updates
8. Click filled slot → Remove — slot clears
9. Click 🎲 Random Recipe — fills a random empty slot
10. Click Today — returns to current week
11. Switch to Recipes page and back to Meal Plan — data persists

- [ ] **Step 2: Run full test suite**

Run: `cd /mnt/c/Users/krist/onedrive/documents/recipe-app && python3 -m pytest tests/ -v`
Expected: All tests PASS

- [ ] **Step 3: Final commit if any polish was needed**

```bash
git add -A
git commit -m "feat: complete Phase 2 meal planning"
```
