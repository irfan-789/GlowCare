from django.test import TestCase
from django.urls import reverse


class DemoPaymentQrTests(TestCase):
    def test_returns_svg_for_valid_demo_payment(self):
        response = self.client.get(
            reverse("demo-payment-qr"),
            {"reference": "GC-DEMO-A1B2C3D4", "amount": "48.00"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/svg+xml")
        self.assertIn(b"<svg", response.content)

    def test_rejects_invalid_demo_payment_amount(self):
        response = self.client.get(
            reverse("demo-payment-qr"),
            {"reference": "GC-DEMO-A1B2C3D4", "amount": "-1"},
        )

        self.assertEqual(response.status_code, 400)
