from django.db.models import F
from rest_framework import generics, mixins, viewsets
from rest_framework.filters import OrderingFilter, SearchFilter

from accounts.permissions import IsStaffOrAbove
from products.models import Product

from .models import StockMovement
from .serializers import LowStockProductSerializer, StockMovementSerializer
from .models import Property, StockLedger, StockBalance, PurchaseRequest
from .serializers import PropertySerializer, StockLedgerSerializer, StockBalanceSerializer, PurchaseRequestSerializer
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework import status
from rest_framework.decorators import action


def _get_user_property(request):
    # Attempt to resolve property from user's profile if set, else from request data/params if admin
    profile = getattr(request.user, 'profile', None)
    prop = None
    if profile is not None and hasattr(profile, 'property'):
        prop = getattr(profile, 'property')
    if prop:
        return prop
    # admin or manager may pass property id
    if getattr(request.user, 'role', None) in ('admin', 'manager') or request.user.is_staff:
        prop_id = request.data.get('property') or request.query_params.get('property')
        if prop_id:
            try:
                return Property.objects.get(pk=prop_id)
            except Property.DoesNotExist:
                raise PermissionDenied('Property not found')
        return None
    raise PermissionDenied('User has no property assigned')


class ReceiveStockView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        prop = _get_user_property(request)
        data = request.data.copy()
        data['transaction_type'] = 'receive'
        if prop:
            data['property'] = prop.id
        serializer = StockLedgerSerializer(data=data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save(recorded_by=request.user)
        return Response(serializer.data, status=201)


class IssueStockView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        prop = _get_user_property(request)
        data = request.data.copy()
        data['transaction_type'] = 'issue'
        if prop:
            data['property'] = prop.id
        serializer = StockLedgerSerializer(data=data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save(recorded_by=request.user)
        return Response(serializer.data, status=201)


class WastageStockView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        prop = _get_user_property(request)
        data = request.data.copy()
        data['transaction_type'] = 'waste'
        if prop:
            data['property'] = prop.id
        serializer = StockLedgerSerializer(data=data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save(recorded_by=request.user)
        return Response(serializer.data, status=201)


class BalancesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        prop = _get_user_property(request)
        qs = StockBalance.objects.all()
        if prop:
            qs = qs.filter(property=prop)
        serializer = StockBalanceSerializer(qs, many=True)
        return Response(serializer.data)


class LowStockBalancesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        prop = _get_user_property(request)
        qs = StockBalance.objects.all()
        if prop:
            qs = qs.filter(property=prop)
        # join to ingredient par_level
        data = []
        for bal in qs.select_related('ingredient'):
            ing = bal.ingredient
            if ing.par_level is None:
                continue
            if bal.balance_in_base_unit <= ing.par_level:
                data.append({
                    'ingredient_id': ing.id,
                    'ingredient_name': ing.name,
                    'balance_in_base_unit': str(bal.balance_in_base_unit),
                    'par_level': str(ing.par_level),
                    'days_remaining': None,
                })
        return Response(data)


class LedgerListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        prop = _get_user_property(request)
        qs = StockLedger.objects.select_related('ingredient', 'property', 'recorded_by').all()
        if prop:
            qs = qs.filter(property=prop)
        serializer = StockLedgerSerializer(qs, many=True)
        return Response(serializer.data)


class PurchaseRequestViewSet(viewsets.ModelViewSet):
    queryset = PurchaseRequest.objects.select_related('property', 'requested_by').all()
    serializer_class = PurchaseRequestSerializer
    permission_classes = [IsStaffOrAbove]

    def perform_create(self, serializer):
        serializer.save(requested_by=self.request.user)

    @action(detail=True, methods=['patch'], url_path='approve')
    def approve(self, request, pk=None):
        pr = self.get_object()
        if request.user.role not in ('admin', 'manager'):
            return Response({'detail': 'Permission denied.'}, status=status.HTTP_403_FORBIDDEN)
        pr.is_approved = True
        pr.save()
        return Response({'status': 'approved'})


class StockMovementViewSet(mixins.ListModelMixin, mixins.CreateModelMixin, viewsets.GenericViewSet):
    queryset = StockMovement.objects.select_related('product', 'performed_by').all()
    serializer_class = StockMovementSerializer
    permission_classes = [IsStaffOrAbove]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ['product__name', 'product__sku', 'reference_no', 'reason']
    ordering_fields = ['timestamp', 'movement_type', 'quantity']
    http_method_names = ['get', 'post', 'head', 'options']

    def perform_create(self, serializer):
        serializer.save()

    def get_queryset(self):
        queryset = super().get_queryset()
        movement_type = self.request.query_params.get('movement_type')
        product_id = self.request.query_params.get('product')

        if movement_type:
            queryset = queryset.filter(movement_type=movement_type)
        if product_id:
            queryset = queryset.filter(product_id=product_id)
        return queryset


class LowStockAlertView(generics.ListAPIView):
    permission_classes = [IsStaffOrAbove]
    serializer_class = LowStockProductSerializer

    def get_queryset(self):
        return Product.objects.select_related('category').filter(
            current_stock__lte=F('min_stock_level')
        ).order_by('current_stock')
