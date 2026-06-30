from django.utils import timezone
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsChefOrAbove, IsManagerOrAdmin, IsStaffOrAbove

from .models import (
    DeliveryReceipt,
    KitchenIssueSlip,
    PurchaseRequest,
    ReconciliationLine,
    ReconciliationPeriod,
    RecipeConsumptionLog,
    StockAlertNotification,
)
from .serializers import (
    BatchRecipeConsumeSerializer,
    DeliveryReceiptReadSerializer,
    DeliveryReceiptSerializer,
    KitchenIssueSlipSerializer,
    PurchaseRequestLineSerializer,
    PurchaseRequestSerializer,
    RecipeConsumeSerializer,
    ReconciliationLineSerializer,
    ReconciliationPeriodSerializer,
    StockAlertSerializer,
    WastageSerializer,
)
from .services import (
    approve_purchase_request_fb,
    build_stock_alerts,
    convert_request_to_po,
    generate_reconciliation,
    reject_purchase_request,
    submit_purchase_request,
)


class DeliveryReceiptViewSet(mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    queryset = DeliveryReceipt.objects.prefetch_related('lines', 'lines__product').select_related('received_by')
    permission_classes = [IsStaffOrAbove]

    def get_serializer_class(self):
        if self.action == 'create':
            return DeliveryReceiptSerializer
        return DeliveryReceiptReadSerializer


class KitchenIssueViewSet(mixins.CreateModelMixin, mixins.ListModelMixin, viewsets.GenericViewSet):
    queryset = KitchenIssueSlip.objects.prefetch_related('lines', 'lines__product').select_related('issued_by')
    permission_classes = [IsStaffOrAbove]
    serializer_class = KitchenIssueSlipSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        slip = serializer.save()
        return Response({
            'slip_no': slip.slip_no,
            'id': slip.id,
            'lines': [{'product_id': l.product_id, 'quantity': float(l.quantity)} for l in slip.lines.all()],
        }, status=status.HTTP_201_CREATED)

    def list(self, request, *args, **kwargs):
        slips = self.get_queryset()[:50]
        data = [{
            'id': s.id, 'slip_no': s.slip_no, 'manual_entry': s.manual_entry,
            'issued_by': s.issued_by.username, 'issued_at': s.issued_at,
            'lines': [{'product': l.product.name, 'quantity': float(l.quantity)} for l in s.lines.all()],
        } for s in slips]
        return Response(data)


class RecipeConsumptionViewSet(viewsets.GenericViewSet):
    permission_classes = [IsChefOrAbove]
    queryset = RecipeConsumptionLog.objects.select_related('menu_item', 'logged_by')

    @action(detail=False, methods=['post'], url_path='consume')
    def consume(self, request):
        serializer = RecipeConsumeSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        log = serializer.save()
        return Response({'id': log.id, 'menu_item': log.menu_item.name, 'quantity': log.quantity_prepared})

    @action(detail=False, methods=['post'], url_path='batch-consume')
    def batch_consume(self, request):
        serializer = BatchRecipeConsumeSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        logs = serializer.save()
        return Response({
            'count': len(logs),
            'items': [{'id': l.id, 'menu_item': l.menu_item.name, 'quantity': l.quantity_prepared} for l in logs],
        })

    @action(detail=False, methods=['post'], url_path='pos-dish-prepared')
    def pos_dish_prepared(self, request):
        data = {**request.data, 'source': 'pos'}
        serializer = RecipeConsumeSerializer(data=data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        log = serializer.save()
        return Response({
            'status': 'ok',
            'message': f"POS: {log.menu_item.name} x{log.quantity_prepared} — ingredients deducted",
            'log_id': log.id,
        })

    def list(self, request):
        logs = self.get_queryset()[:30]
        return Response([{
            'id': l.id, 'menu_item': l.menu_item.name, 'quantity': l.quantity_prepared,
            'source': l.source, 'order_ref': l.order_ref, 'created_at': l.created_at,
        } for l in logs])


class WastageView(APIView):
    permission_classes = [IsStaffOrAbove]

    def post(self, request):
        serializer = WastageSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        movement = serializer.save()
        return Response({'id': movement.id, 'type': movement.movement_type, 'quantity': float(movement.quantity)})


class POSWebhookView(APIView):
    """Receive dish-prepared events from an external POS system."""
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        from django.conf import settings
        from orders.models import MenuItem
        from orders.recipe_services import InsufficientStockError

        key = request.headers.get('X-POS-Key', '')
        if key != settings.POS_WEBHOOK_KEY:
            return Response({'detail': 'Invalid POS key.'}, status=status.HTTP_403_FORBIDDEN)

        menu_item_id = request.data.get('menu_item_id')
        quantity = int(request.data.get('quantity', 1))
        order_ref = request.data.get('order_ref', request.data.get('pos_order_id', ''))

        if not menu_item_id:
            return Response({'detail': 'menu_item_id required.'}, status=status.HTTP_400_BAD_REQUEST)

        menu_item = MenuItem.objects.get(pk=menu_item_id)
        from accounts.models import User
        pos_user = User.objects.filter(role='chef').first() or User.objects.filter(is_superuser=True).first()

        from .services import log_recipe_consumption
        from .models import RecipeConsumptionLog

        try:
            log = log_recipe_consumption(
                menu_item, quantity, pos_user,
                source=RecipeConsumptionLog.SOURCE_POS,
                order_ref=str(order_ref),
            )
        except InsufficientStockError as e:
            return Response({
                'detail': str(e),
                'shortages': e.shortages,
                'insufficient_stock': True,
            }, status=status.HTTP_400_BAD_REQUEST)

        return Response({
            'status': 'ok',
            'event': 'dish_prepared',
            'log_id': log.id,
            'menu_item': menu_item.name,
            'quantity': quantity,
        })


class StockAlertView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        build_stock_alerts()
        user_role = request.user.role
        alerts = StockAlertNotification.objects.filter(is_acknowledged=False).select_related('product')
        visible = [a for a in alerts if user_role in a.notify_roles.split(',')]
        return Response(StockAlertSerializer(visible, many=True).data)

    def patch(self, request, alert_id=None):
        alert_id = alert_id or request.data.get('alert_id')
        if not alert_id:
            return Response({'detail': 'alert_id required.'}, status=status.HTTP_400_BAD_REQUEST)
        alert = StockAlertNotification.objects.get(pk=alert_id)
        alert.is_acknowledged = True
        alert.acknowledged_by = request.user
        alert.save()
        return Response(StockAlertSerializer(alert).data)


class PurchaseRequestViewSet(mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    queryset = PurchaseRequest.objects.prefetch_related('lines', 'lines__product').select_related('requested_by')
    serializer_class = PurchaseRequestSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        status_filter = self.request.query_params.get('status')
        if status_filter:
            qs = qs.filter(status=status_filter)
        if user.role in ('chef', 'kitchen_staff', 'staff'):
            qs = qs.filter(requested_by=user)
        return qs

    def perform_create(self, serializer):
        serializer.save()

    @action(detail=True, methods=['post'], url_path='submit')
    def submit(self, request, pk=None):
        req = self.get_object()
        submit_purchase_request(req)
        return Response(PurchaseRequestSerializer(req).data)

    @action(detail=True, methods=['post'], url_path='approve-fb')
    def approve_fb(self, request, pk=None):
        if request.user.role not in ('admin', 'manager'):
            return Response({'detail': 'F&B Manager only.'}, status=status.HTTP_403_FORBIDDEN)
        req = self.get_object()
        lines = {int(k): v for k, v in request.data.get('lines', {}).items()}
        approve_purchase_request_fb(req, request.user, lines, request.data.get('notes', ''))
        return Response(PurchaseRequestSerializer(req).data)

    @action(detail=True, methods=['post'], url_path='reject')
    def reject(self, request, pk=None):
        if request.user.role not in ('admin', 'manager'):
            return Response({'detail': 'F&B Manager only.'}, status=status.HTTP_403_FORBIDDEN)
        req = self.get_object()
        reject_purchase_request(req, request.user, request.data.get('notes', ''))
        return Response(PurchaseRequestSerializer(req).data)

    @action(detail=True, methods=['post'], url_path='convert-to-po')
    def convert_to_po(self, request, pk=None):
        if request.user.role not in ('admin', 'manager'):
            return Response({'detail': 'Purchase Manager only.'}, status=status.HTTP_403_FORBIDDEN)
        req = self.get_object()
        pos = convert_request_to_po(req, request.user, request.data['supplier_id'])
        return Response({'purchase_orders': [p.po_number for p in pos], 'status': req.status})


class ReconciliationView(APIView):
    permission_classes = [IsManagerOrAdmin]

    def get(self, request):
        year = int(request.query_params.get('year', timezone.now().year))
        month = int(request.query_params.get('month', timezone.now().month))
        period = ReconciliationPeriod.objects.filter(year=year, month=month).prefetch_related('lines', 'lines__product').first()
        if not period:
            return Response({'detail': 'No reconciliation for this period. Generate first.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(ReconciliationPeriodSerializer(period).data)

    def post(self, request):
        from django.utils import timezone
        year = int(request.data.get('year', timezone.now().year))
        month = int(request.data.get('month', timezone.now().month))
        period = generate_reconciliation(request.user, year, month)
        return Response(ReconciliationPeriodSerializer(period).data)

    def patch(self, request):
        line = ReconciliationLine.objects.get(pk=request.data['line_id'])
        line.explanation = request.data.get('explanation', '')
        line.explained_by = request.user
        line.save()
        return Response(ReconciliationLineSerializer(line).data)
