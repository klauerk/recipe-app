# views/recipe_form.py
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QTextEdit, QPushButton, QTabWidget,
    QFormLayout, QMessageBox, QScrollArea, QFrame,
)
from PySide6.QtCore import Signal


class RecipeFormView(QWidget):
    saved = Signal()
    cancelled = Signal()

    def __init__(self, mealie_client, parent=None):
        super().__init__(parent)
        self.client = mealie_client
        self._editing_slug = None
        self._imported_slug = None

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(16, 16, 16, 16)

        self.form_title = QLabel("Add Recipe")
        self.form_title.setStyleSheet("font-size: 24px; font-weight: bold;")
        outer_layout.addWidget(self.form_title)

        self.tabs = QTabWidget()

        # Manual Entry Tab
        manual_scroll = QScrollArea()
        manual_scroll.setWidgetResizable(True)
        manual_scroll.setFrameShape(QFrame.Shape.NoFrame)
        manual_widget = QWidget()
        manual_layout = QFormLayout(manual_widget)

        self.name_input = QLineEdit()
        manual_layout.addRow("Name:", self.name_input)

        self.desc_input = QTextEdit()
        self.desc_input.setMaximumHeight(60)
        manual_layout.addRow("Description:", self.desc_input)

        self.yield_input = QLineEdit()
        self.yield_input.setPlaceholderText("e.g. 4 servings")
        manual_layout.addRow("Servings:", self.yield_input)

        self.prep_time_input = QLineEdit()
        self.prep_time_input.setPlaceholderText("e.g. 15 minutes")
        manual_layout.addRow("Prep Time:", self.prep_time_input)

        self.cook_time_input = QLineEdit()
        self.cook_time_input.setPlaceholderText("e.g. 30 minutes")
        manual_layout.addRow("Cook Time:", self.cook_time_input)

        self.total_time_input = QLineEdit()
        self.total_time_input.setPlaceholderText("e.g. 45 minutes")
        manual_layout.addRow("Total Time:", self.total_time_input)

        self.source_input = QLineEdit()
        self.source_input.setPlaceholderText("URL or book name")
        manual_layout.addRow("Source:", self.source_input)

        self.ingredients_input = QTextEdit()
        self.ingredients_input.setPlaceholderText("One ingredient per line")
        self.ingredients_input.setMinimumHeight(150)
        manual_layout.addRow("Ingredients:", self.ingredients_input)

        self.directions_input = QTextEdit()
        self.directions_input.setPlaceholderText("One step per line")
        self.directions_input.setMinimumHeight(150)
        manual_layout.addRow("Directions:", self.directions_input)

        self.notes_input = QTextEdit()
        self.notes_input.setPlaceholderText("Optional notes")
        self.notes_input.setMaximumHeight(80)
        manual_layout.addRow("Notes:", self.notes_input)

        manual_scroll.setWidget(manual_widget)
        self.tabs.addTab(manual_scroll, "Manual Entry")

        # URL Import Tab
        url_widget = QWidget()
        url_layout = QVBoxLayout(url_widget)
        url_layout.addWidget(QLabel("Paste a recipe URL and Mealie will scrape it:"))
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("https://example.com/recipe")
        url_layout.addWidget(self.url_input)
        self.import_btn = QPushButton("Import")
        url_layout.addWidget(self.import_btn)
        self.import_status = QLabel("")
        url_layout.addWidget(self.import_status)
        url_layout.addStretch()
        self.tabs.addTab(url_widget, "Import from URL")

        outer_layout.addWidget(self.tabs)

        btn_row = QHBoxLayout()
        self.save_btn = QPushButton("Save")
        self.cancel_btn = QPushButton("Cancel")
        btn_row.addStretch()
        btn_row.addWidget(self.cancel_btn)
        btn_row.addWidget(self.save_btn)
        outer_layout.addLayout(btn_row)

        self.import_btn.clicked.connect(self._do_import)
        self.save_btn.clicked.connect(self._save)
        self.cancel_btn.clicked.connect(self._cancel)

    def set_edit_mode(self, recipe: dict):
        self._editing_slug = recipe.get("slug")
        self._imported_slug = None
        self.form_title.setText("Edit Recipe")
        self.tabs.setTabEnabled(1, False)

        self.name_input.setText(recipe.get("name", ""))
        self.desc_input.setPlainText(recipe.get("description", ""))
        self.yield_input.setText(recipe.get("recipeYield", "") or "")
        self.prep_time_input.setText(recipe.get("prepTime", "") or "")
        self.cook_time_input.setText(recipe.get("performTime", "") or "")
        self.total_time_input.setText(recipe.get("totalTime", "") or "")
        self.source_input.setText(recipe.get("orgURL", "") or "")

        ingredients = recipe.get("recipeIngredient", [])
        lines = [ing.get("display") or ing.get("note", "") for ing in ingredients]
        self.ingredients_input.setPlainText("\n".join(lines))

        instructions = recipe.get("recipeInstructions", [])
        steps = [step.get("text", "") for step in instructions]
        self.directions_input.setPlainText("\n".join(steps))

        notes = recipe.get("notes", [])
        note_texts = [n.get("text", "") for n in notes if n.get("text")]
        self.notes_input.setPlainText("\n".join(note_texts))

    def set_add_mode(self):
        self._editing_slug = None
        self._imported_slug = None
        self.form_title.setText("Add Recipe")
        self.tabs.setTabEnabled(1, True)
        self.tabs.setCurrentIndex(0)

        self.name_input.clear()
        self.desc_input.clear()
        self.yield_input.clear()
        self.prep_time_input.clear()
        self.cook_time_input.clear()
        self.total_time_input.clear()
        self.source_input.clear()
        self.ingredients_input.clear()
        self.directions_input.clear()
        self.notes_input.clear()
        self.url_input.clear()
        self.import_status.clear()

    def _do_import(self):
        url = self.url_input.text().strip()
        if not url:
            self.import_status.setText("Please enter a URL.")
            return
        try:
            self.import_status.setText("Importing...")
            slug = self.client.import_from_url(url)
            self._imported_slug = slug
            recipe = self.client.get_recipe(slug)
            self.name_input.setText(recipe.get("name", ""))
            self.desc_input.setPlainText(recipe.get("description", ""))
            self.yield_input.setText(recipe.get("recipeYield", "") or "")
            self.prep_time_input.setText(recipe.get("prepTime", "") or "")
            self.cook_time_input.setText(recipe.get("performTime", "") or "")
            self.total_time_input.setText(recipe.get("totalTime", "") or "")
            self.source_input.setText(recipe.get("orgURL", "") or "")
            ingredients = recipe.get("recipeIngredient", [])
            lines = [ing.get("display") or ing.get("note", "") for ing in ingredients]
            self.ingredients_input.setPlainText("\n".join(lines))
            instructions = recipe.get("recipeInstructions", [])
            steps = [step.get("text", "") for step in instructions]
            self.directions_input.setPlainText("\n".join(steps))
            self.import_status.setText("Imported! Review and save below.")
            self.import_status.setStyleSheet("color: green;")
            self.tabs.setCurrentIndex(0)
        except Exception as e:
            self.import_status.setText(f"Import failed: {e}")
            self.import_status.setStyleSheet("color: red;")

    def _build_recipe_data(self) -> dict:
        ingredients_text = self.ingredients_input.toPlainText().strip()
        ingredient_list = []
        for line in ingredients_text.split("\n"):
            line = line.strip()
            if line:
                ingredient_list.append({"note": line, "display": line})

        directions_text = self.directions_input.toPlainText().strip()
        instruction_list = []
        for line in directions_text.split("\n"):
            line = line.strip()
            if line:
                instruction_list.append({"text": line})

        notes_text = self.notes_input.toPlainText().strip()
        notes_list = []
        for line in notes_text.split("\n"):
            line = line.strip()
            if line:
                notes_list.append({"text": line})

        return {
            "name": self.name_input.text().strip(),
            "description": self.desc_input.toPlainText().strip(),
            "recipeYield": self.yield_input.text().strip(),
            "prepTime": self.prep_time_input.text().strip(),
            "performTime": self.cook_time_input.text().strip(),
            "totalTime": self.total_time_input.text().strip(),
            "orgURL": self.source_input.text().strip(),
            "recipeIngredient": ingredient_list,
            "recipeInstructions": instruction_list,
            "notes": notes_list,
        }

    def _save(self):
        name = self.name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "Missing Name", "Recipe name is required.")
            return
        try:
            data = self._build_recipe_data()
            if self._editing_slug:
                self.client.update_recipe(self._editing_slug, data)
            elif self._imported_slug:
                self.client.update_recipe(self._imported_slug, data)
            else:
                slug = self.client.create_recipe(name)
                self.client.update_recipe(slug, data)
            self._imported_slug = None
            self.saved.emit()
        except Exception as e:
            QMessageBox.critical(self, "Save Failed", str(e))

    def _cancel(self):
        if self._imported_slug:
            try:
                self.client.delete_recipe(self._imported_slug)
            except Exception:
                pass
        self.cancelled.emit()
