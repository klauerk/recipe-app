from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel, QRadioButton, QDialogButtonBox,
    QLineEdit, QHBoxLayout,
)


class GenerateChoiceDialog(QDialog):
    """Dialog asking how to handle adding recipes to an existing shopping list."""

    APPEND = "append"
    REPLACE = "replace"
    CREATE_NEW = "create_new"

    def __init__(self, existing_item_count: int = 0,
                 default_new_name: str = "", parent=None):
        super().__init__(parent)
        self.setWindowTitle("Generate Shopping List")
        self.setMinimumWidth(350)

        layout = QVBoxLayout(self)

        layout.addWidget(QLabel("How would you like to add these recipes?"))

        self.radio_append = QRadioButton("Append to existing list")
        self.radio_append.setChecked(True)
        layout.addWidget(self.radio_append)

        replace_text = "Replace existing list"
        if existing_item_count > 0:
            replace_text += f" (removes {existing_item_count} current items)"
        self.radio_replace = QRadioButton(replace_text)
        layout.addWidget(self.radio_replace)

        self.radio_create = QRadioButton("Create a new list:")
        layout.addWidget(self.radio_create)

        # Name input for new list, enabled only when create-new is selected
        name_row = QHBoxLayout()
        name_row.addSpacing(24)
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("List name")
        self.name_input.setText(default_new_name)
        self.name_input.setEnabled(False)
        name_row.addWidget(self.name_input)
        layout.addLayout(name_row)

        self.radio_create.toggled.connect(self.name_input.setEnabled)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def chosen_action(self) -> str:
        """Return APPEND, REPLACE, or CREATE_NEW."""
        if self.radio_replace.isChecked():
            return self.REPLACE
        if self.radio_create.isChecked():
            return self.CREATE_NEW
        return self.APPEND

    def new_list_name(self) -> str:
        """Return the name entered for a new list (only relevant if CREATE_NEW chosen)."""
        return self.name_input.text().strip()
