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
