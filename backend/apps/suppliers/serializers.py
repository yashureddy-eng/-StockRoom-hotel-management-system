from decimal import Decimal

from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import PurchaseOrder, Supplier


class SupplierSerializer(serializers.ModelSerializer):
    class Meta:
        model = Supplier
        fields = ['id', 'name', 'contact_person', 'email', 'phone', 'created_at']
        read_only_fields = ['id', 'created_at']


class PurchaseOrderSerializer(serializers.ModelSerializer):
    supplier_name = serializers.CharField(source='supplier.name', read_only=True)
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_sku = serializers.CharField(source='product.sku', read_only=True)
    po_number = serializers.CharField(read_only=True)
    quantity_remaining = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = PurchaseOrder
        fields = [
            'id',
            'po_number',
            'supplier',
            'supplier_name',
            'product',
            'product_name',
            'product_sku',
            'quantity_ordered',
            'quantity_received',
            'quantity_remaining',
            'unit_cost',
            'status',
            'ordered_at',
        ]
        read_only_fields = ['id', 'po_number', 'quantity_received', 'status', 'ordered_at']

    def create(self, validated_data):
        product = validated_data['product']
        if not validated_data.get('unit_cost'):
            validated_data['unit_cost'] = product.effective_unit_cost()
        return super().create(validated_data)


class PurchaseOrderReceiveSerializer(serializers.Serializer):
    quantity = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal('0.01'))

    def save(self, **kwargs):
        purchase_order = self.context['purchase_order']
        user = self.context['request'].user
        quantity = self.validated_data['quantity']
        try:
            return purchase_order.receive_stock(quantity, user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc
