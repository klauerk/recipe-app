# views/recipe_detail.py
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QScrollArea, QFrame,
)
from PySide6.QtCore import Signal, Qt, QThread, QObject
from PySide6.QtGui import QPixmap
import requests


class ImageLoader(QObject):
    """Loads images in a background thread."""
    finished = Signal(bytes)  # emits image data
    failed = Signal()

    def __init__(self, url: str, api_token: str = None):
        super().__init__()
        self.url = url
        self.api_token = api_token

    def run(self):
        try:
            headers = {}
            if self.api_token:
                headers["Authorization"] = f"Bearer {self.api_token}"
            resp = requests.get(self.url, timeout=5, headers=headers)
            if resp.status_code == 200:
                self.finished.emit(resp.content)
                return
        except Exception:
            pass
        self.failed.emit()


class RecipeDetailView(QWidget):
    edit_clicked = Signal(str)    # emits slug
    delete_clicked = Signal(str)  # emits slug
    shopping_clicked = Signal(str, str)  # emits (recipe_id, recipe_name)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_slug = None
        self._current_recipe_id = ""
        self._current_name = ""
        self._image_url = None
        self._api_token = None

        # Scroll area for content
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        content = QWidget()
        self._layout = QVBoxLayout(content)
        self._layout.setContentsMargins(16, 16, 16, 16)
        self._layout.setSpacing(12)

        # Action buttons
        btn_row = QHBoxLayout()
        self.edit_btn = QPushButton("Edit")
        self.delete_btn = QPushButton("Delete")
        self.delete_btn.setStyleSheet("color: red;")
        self.shopping_btn = QPushButton("Add to Shopping List")
        btn_row.addWidget(self.edit_btn)
        btn_row.addWidget(self.delete_btn)
        btn_row.addWidget(self.shopping_btn)
        btn_row.addStretch()
        self._layout.addLayout(btn_row)

        # Image
        self.image_label = QLabel()
        self.image_label.setFixedHeight(200)
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._layout.addWidget(self.image_label)

        # Title
        self.title_label = QLabel()
        self.title_label.setStyleSheet("font-size: 28px; font-weight: bold;")
        self.title_label.setWordWrap(True)
        self._layout.addWidget(self.title_label)

        # Description
        self.desc_label = QLabel()
        self.desc_label.setWordWrap(True)
        self._layout.addWidget(self.desc_label)

        # Metadata (servings, time, source)
        self.meta_label = QLabel()
        self.meta_label.setWordWrap(True)
        self.meta_label.setOpenExternalLinks(True)
        self._layout.addWidget(self.meta_label)

        # Ingredients
        self.ingredients_header = QLabel("Ingredients")
        self.ingredients_header.setStyleSheet("font-size: 18px; font-weight: bold;")
        self._layout.addWidget(self.ingredients_header)
        self.ingredients_label = QLabel()
        self.ingredients_label.setWordWrap(True)
        self._layout.addWidget(self.ingredients_label)

        # Directions
        self.directions_header = QLabel("Directions")
        self.directions_header.setStyleSheet("font-size: 18px; font-weight: bold;")
        self._layout.addWidget(self.directions_header)
        self.directions_label = QLabel()
        self.directions_label.setWordWrap(True)
        self._layout.addWidget(self.directions_label)

        # Notes
        self.notes_header = QLabel("Notes")
        self.notes_header.setStyleSheet("font-size: 18px; font-weight: bold;")
        self._layout.addWidget(self.notes_header)
        self.notes_label = QLabel()
        self.notes_label.setWordWrap(True)
        self._layout.addWidget(self.notes_label)

        # Nutrition
        self.nutrition_header = QLabel("Nutrition")
        self.nutrition_header.setStyleSheet("font-size: 18px; font-weight: bold;")
        self._layout.addWidget(self.nutrition_header)
        self.nutrition_label = QLabel()
        self.nutrition_label.setWordWrap(True)
        self._layout.addWidget(self.nutrition_label)

        self._layout.addStretch()

        # Image loading thread
        self._image_thread = None

        scroll.setWidget(content)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

        # Connect buttons
        self.edit_btn.clicked.connect(lambda: self.edit_clicked.emit(self._current_slug))
        self.delete_btn.clicked.connect(lambda: self.delete_clicked.emit(self._current_slug))
        self.shopping_btn.clicked.connect(
            lambda: self.shopping_clicked.emit(self._current_recipe_id, self._current_name)
        )

        # Start with empty state
        self.clear()

    def clear(self):
        """Show empty state."""
        self._current_slug = None
        self.title_label.setText("Select a recipe")
        self.desc_label.hide()
        self.meta_label.hide()
        self.image_label.hide()
        self.ingredients_header.hide()
        self.ingredients_label.hide()
        self.directions_header.hide()
        self.directions_label.hide()
        self.notes_header.hide()
        self.notes_label.hide()
        self.nutrition_header.hide()
        self.nutrition_label.hide()
        self.edit_btn.hide()
        self.delete_btn.hide()
        self.shopping_btn.hide()
        self._current_recipe_id = ""
        self._current_name = ""

    def set_api_token(self, token: str):
        """Set the API token for authenticated image requests."""
        self._api_token = token

    def show_recipe(self, recipe: dict, image_url: str = None):
        """Display a full recipe."""
        self._current_slug = recipe.get("slug", "")
        self._current_recipe_id = recipe.get("id", "")
        self._current_name = recipe.get("name", "")
        self._image_url = image_url

        # Title
        self.title_label.setText(recipe.get("name", "Untitled"))

        # Description
        desc = recipe.get("description", "")
        if desc:
            self.desc_label.setText(desc)
            self.desc_label.show()
        else:
            self.desc_label.hide()

        # Metadata
        meta_parts = []
        if recipe.get("recipeYield"):
            meta_parts.append(f"<b>Servings:</b> {recipe['recipeYield']}")
        if recipe.get("prepTime"):
            meta_parts.append(f"<b>Prep:</b> {recipe['prepTime']}")
        if recipe.get("performTime"):
            meta_parts.append(f"<b>Cook:</b> {recipe['performTime']}")
        if recipe.get("totalTime"):
            meta_parts.append(f"<b>Total:</b> {recipe['totalTime']}")
        org_url = recipe.get("orgURL", "")
        if org_url:
            if org_url.startswith("http"):
                meta_parts.append(f'<b>Source:</b> <a href="{org_url}">{org_url}</a>')
            else:
                meta_parts.append(f"<b>Source:</b> {org_url}")
        if meta_parts:
            self.meta_label.setText(" | ".join(meta_parts))
            self.meta_label.show()
        else:
            self.meta_label.hide()

        # Image
        if image_url:
            self._load_image(image_url)
        else:
            self.image_label.hide()

        # Ingredients
        ingredients = recipe.get("recipeIngredient", [])
        if ingredients:
            lines = []
            for ing in ingredients:
                display = ing.get("display") or ing.get("note", "")
                if display:
                    lines.append(f"- {display}")
            self.ingredients_label.setText("\n".join(lines))
            self.ingredients_header.show()
            self.ingredients_label.show()
        else:
            self.ingredients_header.hide()
            self.ingredients_label.hide()

        # Directions
        instructions = recipe.get("recipeInstructions", [])
        if instructions:
            lines = []
            for i, step in enumerate(instructions, 1):
                text = step.get("text", "")
                if text:
                    lines.append(f"{i}. {text}")
            self.directions_label.setText("\n".join(lines))
            self.directions_header.show()
            self.directions_label.show()
        else:
            self.directions_header.hide()
            self.directions_label.hide()

        # Notes
        notes = recipe.get("notes", [])
        if notes:
            note_texts = [n.get("text", "") for n in notes if n.get("text")]
            if note_texts:
                self.notes_label.setText("\n".join(note_texts))
                self.notes_header.show()
                self.notes_label.show()
            else:
                self.notes_header.hide()
                self.notes_label.hide()
        else:
            self.notes_header.hide()
            self.notes_label.hide()

        # Nutrition
        nutrition = recipe.get("nutrition", {})
        if nutrition:
            fields = {
                "calories": "Calories", "fatContent": "Fat",
                "proteinContent": "Protein", "carbohydrateContent": "Carbs",
                "fiberContent": "Fiber", "sugarContent": "Sugar",
                "sodiumContent": "Sodium",
            }
            items = []
            for key, label in fields.items():
                val = nutrition.get(key)
                if val:
                    items.append(f"<b>{label}:</b> {val}")
            if items:
                self.nutrition_label.setText(" | ".join(items))
                self.nutrition_header.show()
                self.nutrition_label.show()
            else:
                self.nutrition_header.hide()
                self.nutrition_label.hide()
        else:
            self.nutrition_header.hide()
            self.nutrition_label.hide()

        # Show action buttons
        self.edit_btn.show()
        self.delete_btn.show()
        self.shopping_btn.show()

    def _load_image(self, url: str):
        """Fetch and display a recipe image asynchronously."""
        # Clean up previous thread
        if self._image_thread and self._image_thread.isRunning():
            self._image_thread.quit()
            self._image_thread.wait()

        self._image_thread = QThread()
        loader = ImageLoader(url, api_token=self._api_token)
        loader.moveToThread(self._image_thread)
        self._image_thread.started.connect(loader.run)
        loader.finished.connect(self._on_image_loaded)
        loader.failed.connect(lambda: self.image_label.hide())
        loader.finished.connect(self._image_thread.quit)
        loader.failed.connect(self._image_thread.quit)
        self._image_thread.finished.connect(loader.deleteLater)
        # prevent garbage collection
        self._image_loader = loader
        self._image_thread.start()

    def _on_image_loaded(self, data: bytes):
        """Handle image data received from background thread."""
        pixmap = QPixmap()
        pixmap.loadFromData(data)
        if not pixmap.isNull():
            scaled = pixmap.scaledToHeight(
                200, Qt.TransformationMode.SmoothTransformation
            )
            self.image_label.setPixmap(scaled)
            self.image_label.show()
        else:
            self.image_label.hide()
