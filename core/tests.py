from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from .models import Product, Inventory, Dealer, Order, OrderItem

# Create your tests here.

class OrderFlowTests(APITestCase):

    def setUp(self):
        # Create a product
        self.product = Product.objects.create(name="Brake Pad", sku="BP001", price=500)
        Inventory.objects.create(product=self.product, quantity=100)

        # Create a dealer
        self.dealer = Dealer.objects.create(name="ABC Motors", email="abc@example.com", phone="1234567890")

    def test_create_draft_order(self):
        url = reverse('order-list')  
        data = {
            "dealer": self.dealer.id,
            "items": [
                {"product": self.product.id, "quantity": 10}
            ]
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['total_amount'], '5000.00')
        self.assertEqual(response.data['status'], 'DRAFT')

    def test_confirm_order_success(self):
        # Create draft order
        order = Order.objects.create(dealer=self.dealer)
        OrderItem.objects.create(order=order, product=self.product, quantity=10, unit_price=self.product.price)
        order.total_amount = 5000
        order.save()

        url = reverse('order-confirm', args=[order.id])  
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_CONFIRMED)
        self.assertEqual(order.items.first().product.inventory.quantity, 90)  # Stock reduced

    def test_confirm_order_insufficient_stock(self):
        self.product.inventory.quantity = 5
        self.product.inventory.save()

        order = Order.objects.create(dealer=self.dealer)
        OrderItem.objects.create(order=order, product=self.product, quantity=10, unit_price=self.product.price)
        order.total_amount = 5000
        order.save()

        url = reverse('order-confirm', args=[order.id])
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('Insufficient stock', response.data['error'])

    def test_deliver_order_success(self):
        # Create confirmed order
        order = Order.objects.create(dealer=self.dealer, status=Order.STATUS_CONFIRMED)
        OrderItem.objects.create(order=order, product=self.product, quantity=10, unit_price=self.product.price)
        order.total_amount = 5000
        order.save()

        url = reverse('order-deliver', args=[order.id])  
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_DELIVERED)

    def test_edit_confirmed_order_not_allowed(self):
        order = Order.objects.create(dealer=self.dealer, status=Order.STATUS_CONFIRMED)
        url = reverse('order-detail', args=[order.id])
        data = {"dealer": self.dealer.id}
        response = self.client.put(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Only draft orders can be edited", response.data['error'])
