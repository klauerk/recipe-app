import unittest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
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
        self.assertEqual(dlg.list_widget.item(0).data(Qt.ItemDataRole.UserRole), "tacos")

    def test_shows_all_when_search_empty(self):
        dlg = RecipePickerDialog(self._make_recipes())
        dlg.search_input.setText("")
        self.assertEqual(dlg.list_widget.count(), 3)

    def test_selected_recipe_returns_slug(self):
        dlg = RecipePickerDialog(self._make_recipes())
        dlg.list_widget.setCurrentRow(0)
        self.assertIsNotNone(dlg.selected_slug())
