# views/settings_view.py
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QMessageBox, QFormLayout,
)
from PySide6.QtCore import Signal
from api.mealie_client import MealieClient
from config import load_config, save_config


class SettingsView(QWidget):
    connection_changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)

        title = QLabel("Settings")
        title.setStyleSheet("font-size: 24px; font-weight: bold;")
        layout.addWidget(title)

        form = QFormLayout()
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("http://192.168.0.229:3000")
        form.addRow("Mealie URL:", self.url_input)

        self.token_input = QLineEdit()
        self.token_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.token_input.setPlaceholderText("API token")
        form.addRow("API Token:", self.token_input)

        layout.addLayout(form)

        btn_row = QHBoxLayout()
        self.test_btn = QPushButton("Test Connection")
        self.save_btn = QPushButton("Save")
        btn_row.addWidget(self.test_btn)
        btn_row.addWidget(self.save_btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        self.status_label = QLabel("")
        layout.addWidget(self.status_label)
        layout.addStretch()

        # Load existing config
        config = load_config()
        self.url_input.setText(config.get("mealie_url", ""))
        self.token_input.setText(config.get("mealie_api_token", ""))

        # Connect signals
        self.test_btn.clicked.connect(self._test_connection)
        self.save_btn.clicked.connect(self._save)

    def _test_connection(self):
        url = self.url_input.text().strip()
        token = self.token_input.text().strip()
        if not url or not token:
            self.status_label.setText("Please enter both URL and token.")
            return
        client = MealieClient(url, token)
        if client.check_connection():
            self.status_label.setText("Connection successful!")
            self.status_label.setStyleSheet("color: green;")
        else:
            self.status_label.setText("Connection failed. Check URL and token.")
            self.status_label.setStyleSheet("color: red;")

    def _save(self):
        url = self.url_input.text().strip()
        token = self.token_input.text().strip()
        if not url or not token:
            QMessageBox.warning(self, "Missing Fields", "Please enter both URL and token.")
            return
        # Validate connection before saving
        client = MealieClient(url, token)
        if not client.check_connection():
            reply = QMessageBox.question(
                self, "Connection Failed",
                "Could not connect to Mealie. Save anyway?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.No:
                return
        config = load_config()
        config["mealie_url"] = url
        config["mealie_api_token"] = token
        save_config(config)
        self.status_label.setText("Settings saved.")
        self.status_label.setStyleSheet("color: green;")
        self.connection_changed.emit()
