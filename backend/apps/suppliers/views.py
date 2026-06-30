from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import SAFE_METHODS
from rest_framework.response import Response

from accounts.permissions import IsManagerOrAdmin, IsStaffOrAbove

from .models import PurchaseOrder, Supplier
from .serializers import (
    PurchaseOrderReceiveSerializer,
    PurchaseOrderSerializer,
    SupplierSerializer,
)


class SupplierPermission(IsStaffOrAbove):
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        if request.method in SAFE_METHODS:
            return True
        return request.user.role in ('admin', 'manager')


class SupplierViewSet(viewsets.ModelViewSet):
    queryset = Supplier.objects.all()
    serializer_class = SupplierSerializer
    permission_classes = [SupplierPermission]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ['name', 'contact_person', 'email', 'phone']
    ordering_fields = ['name', 'created_at']


class PurchaseOrderViewSet(mixins.ListModelMixin, mixins.CreateModelMixin, viewsets.GenericViewSet):
    queryset = PurchaseOrder.objects.select_related('supplier', 'product').all()
    serializer_class = PurchaseOrderSerializer
    permission_classes = [IsManagerOrAdmin]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ['supplier__name', 'product__name', 'product__sku']
    ordering_fields = ['ordered_at', 'status', 'quantity_ordered']
    http_method_names = ['get', 'post', 'patch', 'head', 'options']

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [IsStaffOrAbove()]
        if self.action == 'receive':
            return [IsManagerOrAdmin()]
        return super().get_permissions()

    @action(detail=True, methods=['patch'], url_path='receive')
    def receive(self, request, pk=None):
        purchase_order = self.get_object()
        serializer = PurchaseOrderReceiveSerializer(
            data=request.data,
            context={'purchase_order': purchase_order, 'request': request},
        )
        serializer.is_valid(raise_exception=True)
        updated_po = serializer.save()
        return Response(PurchaseOrderSerializer(updated_po).data, status=status.HTTP_200_OK)
