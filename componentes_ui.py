from PySide6.QtWidgets import QWidget, QCheckBox

class Switch(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(50, 25)
        self.checkbox = QCheckBox(self)
        self.checkbox.setGeometry(0, 0, 50, 25)
        self.checkbox.setStyleSheet("""            QCheckBox::indicator {
                width: 50px;
                height: 25px;
            }
            QCheckBox::indicator:unchecked {
                background-color: #ccc;
                border-radius: 12px;
            }
            QCheckBox::indicator:checked {
                background-color: #4CAF50;
                border-radius: 12px;
            }
        """)

    def isChecked(self):
        return self.checkbox.isChecked()

    def stateChanged(self, func):
        self.checkbox.stateChanged.connect(func)
