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
        self._label.setStyleSheet("color: #212121; background: transparent;")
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

    generate_shopping_list = Signal(list)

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

        # Bottom buttons
        bottom_row = QHBoxLayout()
        self.random_btn = QPushButton("Random Recipe")
        self.generate_shopping_btn = QPushButton("Generate Shopping List")
        bottom_row.addStretch()
        bottom_row.addWidget(self.generate_shopping_btn)
        bottom_row.addWidget(self.random_btn)
        layout.addLayout(bottom_row)

        # Connect navigation
        self.prev_btn.clicked.connect(self._prev_week)
        self.next_btn.clicked.connect(self._next_week)
        self.today_btn.clicked.connect(self._go_today)
        self.random_btn.clicked.connect(self._assign_random)
        self.generate_shopping_btn.clicked.connect(self._on_generate_shopping)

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
