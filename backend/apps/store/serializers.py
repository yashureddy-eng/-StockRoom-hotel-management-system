from rest_framework import serializers

from .models import (
    DeliveryReceipt,
    DeliveryReceiptLine,
    KitchenIssueSlip,
    PurchaseRequest,
    PurchaseRequestLine,
    ReconciliationLine,
    ReconciliationPeriod,
    RecipeConsumptionLog,
    StockAlertNotification,
)


class DeliveryLineSerializer(serializers.Serializer):
    product_id = serializers.IntegerField()
    quantity_ordered = serializers.DecimalField(max_digits=12, decimal_places=2, required=False)
    quantity_received = serializers.DecimalField(max_digits=12, decimal_places=2)
    quantity_short = serializers.DecimalField(max_digits=12, decimal_places=2, default=0)
    quantity_damaged = serializers.DecimalField(max_digits=12, decimal_places=2, default=0)
    unit_cost = serializers.DecimalField(max_digits=12, decimal_places=2, required=False)
    notes = serializers.CharField(required=False, allow_blank=True)


class DeliveryReceiptSerializer(serializers.ModelSerializer):
    lines = DeliveryLineSerializer(many=True, write_only=True)
    received_by_name = serializers.CharField(source='received_by.username', read_only=True)

    class Meta:
        model = DeliveryReceipt
        fields = [
            'id', 'receipt_no', 'purchase_order', 'purchase_request',
            'received_by', 'received_by_name', 'notes', 'lines', 'created_at',
        ]
        read_only_fields = ['id', 'receipt_no', 'received_by', 'created_at']

    def create(self, validated_data):
        from .services import receive_delivery

        lines = validated_data.pop('lines')
        po = validated_data.pop('purchase_order', None)
        pr = validated_data.pop('purchase_request', None)
        return receive_delivery(
            self.context['request'].user,
            lines,
            purchase_order_id=po.pk if po else None,
            purchase_request_id=pr.pk if pr else None,
            notes=validated_data.get('notes', ''),
        )


class DeliveryReceiptReadSerializer(serializers.ModelSerializer):
    lines = serializers.SerializerMethodField()
    received_by_name = serializers.CharField(source='received_by.username', read_only=True)

    class Meta:
        model = DeliveryReceipt
        fields = ['id', 'receipt_no', 'purchase_order', 'purchase_request', 'received_by_name', 'notes', 'lines', 'created_at']

    def get_lines(self, obj):
        return [
            {
                'product_id': l.product_id,
                'product_name': l.product.name,
                'quantity_ordered': float(l.quantity_ordered),
                'quantity_received': float(l.quantity_received),
                'quantity_short': float(l.quantity_short),
                'quantity_damaged': float(l.quantity_damaged),
            }
            for l in obj.lines.select_related('product')
        ]


class KitchenIssueLineSerializer(serializers.Serializer):
    product_id = serializers.IntegerField()
    quantity = serializers.DecimalField(max_digits=12, decimal_places=2)


class KitchenIssueSlipSerializer(serializers.Serializer):
    slip_no = serializers.CharField(required=False, allow_blank=True)
    manual_entry = serializers.BooleanField(default=False)
    notes = serializers.CharField(required=False, allow_blank=True)
    lines = KitchenIssueLineSerializer(many=True)

    def create(self, validated_data):
        from .services import create_kitchen_issue

        lines = validated_data.pop('lines')
        return create_kitchen_issue(
            self.context['request'].user,
            lines,
            slip_no=validated_data.get('slip_no', ''),
            manual_entry=validated_data.get('manual_entry', False),
            notes=validated_data.get('notes', ''),
        )


class RecipeConsumeSerializer(serializers.Serializer):
    menu_item_id = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1, default=1)
    source = serializers.ChoiceField(choices=RecipeConsumptionLog.SOURCE_CHOICES, default='manual')
    order_ref = serializers.CharField(required=False, allow_blank=True)

    def create(self, validated_data):
        from orders.models import MenuItem
        from .services import log_recipe_consumption

        menu_item = MenuItem.objects.get(pk=validated_data['menu_item_id'])
        try:
            return log_recipe_consumption(
                menu_item,
                validated_data['quantity'],
                self.context['request'].user,
                source=validated_data.get('source', 'manual'),
                order_ref=validated_data.get('order_ref', ''),
            )
        except Exception as e:
            from orders.recipe_services import InsufficientStockError
            if isinstance(e, InsufficientStockError):
                raise serializers.ValidationError({
                    'detail': str(e),
                    'shortages': e.shortages,
                    'insufficient_stock': True,
                })
            raise


