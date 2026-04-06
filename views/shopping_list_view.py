from collections import OrderedDict

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QLineEdit, QScrollArea, QCheckBox, QFrame,
    QMessageBox, QInputDialog, QMenu,
)
from PySide6.QtCore import Qt, Signal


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


class ShoppingListView(QWidget):
    """Main shopping list view with list selector, grouped items, and manual add."""

    add_to_list_requested = Signal()

    def __init__(self, mealie_client=None, parent=None):
        super().__init__(parent)
        self.client = mealie_client
        self._labels_by_id = {}
        self._labels_loaded = False
        self._current_list_data = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)

        title = QLabel("Shopping List")
        title.setStyleSheet("font-size: 24px; font-weight: bold;")
        layout.addWidget(title)

        top_bar = QHBoxLayout()
        self.list_combo = QComboBox()
        self.list_combo.setMinimumWidth(200)
        top_bar.addWidget(self.list_combo)

        self.new_list_btn = QPushButton("+ New List")
        top_bar.addWidget(self.new_list_btn)

        self.menu_btn = QPushButton("\u22EF")
        self.menu_btn.setFixedWidth(36)
        self.list_menu = QMenu()
        self.action_rename = self.list_menu.addAction("Rename")
        self.action_delete = self.list_menu.addAction("Delete")
        self.action_delete.setStyleSheet("color: red;")
        self.menu_btn.setMenu(self.list_menu)
        top_bar.addWidget(self.menu_btn)

        top_bar.addStretch()
        layout.addLayout(top_bar)

        sep1 = QFrame()
        sep1.setFrameShape(QFrame.Shape.HLine)
        layout.addWidget(sep1)

        add_row = QHBoxLayout()
        self.add_input = QLineEdit()
        self.add_input.setPlaceholderText("+ Add item manually")
        add_row.addWidget(self.add_input)
        self.add_btn = QPushButton("Add")
        add_row.addWidget(self.add_btn)
        layout.addLayout(add_row)

        sep2 = QFrame()
        sep2.setFrameShape(QFrame.Shape.HLine)
        layout.addWidget(sep2)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll_content = QWidget()
        self.items_layout = QVBoxLayout(self.scroll_content)
        self.items_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.scroll.setWidget(self.scroll_content)
        layout.addWidget(self.scroll, 1)

        self.empty_label = QLabel()
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setStyleSheet("color: #888; font-size: 14px; padding: 40px;")
        self.items_layout.addWidget(self.empty_label)
        self.empty_label.hide()

        footer = QHBoxLayout()
        self.counts_label = QLabel("")
        footer.addWidget(self.counts_label)
        footer.addStretch()
        self.clear_btn = QPushButton("Clear completed")
        self.clear_btn.setEnabled(False)
        footer.addWidget(self.clear_btn)
        layout.addLayout(footer)

        self.list_combo.currentIndexChanged.connect(self._on_list_selected)
        self.new_list_btn.clicked.connect(self._create_new_list)
        self.action_rename.triggered.connect(self._rename_list)
        self.action_delete.triggered.connect(self._delete_list)
        self.add_btn.clicked.connect(self._add_manual_item)
        self.add_input.returnPressed.connect(self._add_manual_item)
        self.clear_btn.clicked.connect(self._clear_completed)

    def load_lists(self):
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
        idx = self.list_combo.findData(list_id)
        if idx >= 0:
            self.list_combo.setCurrentIndex(idx)
        else:
            self.load_lists()
            idx = self.list_combo.findData(list_id)
            if idx >= 0:
                self.list_combo.setCurrentIndex(idx)

    def _load_labels_if_needed(self):
        if self._labels_loaded or not self.client:
            return
        try:
            labels = self.client.get_labels()
            self._labels_by_id = {lb["id"]: lb["name"] for lb in labels}
            self._labels_loaded = True
        except Exception:
            self._labels_by_id = {}

    def _on_list_selected(self, index=None):
        list_id = self.list_combo.currentData()
        if not list_id or not self.client:
            return
        try:
            self._current_list_data = self.client.get_shopping_list(list_id)
            self._render_items()
        except Exception as e:
            QMessageBox.critical(self, "Load Failed", str(e))

    def _render_items(self):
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

        remove_btn = QPushButton("\u00D7")
        remove_btn.setFixedWidth(28)
        remove_btn.setFixedHeight(28)
        remove_btn.setStyleSheet("color: red; border: none; font-size: 16px;")
        row_layout.addWidget(remove_btn)

        item_id = item["id"]
        checkbox.toggled.connect(lambda checked, iid=item_id, itm=item: self._toggle_item(iid, itm, checked))
        remove_btn.clicked.connect(lambda _, iid=item_id: self._remove_item(iid))

        return row

    def _toggle_item(self, item_id: str, item: dict, checked: bool):
        if not self.client:
            return
        try:
            payload = dict(item)
            payload["checked"] = checked
            self.client.update_list_item(item_id, payload)
            self._on_list_selected()
        except Exception as e:
            QMessageBox.critical(self, "Update Failed", str(e))
            self._on_list_selected()

    def _remove_item(self, item_id: str):
        if not self.client:
            return
        try:
            self.client.delete_list_item(item_id)
            self._on_list_selected()
        except Exception as e:
            QMessageBox.critical(self, "Delete Failed", str(e))

    def _add_manual_item(self):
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
        list_id = self.list_combo.currentData()
        list_name = self.list_combo.currentText()
        if not list_id or not self.client:
            return
        item_count = len(self._current_list_data.get("listItems", [])) if self._current_list_data else 0
        msg = f'Delete "{list_name}"?'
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
        while self.items_layout.count():
            child = self.items_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        self.empty_label = QLabel(message)
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setStyleSheet("color: #888; font-size: 14px; padding: 40px;")
        self.items_layout.addWidget(self.empty_label)

    def _update_footer(self, remaining: int, checked: int):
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
