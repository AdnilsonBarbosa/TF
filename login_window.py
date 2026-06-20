from PySide6.QtWidgets import (
    QWidget, QVBoxLayout,
    QLabel, QLineEdit, QPushButton
)

from auth_service import auth_service
from otp_window import OTPWindow


class LoginWindow(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("PlastCV - Login")
        self.resize(350, 200)

        layout = QVBoxLayout()

        self.label = QLabel("Digite o seu número de telefone")
        self.phone_input = QLineEdit()
        self.phone_input.setPlaceholderText("+238 9xx xxx xxx")

        self.btn = QPushButton("Enviar código")
        self.btn.clicked.connect(self.send_code)

        layout.addWidget(self.label)
        layout.addWidget(self.phone_input)
        layout.addWidget(self.btn)

        self.setLayout(layout)

    def send_code(self):
        self.phone = self.phone_input.text()

        auth_service.generate_otp(self.phone)

        self.otp_window = OTPWindow(self.phone)
        self.otp_window.show()

        self.close()