class BatchRecipeConsumeSerializer(serializers.Serializer):
    items = serializers.ListField(
        child=serializers.DictField(),
        min_length=1,
    )

    def validate_items(self, value):
        for entry in value:
            if 'menu_item_id' not in entry and 'product_id' not in entry:
                raise serializers.ValidationError('Each item needs menu_item_id or product_id.')
        return value

    def create(self, validated_data):
        from .services import batch_log_recipe_consumption

        items = []
        for entry in validated_data['items']:
            if 'menu_item_id' not in entry and 'product_id' in entry:
                entry['menu_item_id'] = entry['product_id']
            items.append({
                'menu_item_id': int(entry['menu_item_id']),
                'quantity': int(entry.get('quantity', 1)),
            })

        try:
            return batch_log_recipe_consumption(
                items,
                self.context['request'].user,
                source=RecipeConsumptionLog.SOURCE_MANUAL,
            )
        except Exception as e:
            from orders.recipe_services import InsufficientStockError
            if isinstance(e, InsufficientStockError):
                raise serializers.ValidationError({
                    'detail': str(e),
                    'shortages': e.shortages,
                    'insufficient_stock': True,
                })
            raise


class WastageSerializer(serializers.Serializer):
    product_id = serializers.IntegerField()
    quantity = serializers.DecimalField(max_digits=12, decimal_places=2)
    movement_type = serializers.ChoiceField(choices=[('WASTE', 'Waste'), ('SPOILAGE', 'Spoilage')])
    reason = serializers.CharField()
    reference_no = serializers.CharField(required=False, allow_blank=True)

    def create(self, validated_data):
        from .services import record_wastage_spoilage

        return record_wastage_spoilage(
            self.context['request'].user,
            validated_data['product_id'],
            validated_data['quantity'],
            validated_data['movement_type'],
            validated_data['reason'],
            validated_data.get('reference_no', ''),
        )


class PurchaseRequestLineSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    unit = serializers.CharField(source='product.unit', read_only=True)

    class Meta:
        model = PurchaseRequestLine
        fields = ['id', 'product', 'product_name', 'unit', 'quantity_requested', 'quantity_approved', 'notes']


class PurchaseRequestSerializer(serializers.ModelSerializer):
    request_no = serializers.SerializerMethodField()
    lines = PurchaseRequestLineSerializer(many=True)
    requested_by_name = serializers.CharField(source='requested_by.username', read_only=True)

    class Meta:
        model = PurchaseRequest
        fields = [
            'id', 'request_no', 'requested_by', 'requested_by_name', 'status', 'notes',
            'lines', 'fb_notes', 'fb_reviewer', 'fb_reviewed_at',
            'purchase_reviewer', 'purchase_reviewed_at', 'created_at', 'updated_at',
        ]
        read_only_fields = [
            'id', 'request_no', 'requested_by', 'requested_by_name', 'status', 'fb_reviewer', 'fb_reviewed_at',
            'purchase_reviewer', 'purchase_reviewed_at', 'created_at', 'updated_at',
        ]

    def get_request_no(self, obj):
        return f'PR-{obj.pk:04d}'

    def create(self, validated_data):
        lines = validated_data.pop('lines')
        request_obj = PurchaseRequest.objects.create(
            requested_by=self.context['request'].user,
            **validated_data,
        )
        for line in lines:
            PurchaseRequestLine.objects.create(request=request_obj, **line)
        return request_obj


class ReconciliationLineSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_sku = serializers.CharField(source='product.sku', read_only=True)

    class Meta:
        model = ReconciliationLine
        fields = [
            'id', 'product', 'product_name', 'product_sku',
            'theoretical_qty', 'actual_qty', 'variance', 'explanation',
        ]


class ReconciliationPeriodSerializer(serializers.ModelSerializer):
    lines = ReconciliationLineSerializer(many=True, read_only=True)

    class Meta:
        model = ReconciliationPeriod
        fields = ['id', 'year', 'month', 'generated_at', 'lines']


class StockAlertSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)

    class Meta:
        model = StockAlertNotification
        fields = [
            'id', 'product', 'product_name', 'alert_level', 'message',
            'notify_roles', 'action_required', 'is_acknowledged', 'created_at',
        ]
