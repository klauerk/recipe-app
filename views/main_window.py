from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QPushButton, QStackedWidget, QLabel, QFrame,
)
from PySide6.QtCore import Qt


class SidebarButton(QPushButton):
    """A styled sidebar navigation button."""

    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setCheckable(True)
        self.setFixedWidth(200)
        self.setFixedHeight(48)
        self.setCursor(Qt.CursorShape.PointingHandCursor)


class MainWindow(QMainWindow):
    def __init__(self, mealie_client=None):
        super().__init__()
        self.client = mealie_client
        self.setWindowTitle("Recipe Manager")
        self.setMinimumSize(900, 600)
        self.resize(1200, 800)

        # Central widget
        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Sidebar
        sidebar = QFrame()
        sidebar.setFixedWidth(200)
        sidebar.setObjectName("sidebar")
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(0, 8, 0, 8)
        sidebar_layout.setSpacing(4)

        self.btn_recipes = SidebarButton("Recipes")
        self.btn_mealplan = SidebarButton("Meal Plan")
        self.btn_shopping = SidebarButton("Shopping")
        self.btn_settings = SidebarButton("Settings")

        # Meal Plan and Shopping are disabled until Phase 2/3
        self.btn_mealplan.setEnabled(False)
        self.btn_shopping.setEnabled(False)

        sidebar_layout.addWidget(self.btn_recipes)
        sidebar_layout.addWidget(self.btn_mealplan)
        sidebar_layout.addWidget(self.btn_shopping)
        sidebar_layout.addStretch()
        sidebar_layout.addWidget(self.btn_settings)

        # Content area
        self.stack = QStackedWidget()

        # Placeholder pages (will be replaced with real views)
        self.recipe_page = QLabel("Recipes Page")
        self.recipe_page.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.mealplan_page = QLabel("Meal Plan (Coming Soon)")
        self.mealplan_page.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.shopping_page = QLabel("Shopping List (Coming Soon)")
        self.shopping_page.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.settings_page = QLabel("Settings Page")
        self.settings_page.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.stack.addWidget(self.recipe_page)      # index 0
        self.stack.addWidget(self.mealplan_page)     # index 1
        self.stack.addWidget(self.shopping_page)     # index 2
        self.stack.addWidget(self.settings_page)     # index 3

        layout.addWidget(sidebar)
        layout.addWidget(self.stack, 1)

        # Connect sidebar buttons
        self.sidebar_buttons = [
            self.btn_recipes, self.btn_mealplan,
            self.btn_shopping, self.btn_settings,
        ]
        for i, btn in enumerate(self.sidebar_buttons):
            btn.clicked.connect(lambda checked, idx=i: self._switch_page(idx))

        # Start on Recipes page
        self._switch_page(0)

    def _switch_page(self, index: int):
        self.stack.setCurrentIndex(index)
        for i, btn in enumerate(self.sidebar_buttons):
            btn.setChecked(i == index)

    def set_page_widget(self, index: int, widget: QWidget):
        """Replace a placeholder page with a real widget."""
        old = self.stack.widget(index)
        self.stack.removeWidget(old)
        old.deleteLater()
        self.stack.insertWidget(index, widget)
