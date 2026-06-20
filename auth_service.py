import random

class AuthService:
    def __init__(self):
        self.otp_store = {}

    def generate_otp(self, phone):
        code = str(random.randint(100000, 999999))
        self.otp_store[phone] = code
        print(f"[DEBUG OTP] {phone} -> {code}")  # simulação SMS
        return code

    def verify_otp(self, phone, code):
        return self.otp_store.get(phone) == code


auth_service = AuthService()