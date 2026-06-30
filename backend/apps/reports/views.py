import csv
from decimal import Decimal
from datetime import timedelta
from io import StringIO

from django.db.models import Count, F, Sum
from django.db.models.functions import Coalesce
from django.http import HttpResponse
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsManagerOrAdmin
from kitchen.models import KitchenOrder
from products.models import Product
from stock.models import StockMovement

from .serializers import ReportMovementSerializer


class SummaryReportView(APIView):
    permission_classes = [IsManagerOrAdmin]

    def get(self, request):
        today = timezone.now().date()
        three_days_later = today + timedelta(days=3)
        products = Product.objects.all()
        total_products = products.count()
        stock_value = sum(
            (p.stock_value for p in products),
            Decimal('0'),
        )
        low_stock_count = products.filter(current_stock__lte=F('min_stock_level')).count()
        expiring_soon_count = products.filter(
            expiry_date__isnull=False,
            expiry_date__gte=today,
            expiry_date__lte=three_days_later,
        ).count()
        pending_kitchen_orders = KitchenOrder.objects.filter(
            status=KitchenOrder.STATUS_PENDING,
        ).count()

        today_movements = StockMovement.objects.filter(timestamp__date=today)
        movements_today = today_movements.count()

        today_kitchen_consumption = StockMovement.objects.filter(
            timestamp__date=today,
            movement_type=StockMovement.TYPE_OUT,
            reference_no__startswith='KO-',
        ).aggregate(
            total=Coalesce(Sum('quantity'), Decimal('0')),
        )['total']

        movements_by_type = (
            StockMovement.objects.filter(timestamp__date=today)
            .values('movement_type')
            .annotate(count=Count('id'))
            .order_by('movement_type')
        )
        chart_data = [
            {'type': item['movement_type'], 'count': item['count']}
            for item in movements_by_type
        ]

        recent_movements = StockMovement.objects.select_related('product', 'performed_by').order_by(
            '-timestamp'
        )[:10]

        return Response({
            'total_products': total_products,
            'total_stock_value': str(stock_value.quantize(Decimal('0.01'))),
            'low_stock_count': low_stock_count,
            'expiring_soon_count': expiring_soon_count,
            'pending_kitchen_orders': pending_kitchen_orders,
            'movements_today': movements_today,
            'today_kitchen_consumption': str(today_kitchen_consumption),
            'movements_chart': chart_data,
            'recent_movements': ReportMovementSerializer(recent_movements, many=True).data,
        })


class DefectReportView(APIView):
    permission_classes = [IsManagerOrAdmin]

    def get(self, request):
        movements = StockMovement.objects.filter(
            movement_type=StockMovement.TYPE_DEFECT,
        ).select_related('product', 'performed_by').order_by('-timestamp')

        total_quantity = movements.aggregate(
            total=Coalesce(Sum('quantity'), Decimal('0')),
        )['total']

        return Response({
            'total_records': movements.count(),
            'total_quantity': str(total_quantity),
            'records': ReportMovementSerializer(movements, many=True).data,
        })


class WasteReportView(APIView):
    permission_classes = [IsManagerOrAdmin]

    def get(self, request):
        movements = StockMovement.objects.filter(
            movement_type=StockMovement.TYPE_WASTE,
        ).select_related('product', 'performed_by').order_by('-timestamp')

        total_quantity = movements.aggregate(
            total=Coalesce(Sum('quantity'), Decimal('0')),
        )['total']

        return Response({
            'total_records': movements.count(),
            'total_quantity': str(total_quantity),
            'records': ReportMovementSerializer(movements, many=True).data,
        })


class LowStockReportView(APIView):
    permission_classes = [IsManagerOrAdmin]

    def get(self, request):
        products = Product.objects.select_related('category').filter(
            current_stock__lte=F('min_stock_level'),
        ).order_by('current_stock')

        records = []
        for product in products:
            records.append({
                'id': product.id,
                'name': product.name,
                'sku': product.sku,
                'category_name': product.category.name,
                'unit': product.unit,
                'current_stock': product.current_stock,
                'min_stock_level': product.min_stock_level,
                'price': product.unit_cost,
                'stock_value': product.stock_value,
            })

        return Response({
            'total_records': len(records),
            'records': records,
        })


