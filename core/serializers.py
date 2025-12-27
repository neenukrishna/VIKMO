from rest_framework import serializers
from .models import Product, Inventory, Dealer, Order, OrderItem


class InventorySerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(
        source='product.name',
        read_only=True
    )
    sku = serializers.CharField(
        source='product.sku',
        read_only=True
    )

    class Meta:
        model = Inventory
        fields = ['id', 'product', 'product_name', 'sku', 'quantity', 'updated_at']
        read_only_fields = ['product']


class ProductSerializer(serializers.ModelSerializer):
    inventory = InventorySerializer(read_only=True)

    class Meta:
        model = Product
        fields = [
            'id',
            'name',
            'sku',
            'price',
            'inventory',
            'created_at',
            'updated_at'
        ]


class DealerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Dealer
        fields = ['id', 'name', 'email', 'phone', 'address', 'created_at']


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = ['id', 'product', 'quantity', 'unit_price', 'line_total']
        read_only_fields = ['unit_price', 'line_total']


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = [
            'id',
            'order_number',
            'dealer',
            'status',
            'total_amount',
            'items',
            'created_at'
        ]
        read_only_fields = ['order_number', 'status', 'total_amount']
