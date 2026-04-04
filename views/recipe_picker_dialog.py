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
