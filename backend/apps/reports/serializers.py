from rest_framework import serializers

from stock.models import StockMovement


class ReportMovementSerializer(serializers.ModelSerializer):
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
            'reason',
            'reference_no',
            'performed_by_name',
            'timestamp',
        ]


class LowStockReportSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    sku = serializers.CharField()
    category_name = serializers.CharField()
    unit = serializers.CharField()
    current_stock = serializers.DecimalField(max_digits=12, decimal_places=2)
    min_stock_level = serializers.IntegerField()
    price = serializers.DecimalField(max_digits=12, decimal_places=2)
    stock_value = serializers.DecimalField(max_digits=14, decimal_places=2)
