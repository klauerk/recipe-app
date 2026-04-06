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
