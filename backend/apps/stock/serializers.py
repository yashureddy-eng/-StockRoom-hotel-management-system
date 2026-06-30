from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from products.models import Product

from .models import StockMovement


class StockMovementSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_sku = serializers.CharField(source='product.sku', read_only=True)
    performed_by_name = serializers.CharField(source='performed_by.username', read_only=True)

    class Meta:
        model = StockMovement
        fields = [
            'id',
            'product',
            'product_name',
            'product_sku',
            'movement_type',
            'quantity',
            'unit_cost',
            'reason',
            'reference_no',
            'performed_by',
            'performed_by_name',
            'timestamp',
        ]
        read_only_fields = ['id', 'performed_by', 'timestamp']

    def validate_movement_type(self, value):
        user = self.context['request'].user
        staff_allowed = {
            StockMovement.TYPE_OUT,
            StockMovement.TYPE_DEFECT,
            StockMovement.TYPE_WASTE,
            StockMovement.TYPE_RETURN,
            StockMovement.TYPE_SPOILAGE,
            StockMovement.TYPE_KITCHEN_ISSUE,
        }
        manager_allowed = staff_allowed | {
            StockMovement.TYPE_IN, StockMovement.TYPE_ADJUST, StockMovement.TYPE_RECIPE,
        }

        if user.role == 'staff' and value not in staff_allowed:
            raise serializers.ValidationError(
                'Staff can only record OUT, DEFECT, or WASTE movements.'
            )
        if user.role == 'manager' and value not in manager_allowed:
            raise serializers.ValidationError('Invalid movement type for manager.')
        return value

    def create(self, validated_data):
        validated_data['performed_by'] = self.context['request'].user
        if validated_data.get('movement_type') == StockMovement.TYPE_IN:
            if not validated_data.get('unit_cost'):
                product = validated_data['product']
                if hasattr(product, 'effective_unit_cost'):
                    validated_data['unit_cost'] = product.effective_unit_cost()
                else:
                    from products.models import Product
                    p = Product.objects.get(pk=product.pk if hasattr(product, 'pk') else product)
                    validated_data['unit_cost'] = p.effective_unit_cost()
        try:
            return StockMovement.objects.create(**validated_data)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc


class LowStockProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)

    class Meta:
        model = Product
        fields = [
            'id',
            'name',
            'sku',
            'category_name',
            'unit',
            'current_stock',
            'min_stock_level',
            'price',
        ]



from decimal import Decimal
from products.serializers import IngredientSerializer
from .models import Property, StockLedger, StockBalance, PurchaseRequest
from rest_framework import serializers
from django.utils import timezone
from django.db.models import Sum
from datetime import timedelta
from decimal import Decimal
import math


class PropertySerializer(serializers.ModelSerializer):
    class Meta:
        model = Property
        fields = ['id', 'name', 'code', 'address', 'is_active', 'created_at']
        read_only_fields = ['id', 'created_at']


class StockLedgerSerializer(serializers.ModelSerializer):
    recorded_by = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = StockLedger
        fields = ['id', 'property', 'ingredient', 'transaction_type', 'quantity_entered', 'unit_entered', 'quantity_in_base_unit', 'unit_cost', 'total_cost', 'reference', 'note', 'is_short_delivery', 'expected_quantity', 'recorded_by', 'created_at']
        read_only_fields = ['id', 'quantity_in_base_unit', 'total_cost', 'recorded_by', 'created_at']

    def validate(self, attrs):
        if 'quantity_entered' in attrs:
            attrs['quantity_entered'] = Decimal(str(attrs['quantity_entered']))
        if 'unit_cost' in attrs:
            attrs['unit_cost'] = Decimal(str(attrs['unit_cost']))
        return attrs


class StockBalanceSerializer(serializers.ModelSerializer):
    ingredient = IngredientSerializer()
    days_remaining = serializers.SerializerMethodField()
    label = serializers.SerializerMethodField()

    class Meta:
        model = StockBalance
        fields = ['property', 'ingredient', 'balance_in_base_unit', 'last_updated', 'days_remaining', 'label']

    def get_days_remaining(self, obj):
        # Sum last 7 days of CONSUME + ISSUE transactions for this ingredient+property
        now = timezone.now()
        since = now - timedelta(days=7)
        from .models import StockLedger

        qs = StockLedger.objects.filter(
            property=obj.property,
            ingredient=obj.ingredient,
            transaction_type__in=[
                StockLedger.TRANSACTION_CONSUME,
                StockLedger.TRANSACTION_ISSUE,
            ],
            created_at__gte=since,
        )
        total = qs.aggregate(total=Sum('quantity_in_base_unit'))['total'] or Decimal('0')
        # total will be negative (consumption), take abs
        daily_rate = (abs(total) / Decimal('7')) if total != 0 else Decimal('0')
        if daily_rate == 0:
            return None
        try:
            days = Decimal(obj.balance_in_base_unit) / daily_rate
        except Exception:
            return None
        # return float for JSON-friendly output
        return float(days)

    def get_label(self, obj):
        days = self.get_days_remaining(obj)
        if days is None:
            return None
        if days <= 1:
            return 'Critical — runs out today'
        # round up
        return f'Runs out in {math.ceil(days)} days'


class PurchaseRequestSerializer(serializers.ModelSerializer):
    requested_by = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = PurchaseRequest
        fields = ['id', 'property', 'requested_by', 'created_at', 'is_approved']
        read_only_fields = ['id', 'created_at', 'requested_by']
