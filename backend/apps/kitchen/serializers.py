from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import KitchenOrder, KitchenOrderItem


class KitchenOrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_sku = serializers.CharField(source='product.sku', read_only=True)
    current_stock = serializers.DecimalField(
        source='product.current_stock',
        max_digits=12,
        decimal_places=2,
        read_only=True,
    )
    unit = serializers.CharField(source='product.unit', read_only=True)

    class Meta:
        model = KitchenOrderItem
        fields = [
            'id',
            'product',
            'product_name',
            'product_sku',
            'current_stock',
            'unit',
            'quantity_requested',
            'quantity_approved',
        ]
        read_only_fields = ['id', 'quantity_approved']


class KitchenOrderItemCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = KitchenOrderItem
        fields = ['product', 'quantity_requested']


class KitchenOrderSerializer(serializers.ModelSerializer):
    items = KitchenOrderItemSerializer(many=True, read_only=True)
    ordered_by_name = serializers.CharField(source='ordered_by.username', read_only=True)
    approved_by_name = serializers.CharField(source='approved_by.username', read_only=True)

    class Meta:
        model = KitchenOrder
        fields = [
            'id',
            'ordered_by',
            'ordered_by_name',
            'approved_by',
            'approved_by_name',
            'status',
            'notes',
            'items',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'ordered_by',
            'approved_by',
            'status',
            'created_at',
            'updated_at',
        ]


class KitchenOrderCreateSerializer(serializers.ModelSerializer):
    items = KitchenOrderItemCreateSerializer(many=True)

    class Meta:
        model = KitchenOrder
        fields = ['notes', 'items']

    def validate_items(self, value):
        if not value:
            raise serializers.ValidationError('At least one item is required.')
        return value

    def create(self, validated_data):
        items_data = validated_data.pop('items')
        order = KitchenOrder.objects.create(
            ordered_by=self.context['request'].user,
            **validated_data,
        )
        for item_data in items_data:
            KitchenOrderItem.objects.create(kitchen_order=order, **item_data)
        return order


class KitchenOrderApproveSerializer(serializers.Serializer):
    items = serializers.ListField(
        child=serializers.DictField(),
        required=False,
        allow_empty=True,
    )

    def save(self, **kwargs):
        order = self.context['kitchen_order']
        user = self.context['request'].user
        item_quantities = {}

        for entry in self.validated_data.get('items', []):
            item_id = entry.get('id')
            quantity_approved = entry.get('quantity_approved')
            if item_id is not None and quantity_approved is not None:
                item_quantities[int(item_id)] = quantity_approved

        try:
            return order.approve(user, item_quantities=item_quantities)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc
