from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit,
    QComboBox, QListWidget, QListWidgetItem, QPushButton, QLabel,
)
from PySide6.QtCore import Signal, Qt


class RecipeListView(QWidget):
    recipe_selected = Signal(str)  # emits slug
    add_recipe_clicked = Signal()
    refresh_clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._recipes = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)

        # Toolbar: Add + Refresh
        toolbar = QHBoxLayout()
        self.add_btn = QPushButton("+ Add Recipe")
        self.refresh_btn = QPushButton("Refresh")
        toolbar.addWidget(self.add_btn)
        toolbar.addStretch()
        toolbar.addWidget(self.refresh_btn)
        layout.addLayout(toolbar)

        # Search bar
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search recipes...")
        self.search_input.setClearButtonEnabled(True)
        layout.addWidget(self.search_input)

        # Filter dropdowns
        filter_row = QHBoxLayout()
        self.tag_filter = QComboBox()
        self.tag_filter.addItem("All Tags", "")
        filter_row.addWidget(QLabel("Tag:"))
        filter_row.addWidget(self.tag_filter)
        self.category_filter = QComboBox()
        self.category_filter.addItem("All Categories", "")
        filter_row.addWidget(QLabel("Category:"))
        filter_row.addWidget(self.category_filter)
        filter_row.addStretch()
        layout.addLayout(filter_row)

        # Recipe count
        self.count_label = QLabel("0 recipes")
        layout.addWidget(self.count_label)

        # Recipe list
        self.list_widget = QListWidget()
        layout.addWidget(self.list_widget)

        # Connect signals
        self.search_input.textChanged.connect(self._apply_filters)
        self.tag_filter.currentIndexChanged.connect(self._apply_filters)
        self.category_filter.currentIndexChanged.connect(self._apply_filters)
        self.list_widget.currentRowChanged.connect(self._on_selection_changed)
        self.add_btn.clicked.connect(self.add_recipe_clicked.emit)
        self.refresh_btn.clicked.connect(self.refresh_clicked.emit)

    def set_recipes(self, recipes: list[dict]):
        """Set the full recipe list and refresh display."""
        self._recipes = recipes
        self._apply_filters()

    def set_tags(self, tags: list[dict]):
        """Populate the tag filter dropdown."""
        self.tag_filter.clear()
        self.tag_filter.addItem("All Tags", "")
        for tag in sorted(tags, key=lambda t: t["name"]):
            self.tag_filter.addItem(tag["name"], tag["name"])

    def set_categories(self, categories: list[dict]):
        """Populate the category filter dropdown."""
        self.category_filter.clear()
        self.category_filter.addItem("All Categories", "")
        for cat in sorted(categories, key=lambda c: c["name"]):
            self.category_filter.addItem(cat["name"], cat["name"])

    def _apply_filters(self):
        search = self.search_input.text().strip().lower()
        tag = self.tag_filter.currentData() or ""
        category = self.category_filter.currentData() or ""

        filtered = self._recipes
        if search:
            filtered = [r for r in filtered if search in r["name"].lower()]
        if tag:
            filtered = [
                r for r in filtered
                if any(t["name"] == tag for t in r.get("tags", []))
            ]
        if category:
            filtered = [
                r for r in filtered
                if any(c["name"] == category for c in r.get("recipeCategory", []))
            ]

        self.list_widget.clear()
        for recipe in filtered:
            tags_str = ", ".join(t["name"] for t in recipe.get("tags", []))
            display = recipe["name"]
            if tags_str:
                display += f"  [{tags_str}]"
            item = QListWidgetItem(display)
            item.setData(Qt.ItemDataRole.UserRole, recipe["slug"])
            self.list_widget.addItem(item)

        self.count_label.setText(f"{self.list_widget.count()} recipes")

    def _on_selection_changed(self, row: int):
        if row >= 0:
            item = self.list_widget.item(row)
            slug = item.data(Qt.ItemDataRole.UserRole)
            self.recipe_selected.emit(slug)
