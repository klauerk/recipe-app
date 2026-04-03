import sys
from PySide6.QtWidgets import QApplication
from views.main_window import MainWindow
from views.settings_view import SettingsView
from config import load_config, is_configured


def main():
    app = QApplication(sys.argv)
    window = MainWindow()

    settings_view = SettingsView()
    window.set_page_widget(3, settings_view)

    # If not configured, start on settings page
    if not is_configured():
        window._switch_page(3)

    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
