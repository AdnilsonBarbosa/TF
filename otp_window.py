from PySide6.QtWidgets import (
    QWidget, QVBoxLayout,
    QLabel, QLineEdit, QPushButton,
    QMessageBox
)

from auth_service import auth_service
from dashboard import Dashboard


class OTPWindow(QWidget):
    def __init__(self, phone):
        super().__init__()

        self.phone = phone

        self.setWindowTitle("Verificação OTP")
        self.resize(300, 180)

        layout = QVBoxLayout()

        self.label = QLabel("Digite o código enviado")
        self.code_input = QLineEdit()

        self.btn = QPushButton("Confirmar")
        self.btn.clicked.connect(self.verify)

        layout.addWidget(self.label)
        layout.addWidget(self.code_input)
        layout.addWidget(self.btn)

        self.setLayout(layout)

    def verify(self):
        code = self.code_input.text()

        if auth_service.verify_otp(self.phone, code):
            self.dashboard = Dashboard(self.phone)
            self.dashboard.show()
            self.close()
        else:
            QMessageBox.warning(self, "Erro", "Código inválido")