from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsChef, IsChefManagerOrAdmin, IsKitchenStaff

from .models import KitchenOrder
from .serializers import (
    KitchenOrderApproveSerializer,
    KitchenOrderCreateSerializer,
    KitchenOrderSerializer,
)


class KitchenOrderViewSet(mixins.ListModelMixin, mixins.CreateModelMixin, viewsets.GenericViewSet):
    queryset = KitchenOrder.objects.prefetch_related('items__product').select_related(
        'ordered_by',
        'approved_by',
    )
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'post', 'patch', 'head', 'options']

    def get_serializer_class(self):
        if self.action == 'create':
            return KitchenOrderCreateSerializer
        return KitchenOrderSerializer

    def get_permissions(self):
        if self.action == 'create':
            return [IsKitchenStaff()]
        if self.action == 'list':
            return [IsChefManagerOrAdmin()]
        if self.action in ('approve', 'reject'):
            return [IsChef()]
        return super().get_permissions()

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.action == 'list':
            status_filter = self.request.query_params.get('status', KitchenOrder.STATUS_PENDING)
            return queryset.filter(status=status_filter)
        return queryset

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = serializer.save()
        return Response(
            KitchenOrderSerializer(order).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=['patch'], url_path='approve')
    def approve(self, request, pk=None):
        order = self.get_object()
        serializer = KitchenOrderApproveSerializer(
            data=request.data,
            context={'kitchen_order': order, 'request': request},
        )
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()
        return Response(KitchenOrderSerializer(updated).data)

    @action(detail=True, methods=['patch'], url_path='reject')
    def reject(self, request, pk=None):
        order = self.get_object()
        try:
            updated = order.reject(request.user)
        except DjangoValidationError as exc:
            return Response({'detail': exc.messages}, status=status.HTTP_400_BAD_REQUEST)
        return Response(KitchenOrderSerializer(updated).data)


class MyKitchenOrdersView(APIView):
    permission_classes = [IsKitchenStaff]

    def get(self, request):
        orders = KitchenOrder.objects.filter(
            ordered_by=request.user,
        ).prefetch_related('items__product').order_by('-created_at')
        return Response(KitchenOrderSerializer(orders, many=True).data)
