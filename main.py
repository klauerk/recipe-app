# main.py
import sys
from PySide6.QtWidgets import QApplication, QSplitter, QStackedWidget, QMessageBox, QWidget, QHBoxLayout
from PySide6.QtCore import Qt
from views.main_window import MainWindow
from views.recipe_list import RecipeListView
from views.recipe_detail import RecipeDetailView
from views.recipe_form import RecipeFormView
from views.settings_view import SettingsView
from views.meal_plan_view import MealPlanView
from api.mealie_client import MealieClient, MealieApiError, MealieAuthError
from config import load_config, is_configured


class App:
    def __init__(self):
        self.qapp = QApplication(sys.argv)
        self.client = None
        self.window = MainWindow()

        # Create views
        self.recipe_list = RecipeListView()
        self.recipe_detail = RecipeDetailView()
        self.recipe_form = RecipeFormView(mealie_client=None)
        self.settings_view = SettingsView()
        self.meal_plan_view = MealPlanView(mealie_client=None)

        # Right panel: stacked widget holding detail and form views
        self.right_stack = QStackedWidget()
        self.right_stack.addWidget(self.recipe_detail)   # index 0
        self.right_stack.addWidget(self.recipe_form)      # index 1

        # Recipe page: splitter with list on left, right stack on right
        self.recipe_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.recipe_splitter.addWidget(self.recipe_list)
        self.recipe_splitter.addWidget(self.right_stack)
        self.recipe_splitter.setSizes([350, 650])

        # Install pages
        self.window.set_page_widget(0, self.recipe_splitter)
        self.window.set_page_widget(1, self.meal_plan_view)
        self.window.set_page_widget(3, self.settings_view)

        # Connect signals
        self.recipe_list.recipe_selected.connect(self._on_recipe_selected)
        self.recipe_list.add_recipe_clicked.connect(self._show_add_form)
        self.recipe_list.refresh_clicked.connect(self._load_recipes)
        self.recipe_detail.edit_clicked.connect(self._show_edit_form)
        self.recipe_detail.delete_clicked.connect(self._delete_recipe)
        self.recipe_form.saved.connect(self._on_form_saved)
        self.recipe_form.cancelled.connect(self._on_form_cancelled)
        self.settings_view.connection_changed.connect(self._on_settings_changed)
        self.window.stack.currentChanged.connect(self._on_page_changed)

        # Initialize connection
        if is_configured():
            self._init_client()
        else:
            self.window._switch_page(3)

    def _init_client(self):
        config = load_config()
        self.client = MealieClient(config["mealie_url"], config["mealie_api_token"])
        self.recipe_form.client = self.client
        self.meal_plan_view.client = self.client
        self.recipe_detail.set_api_token(config["mealie_api_token"])
        if not self.client.check_connection():
            msg = QMessageBox(self.window)
            msg.setIcon(QMessageBox.Icon.Warning)
            msg.setWindowTitle("Connection Failed")
            msg.setText("Could not connect to Mealie.")
            retry_btn = msg.addButton("Retry", QMessageBox.ButtonRole.AcceptRole)
            settings_btn = msg.addButton("Settings", QMessageBox.ButtonRole.RejectRole)
            msg.exec()
            if msg.clickedButton() == retry_btn:
                self._init_client()
                return
            else:
                self.window._switch_page(3)
                return
        self._load_recipes()

    def _load_recipes(self):
        if not self.client:
            return
        try:
            recipes = self.client.get_all_recipes()
            self.recipe_list.set_recipes(recipes)
            tags = self.client.get_tags()
            self.recipe_list.set_tags(tags)
            categories = self.client.get_categories()
            self.recipe_list.set_categories(categories)
            self.meal_plan_view.set_recipes(recipes)
        except MealieAuthError:
            QMessageBox.warning(self.window, "Auth Failed", "API token is invalid. Please update in Settings.")
            self.window._switch_page(3)
        except MealieApiError as e:
            QMessageBox.warning(self.window, "Load Failed", str(e))

    def _on_recipe_selected(self, slug: str):
        if not self.client:
            return
        try:
            recipe = self.client.get_recipe(slug)
            image_url = self.client.get_image_url(recipe["id"])
            self.recipe_detail.show_recipe(recipe, image_url)
        except MealieApiError as e:
            QMessageBox.warning(self.window, "Load Failed", str(e))

    def _show_add_form(self):
        self.recipe_form.set_add_mode()
        self.right_stack.setCurrentIndex(1)

    def _show_edit_form(self, slug: str):
        if not self.client:
            return
        try:
            recipe = self.client.get_recipe(slug)
            self.recipe_form.set_edit_mode(recipe)
            self.right_stack.setCurrentIndex(1)
        except MealieAuthError:
            QMessageBox.warning(self.window, "Auth Failed", "API token is invalid. Please update in Settings.")
            self.window._switch_page(3)
        except MealieApiError as e:
            QMessageBox.warning(self.window, "Load Failed", str(e))

    def _on_form_saved(self):
        self.right_stack.setCurrentIndex(0)
        self.recipe_detail.clear()
        self._load_recipes()

    def _on_form_cancelled(self):
        self.right_stack.setCurrentIndex(0)

    def _delete_recipe(self, slug: str):
        reply = QMessageBox.question(
            self.window, "Delete Recipe",
            f"Are you sure you want to delete this recipe?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.client.delete_recipe(slug)
                self.recipe_detail.clear()
                self._load_recipes()
            except MealieApiError as e:
                QMessageBox.critical(self.window, "Delete Failed", str(e))

    def _on_page_changed(self, index: int):
        if index == 1:  # Meal Plan page
            if self.client:
                self.meal_plan_view.load_week()

    def _on_settings_changed(self):
        self._init_client()
        if self.client and self.client.check_connection():
            self.window._switch_page(0)

    def run(self):
        self.window.show()
        sys.exit(self.qapp.exec())


def main():
    app = App()
    app.run()


if __name__ == "__main__":
    main()