class ReorderSuggestionsView(APIView):
    """Chiyamani — smart reorder suggestions for low-stock products."""
    permission_classes = [IsManagerOrAdmin]

    def get(self, request):
        products = Product.objects.select_related('category').filter(
            current_stock__lte=F('min_stock_level'),
        ).order_by('current_stock')
        suggestions = []
        for p in products:
            suggested = p.reorder_quantity or max(p.min_stock_level * 2, 10)
            gap = max(Decimal('0'), Decimal(str(p.min_stock_level)) - Decimal(str(p.current_stock)))
            suggestions.append({
                'id': p.id,
                'name': p.name,
                'sku': p.sku,
                'category_name': p.category.name,
                'current_stock': float(p.current_stock),
                'min_stock_level': p.min_stock_level,
                'reorder_quantity': p.reorder_quantity,
                'suggested_order_qty': float(suggested),
                'stock_gap': float(gap),
                'estimated_cost': float((Decimal(str(suggested)) * p.effective_unit_cost()).quantize(Decimal('0.01'))),
            })
        return Response({
            'total': len(suggestions),
            'suggestions': suggestions,
        })


class ReportExportCSVView(APIView):
    permission_classes = [IsManagerOrAdmin]

    def get(self, request):
        report_type = request.query_params.get('type', 'summary')
        today = timezone.now().date().isoformat()
        output = StringIO()
        writer = csv.writer(output)

        if report_type == 'defects':
            movements = StockMovement.objects.filter(
                movement_type=StockMovement.TYPE_DEFECT,
            ).select_related('product', 'performed_by').order_by('-timestamp')
            writer.writerow(['ID', 'Product', 'SKU', 'Quantity', 'Reason', 'Reference', 'By', 'Timestamp'])
            for m in movements:
                writer.writerow([
                    m.id, m.product.name, m.product.sku, m.quantity,
                    m.reason, m.reference_no, m.performed_by.username, m.timestamp,
                ])
            filename = f'defect_report_{today}.csv'

        elif report_type == 'waste':
            movements = StockMovement.objects.filter(
                movement_type=StockMovement.TYPE_WASTE,
            ).select_related('product', 'performed_by').order_by('-timestamp')
            writer.writerow(['ID', 'Product', 'SKU', 'Quantity', 'Reason', 'Reference', 'By', 'Timestamp'])
            for m in movements:
                writer.writerow([
                    m.id, m.product.name, m.product.sku, m.quantity,
                    m.reason, m.reference_no, m.performed_by.username, m.timestamp,
                ])
            filename = f'waste_report_{today}.csv'

        elif report_type == 'low-stock':
            products = Product.objects.select_related('category').filter(
                current_stock__lte=F('min_stock_level'),
            ).order_by('current_stock')
            writer.writerow(['ID', 'Name', 'SKU', 'Category', 'Unit', 'Current Stock', 'Min Level', 'Unit Cost', 'Value'])
            for p in products:
                writer.writerow([
                    p.id, p.name, p.sku, p.category.name, p.unit,
                    p.current_stock, p.min_stock_level, p.unit_cost,
                    p.stock_value,
                ])
            filename = f'low_stock_report_{today}.csv'

        elif report_type == 'movements':
            movements = StockMovement.objects.select_related('product', 'performed_by').order_by('-timestamp')[:500]
            writer.writerow(['ID', 'Product', 'SKU', 'Type', 'Quantity', 'Reason', 'Reference', 'By', 'Timestamp'])
            for m in movements:
                writer.writerow([
                    m.id, m.product.name, m.product.sku, m.movement_type,
                    m.quantity, m.reason, m.reference_no, m.performed_by.username, m.timestamp,
                ])
            filename = f'stock_movements_{today}.csv'

        else:
            products = Product.objects.select_related('category').all()
            writer.writerow(['ID', 'Name', 'SKU', 'Category', 'Unit', 'Stock', 'Min Level', 'Price', 'Storage', 'Expiry'])
            for p in products:
                writer.writerow([
                    p.id, p.name, p.sku, p.category.name, p.unit,
                    p.current_stock, p.min_stock_level, p.price,
                    p.storage_location, p.expiry_date or '',
                ])
            filename = f'stock_summary_{today}.csv'

        response = HttpResponse(output.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response
