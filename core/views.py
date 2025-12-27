from django.db import transaction
from django.shortcuts import get_object_or_404
from django.db.models import ProtectedError
from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import action
from django.db.models import Sum,Q


from .models import Product, Inventory, Dealer, Order, OrderItem,InventoryLog
from .serializers import ProductSerializer, DealerSerializer, OrderSerializer,InventorySerializer


# Product ViewSet
class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer

    # Auto-create inventory when product is created
    def perform_create(self, serializer):
        product = serializer.save()
        Inventory.objects.create(product=product)

    def destroy(self, request, *args, **kwargs):
        product = self.get_object()
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {"error": "Cannot delete product because it has existing orders"},
                status=status.HTTP_400_BAD_REQUEST
            )

# Dealer ViewSet
class DealerViewSet(viewsets.ModelViewSet):
    queryset = Dealer.objects.all()
    serializer_class = DealerSerializer

    def destroy(self, request, *args, **kwargs):
        dealer = self.get_object()
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {"error": "Cannot delete dealer because they have existing orders"},
                status=status.HTTP_400_BAD_REQUEST
            )

# Order ViewSet
class OrderViewSet(viewsets.ModelViewSet):
    queryset = Order.objects.all()
    serializer_class = OrderSerializer

    # Create Draft Order
    def create(self, request, *args, **kwargs):
        dealer_id = request.data.get('dealer')
        items_data = request.data.get('items', [])

        if not dealer_id:
            return Response(
                {"error": "Dealer is required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not items_data:
            return Response(
                {"error": "Order must contain at least one item"},
                status=status.HTTP_400_BAD_REQUEST
            )

        with transaction.atomic():
            order = Order.objects.create(dealer_id=dealer_id)
            total = 0

            for item in items_data:
                product = get_object_or_404(Product, id=item['product'])
                quantity = int(item['quantity'])

                if quantity <= 0:
                    return Response(
                        {"error": "Quantity must be greater than zero"},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                order_item = OrderItem.objects.create(
                    order=order,
                    product=product,
                    quantity=quantity,
                    unit_price=product.price
                )
                total += order_item.line_total

            order.total_amount = total
            order.save()

        serializer = self.get_serializer(order)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    # Prevent editing confirmed / delivered orders
    def update(self, request, *args, **kwargs):
        order = self.get_object()
        if order.status != Order.STATUS_DRAFT:
            return Response(
                {"error": "Only draft orders can be edited"},
                status=status.HTTP_400_BAD_REQUEST
            )
        return super().update(request, *args, **kwargs)

    # Delete order : restore stock if confirmed
    def destroy(self, request, *args, **kwargs):
        order = self.get_object()

        if order.status == Order.STATUS_DELIVERED:
            return Response(
                {"error": "Delivered orders cannot be deleted"},
                status=status.HTTP_400_BAD_REQUEST
            )

        if order.status == Order.STATUS_CONFIRMED:
            with transaction.atomic():
                for item in order.items.all():
                    inventory = item.product.inventory
                    inventory.quantity += item.quantity
                    inventory.save()

                order.delete()

            return Response(status=status.HTTP_204_NO_CONTENT)

        return super().destroy(request, *args, **kwargs)

    # Confirm Order
    @action(detail=True, methods=['post'])
    def confirm(self, request, pk=None):
        order = self.get_object()

        if order.status != Order.STATUS_DRAFT:
            return Response(
                {"error": "Only draft orders can be confirmed"},
                status=status.HTTP_400_BAD_REQUEST
            )

        insufficient = []
        for item in order.items.all():
            inventory = item.product.inventory
            if item.quantity > inventory.quantity:
                insufficient.append({
                    "product": item.product.name,
                    "available": inventory.quantity,
                    "requested": item.quantity
                })

        if insufficient:
            return Response(
                {"error": "Insufficient stock", "details": insufficient},
                status=status.HTTP_400_BAD_REQUEST
            )

        with transaction.atomic():
            for item in order.items.all():
                inventory = item.product.inventory
                inventory.quantity -= item.quantity
                inventory.save()

            order.status = Order.STATUS_CONFIRMED
            order.save()

        return Response({"message": "Order confirmed successfully"})

    # Deliver Order
    @action(detail=True, methods=['post'])
    def deliver(self, request, pk=None):
        order = self.get_object()

        if order.status != Order.STATUS_CONFIRMED:
            return Response(
                {"error": "Only confirmed orders can be delivered"},
                status=status.HTTP_400_BAD_REQUEST
            )

        order.status = Order.STATUS_DELIVERED
        order.save()

        return Response({"message": "Order marked as delivered"})
    
    @action(detail=False, methods=['get'])
    def summary(self, request):
        orders = self.get_queryset()
        
        # Count orders by status
        total_orders = orders.count()
        draft_orders = orders.filter(status='DRAFT').count()
        confirmed_orders = orders.filter(status='CONFIRMED').count()
        delivered_orders = orders.filter(status='DELIVERED').count()

        # Total sales: only confirmed + delivered
        total_sales = orders.filter(
            Q(status='CONFIRMED') | Q(status='DELIVERED')
        ).aggregate(Sum('total_amount'))['total_amount__sum'] or 0

        # Items sold: only from confirmed + delivered orders
        items_sold_qs = OrderItem.objects.filter(
            order__status__in=['CONFIRMED', 'DELIVERED']
        ).values('product__name').annotate(quantity_sold=Sum('quantity'))

        items_list = [
            {"product": item['product__name'], "quantity": item['quantity_sold']}
            for item in items_sold_qs
        ]

        return Response({
            "total_orders": total_orders,
            "draft_orders": draft_orders,
            "confirmed_orders": confirmed_orders,
            "delivered_orders": delivered_orders,
            "total_sales": total_sales,
            "items_sold": items_list
        })

    
    # Inventory ViewSet
class InventoryViewSet(viewsets.ModelViewSet):
    queryset = Inventory.objects.select_related('product').all()
    serializer_class = InventorySerializer
    http_method_names = ['get', 'put']

    def update(self, request, *args, **kwargs):
        inventory = self.get_object()

        serializer = self.get_serializer(
            inventory, data=request.data, partial=True
        )

        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        new_qty = serializer.validated_data.get('quantity')

        if new_qty is None:
            return Response(
                {"error": "quantity is required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        if new_qty < 0:
            return Response(
                {"error": "quantity cannot be negative"},
                status=status.HTTP_400_BAD_REQUEST
            )

        old_qty = inventory.quantity

        with transaction.atomic():
            inventory.quantity = new_qty
            inventory.save()

            InventoryLog.objects.create(
                product=inventory.product,
                previous_quantity=old_qty,
                new_quantity=new_qty,
                updated_by=(
                    request.user.username
                    if request.user.is_authenticated
                    else "admin"
                )
            )

        return Response(self.get_serializer(inventory).data)
