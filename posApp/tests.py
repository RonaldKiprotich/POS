from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Category, Products, Sales, salesItems


class PointOfSaleTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="cashier",
            password="test-password-123",
        )
        self.category = Category.objects.create(name="Drinks", description="Beverages")
        self.product = Products.objects.create(
            code="DRK-001",
            category_id=self.category,
            name="Water",
            description="Bottled water",
            price=Decimal("10.50"),
            status=1,
        )
        self.client.force_login(self.user)

    def test_login_page_renders(self):
        self.client.logout()
        response = self.client.get(reverse("login"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Username")

    def test_dashboard_renders_for_authenticated_user(self):
        response = self.client.get(reverse("home-page"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Dashboard")

    def test_dashboard_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse("home-page"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)

    def test_checkout_calculates_tax_and_uses_database_price(self):
        response = self.client.post(reverse("save-pos"), {
            "product_id[]": [str(self.product.pk)],
            "qty[]": ["2"],
            "price[]": ["0.01"],
            "sub_total": "0.01",
            "tax": "10",
            "tax_amount": "0",
            "grand_total": "0.01",
            "tendered_amount": "25.00",
            "amount_change": "999",
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "success")
        sale = Sales.objects.get()
        self.assertEqual(sale.sub_total, Decimal("21.00"))
        self.assertEqual(sale.tax_amount, Decimal("2.10"))
        self.assertEqual(sale.grand_total, Decimal("23.10"))
        self.assertEqual(sale.amount_change, Decimal("1.90"))
        item = salesItems.objects.get(sale_id=sale)
        self.assertEqual(item.price, Decimal("10.50"))
        self.assertEqual(item.total, Decimal("21.00"))

    def test_checkout_rejects_underpayment_without_saving_sale(self):
        response = self.client.post(reverse("save-pos"), {
            "product_id[]": [str(self.product.pk)],
            "qty[]": ["1"],
            "tax": "0",
            "tendered_amount": "5.00",
        })
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Sales.objects.count(), 0)

    def test_receipt_shows_saved_transaction(self):
        sale = Sales.objects.create(
            code="POS-TEST-0001",
            sub_total=Decimal("10.50"),
            tax=Decimal("0"),
            tax_amount=Decimal("0"),
            grand_total=Decimal("10.50"),
            tendered_amount=Decimal("20.00"),
            amount_change=Decimal("9.50"),
        )
        salesItems.objects.create(
            sale_id=sale,
            product_id=self.product,
            price=Decimal("10.50"),
            qty=Decimal("1"),
            total=Decimal("10.50"),
        )
        response = self.client.get(reverse("receipt-modal"), {"id": sale.pk})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "POS-TEST-0001")
        self.assertContains(response, "Water")

    def test_product_used_in_sales_is_archived_not_deleted(self):
        sale = Sales.objects.create(
            code="POS-TEST-0002",
            sub_total=Decimal("10.50"),
            grand_total=Decimal("10.50"),
            tendered_amount=Decimal("10.50"),
        )
        salesItems.objects.create(
            sale_id=sale,
            product_id=self.product,
            price=Decimal("10.50"),
            qty=Decimal("1"),
            total=Decimal("10.50"),
        )
        response = self.client.post(reverse("delete-product"), {"id": self.product.pk})
        self.assertEqual(response.status_code, 200)
        self.product.refresh_from_db()
        self.assertEqual(self.product.status, 0)
        self.assertTrue(salesItems.objects.filter(product_id=self.product).exists())
