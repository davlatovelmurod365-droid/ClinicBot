"""
To'lov usullari (provayderlar).

Hozir faqat "demo" bor: pul yechmaydi va faqat namoyish klinikasida
ishlaydi. Haqiqiy provayder ulanganda:

1. PaymentProvider dan yangi klass yoziladi (masalan, ClickProvider):
   begin() bemorga beriladigan to'lov havolasini qaytaradi.
2. Provayder xabarini qabul qiladigan manzil imzoni tekshiradi va
   confirm_payment() ni chaqiradi.
3. Klass PROVIDERS ro'yxatiga qo'shiladi.

Kalitlar kodga emas, .env ga yoziladi.
"""
import uuid

from repositories.payment_repository import (
    PaymentError,
    confirm_payment,
    start_payment,
)
from services.features import demo_payment_enabled


class PaymentProvider:
    code = None

    def is_available(self, clinic_id):
        raise NotImplementedError

    def begin(self, payment):
        """To'lov havolasini yoki None qaytaradi (havola kerak bo'lmasa)."""
        raise NotImplementedError


class DemoProvider(PaymentProvider):
    """Haqiqiy pul yechilmaydi: tasdiqni provayder o'rniga o'zi yuboradi."""

    code = "demo"

    def is_available(self, clinic_id):
        return demo_payment_enabled(clinic_id)

    def begin(self, payment):
        confirm_payment(
            payment["payment_id"], self.code, payment["amount"],
            f"DEMO-{uuid.uuid4().hex}",
        )


PROVIDERS = {provider.code: provider for provider in (DemoProvider(),)}


def pay(method, appointment_id, patient_telegram_id, clinic_id):
    """Bemor to'lov tugmasini bosganda chaqiriladi."""
    provider = PROVIDERS.get(method)

    if provider is None or not provider.is_available(clinic_id):
        raise PaymentError("unavailable")

    payment = start_payment(
        appointment_id, patient_telegram_id, clinic_id, provider.code
    )

    if not payment["already_paid"]:
        payment["url"] = provider.begin(payment)

    return payment
