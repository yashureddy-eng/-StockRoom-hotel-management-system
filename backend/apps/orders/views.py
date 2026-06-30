from django.db.models import Avg, Count, Sum
from decimal import Decimal
from django.utils import timezone
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsChefOrAbove, IsManagerOrAdmin, IsWaiterOrAbove

from .models import Bill, BillSplit, CustomerOrder, CustomerReview, MenuItem, OrderItem, Recipe, RestaurantTable
from .serializers import (
    BillPaySerializer,
    BillSerializer,
    CustomerOrderSerializer,
    CustomerReviewCreateSerializer,
    CustomerReviewSerializer,
    OrderItemSerializer,
    PlaceOrderSerializer,
    RecipeSerializer,
    RecipeWriteSerializer,
    SendToKitchenSerializer,
    RestaurantTableSerializer,
)
from .services import (
    accept_order,
    build_menu_response,
    calculate_bill_splits,
    cancel_order,
    generate_bill,
    get_servings_available,
    get_tables_status,
    mark_item_prepared,
    mark_item_ready,
    mark_order_ready,
    mark_served,
    merge_tables,
    reject_order,
    save_bill_splits,
)
import logging

logger = logging.getLogger(__name__)
from .recipe_services import InsufficientStockError, sync_recipe_from_legacy


class CustomerOrderViewSet(mixins.ListModelMixin, mixins.CreateModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    queryset = CustomerOrder.objects.prefetch_related('items', 'bill').select_related('waiter', 'table', 'accepted_by')
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'post', 'patch', 'head', 'options']

    def get_serializer_class(self):
        if self.action == 'create':
            return PlaceOrderSerializer
        return CustomerOrderSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        status_filter = self.request.query_params.get('status')
        if status_filter:
            qs = qs.filter(status=status_filter)
        if user.role == 'waiter':
            qs = qs.filter(waiter=user)
        active = self.request.query_params.get('active')
        if active == 'true':
            qs = qs.exclude(status__in=[
                CustomerOrder.STATUS_CLOSED, CustomerOrder.STATUS_CANCELLED, CustomerOrder.STATUS_REJECTED,
            ])
        return qs

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = serializer.save()
        return Response(CustomerOrderSerializer(order).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['patch'], url_path='update-details')
    def update_details(self, request, pk=None):
        order = self.get_object()
        if not order.can_edit():
            return Response({'detail': 'Cannot edit after chef accepted.'}, status=status.HTTP_400_BAD_REQUEST)
        if 'covers' in request.data:
            order.covers = int(request.data['covers'])
        if 'notes' in request.data:
            order.notes = request.data['notes']
        order.save(update_fields=['covers', 'notes', 'updated_at'])
        return Response(CustomerOrderSerializer(order).data)

    @action(detail=True, methods=['post'], url_path='cancel')
    def cancel(self, request, pk=None):
        order = self.get_object()
        try:
            cancel_order(order)
        except ValueError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(CustomerOrderSerializer(order).data)

    @action(detail=True, methods=['post'], url_path='send-to-kitchen')
    def send_to_kitchen(self, request, pk=None):
        order = self.get_object()
        updates = []
        if 'covers' in request.data:
            order.covers = int(request.data['covers'])
            updates.append('covers')
        if 'notes' in request.data:
            order.notes = request.data.get('notes', '')
            updates.append('notes')
        if updates:
            updates.append('updated_at')
            order.save(update_fields=updates)
        serializer = SendToKitchenSerializer(data={}, context={'order': order})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(CustomerOrderSerializer(order).data)

    @action(detail=True, methods=['post'], url_path='add-item')
    def add_item(self, request, pk=None):
        order = self.get_object()
        if not order.can_edit():
            return Response({'detail': 'Cannot edit after chef accepted.'}, status=status.HTTP_400_BAD_REQUEST)
        menu_item_id = request.data.get('menu_item_id')
        quantity = int(request.data.get('quantity', 1))
        menu_item = MenuItem.objects.get(pk=menu_item_id)
        stock = get_servings_available(menu_item, quantity)
        if not stock['available']:
            return Response(stock, status=status.HTTP_400_BAD_REQUEST)
        existing = order.items.filter(menu_item=menu_item).first()
        if existing:
            existing.quantity += quantity
            existing.save()
        else:
            OrderItem.objects.create(
                order=order, menu_item=menu_item, item_name=menu_item.name,
                quantity=quantity, unit_price=menu_item.price,
            )
        order.recalculate_prep_time()
        return Response(CustomerOrderSerializer(order).data)

    @action(detail=True, methods=['post'], url_path='update-item')
    def update_item(self, request, pk=None):
        order = self.get_object()
        if not order.can_edit():
            return Response({'detail': 'Cannot edit after chef accepted.'}, status=status.HTTP_400_BAD_REQUEST)
        item_id = request.data.get('item_id')
        quantity = int(request.data.get('quantity', 1))
        item = order.items.get(pk=item_id)
        if quantity <= 0:
            item.delete()
        else:
            stock = get_servings_available(item.menu_item, quantity)
            if not stock['available']:
                return Response(stock, status=status.HTTP_400_BAD_REQUEST)
            item.quantity = quantity
            item.save()
        order.recalculate_prep_time()
        return Response(CustomerOrderSerializer(order).data)

    @action(detail=True, methods=['post'], url_path='remove-item')
    def remove_item(self, request, pk=None):
        order = self.get_object()
        if not order.can_edit():
            return Response({'detail': 'Cannot edit after chef accepted.'}, status=status.HTTP_400_BAD_REQUEST)
        order.items.filter(pk=request.data.get('item_id')).delete()
        order.recalculate_prep_time()
        return Response(CustomerOrderSerializer(order).data)

    @action(detail=True, methods=['post'], url_path='clear-items')
    def clear_items(self, request, pk=None):
        order = self.get_object()
        if not order.can_edit():
            return Response({'detail': 'Cannot edit after chef accepted.'}, status=status.HTTP_400_BAD_REQUEST)
        order.items.all().delete()
        return Response(CustomerOrderSerializer(order).data)

    @action(detail=True, methods=['post'], url_path='mark-served')
    def mark_served(self, request, pk=None):
        order = self.get_object()
        mark_served(order)
        return Response(CustomerOrderSerializer(order).data)

    @action(detail=True, methods=['post'], url_path='generate-bill')
    def generate_bill(self, request, pk=None):
        order = self.get_object()
        if order.status != CustomerOrder.STATUS_SERVED:
            return Response({'detail': 'Order must be served first.'}, status=status.HTTP_400_BAD_REQUEST)
        bill = generate_bill(order)
        return Response(BillSerializer(bill).data)

    @action(detail=False, methods=['get'], url_path='repeat-last')
    def repeat_last(self, request):
        table_id = request.query_params.get('table_id')
        today = timezone.localdate()
        last = CustomerOrder.objects.filter(
            table_id=table_id, created_at__date=today,
            status__in=[CustomerOrder.STATUS_CLOSED, CustomerOrder.STATUS_SERVED],
        ).order_by('-created_at').first()
        if not last:
            return Response({'detail': 'No previous order today.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(CustomerOrderSerializer(last).data)


class BillViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    queryset = Bill.objects.select_related('order', 'order__waiter').prefetch_related('order__items')
    serializer_class = BillSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'patch', 'head', 'options']

    @action(detail=True, methods=['patch'], url_path='pay')
    def pay(self, request, pk=None):
        bill = self.get_object()
        if bill.status == Bill.STATUS_PAID:
            return Response({'detail': 'Bill is already paid.'}, status=status.HTTP_400_BAD_REQUEST)
        serializer = BillPaySerializer(data=request.data, context={'bill': bill})
        serializer.is_valid(raise_exception=True)
        paid_bill = serializer.save()
        return Response(BillSerializer(paid_bill).data)

    @action(detail=True, methods=['post'], url_path='complimentary')
    def complimentary(self, request, pk=None):
        if request.user.role not in ('admin', 'manager'):
            return Response({'detail': 'Not allowed.'}, status=status.HTTP_403_FORBIDDEN)
        bill = self.get_object()
        item = OrderItem.objects.get(pk=request.data.get('item_id'), order=bill.order_id)
        item.is_complimentary = request.data.get('complimentary', True)
        item.save()
        bill.recalculate_totals()
        return Response(BillSerializer(bill).data)

    @action(detail=True, methods=['post'], url_path='split')
    def split(self, request, pk=None):
        bill = self.get_object()
        splits = request.data.get('splits', [])
        if not splits:
            return Response({'detail': 'Provide splits array.'}, status=status.HTTP_400_BAD_REQUEST)
        if request.data.get('save'):
            result = save_bill_splits(bill, splits)
        else:
            result = calculate_bill_splits(bill, splits)
        return Response({'splits': result})

    @action(detail=True, methods=['get'], url_path='splits')
    def list_splits(self, request, pk=None):
        bill = self.get_object()
        splits = bill.splits.all()
        return Response({
            'splits': [
                {
                    'label': s.label,
                    'item_ids': s.item_ids,
                    'subtotal': float(s.subtotal),
                    'tax_amount': float(s.tax_amount),
                    'total_amount': float(s.total_amount),
                }
                for s in splits
            ],
        })


class MenuAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(build_menu_response())


class CheckStockAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, menu_item_id):
        quantity = int(request.query_params.get('quantity', 1))
        menu_item = MenuItem.objects.get(pk=menu_item_id)
        return Response(get_servings_available(menu_item, quantity))


class TablesAPIView(APIView):
    # Allow read-only access without authentication so the restaurant floor UI can load tables.
    # Mutating actions still require explicit auth in other endpoints.
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request):
        result = get_tables_status()
        try:
            user = request.user.username
        except Exception:
            user = 'anonymous'
        logger.info('Tables requested by %s, returning %d tables', user, len(result))
        return Response(result)

    def post(self, request):
        # Create a new table
        if request.user.role not in ('admin', 'manager'):
            return Response({'detail': 'Not allowed.'}, status=status.HTTP_403_FORBIDDEN)
        serializer = RestaurantTableSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        table = serializer.save()
        return Response(RestaurantTableSerializer(table).data, status=status.HTTP_201_CREATED)


class TableDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        # Update table
        if request.user.role not in ('admin', 'manager'):
            return Response({'detail': 'Not allowed.'}, status=status.HTTP_403_FORBIDDEN)
        try:
            table = RestaurantTable.objects.get(pk=pk)
        except RestaurantTable.DoesNotExist:
            return Response({'detail': 'Not found.'}, status=status.HTTP_404_NOT_FOUND)
        serializer = RestaurantTableSerializer(table, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(RestaurantTableSerializer(table).data)

    def delete(self, request, pk):
        if request.user.role not in ('admin', 'manager'):
            return Response({'detail': 'Not allowed.'}, status=status.HTTP_403_FORBIDDEN)
        try:
            table = RestaurantTable.objects.get(pk=pk)
        except RestaurantTable.DoesNotExist:
            return Response({'detail': 'Not found.'}, status=status.HTTP_404_NOT_FOUND)
        table.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class KitchenDisplayAPIView(APIView):
    permission_classes = [IsChefOrAbove]

    def get(self, request):
        pending = CustomerOrder.objects.filter(status=CustomerOrder.STATUS_PENDING).prefetch_related('items', 'waiter')
        preparing = CustomerOrder.objects.filter(status=CustomerOrder.STATUS_PREPARING).prefetch_related('items', 'waiter', 'accepted_by')
        ready = CustomerOrder.objects.filter(status=CustomerOrder.STATUS_READY).prefetch_related('items', 'waiter')

        def serialize_orders(qs):
            result = []
            for order in qs:
                items_data = OrderItemSerializer(order.items.all(), many=True).data
                veg_items = [i for i in items_data if i.get('is_veg') and not i.get('is_beverage')]
                nonveg_items = [i for i in items_data if not i.get('is_veg')]
                result.append({
                    'id': order.id,
                    'order_no': order.order_no,
                    'table_number': order.table_number,
                    'waiter_name': order.waiter.username,
                    'accepted_by_name': (order.accepted_by.get_full_name() or order.accepted_by.username) if order.accepted_by else None,
                    'status': order.status,
                    'created_at': order.created_at,
                    'accepted_at': order.accepted_at,
                    'covers': order.covers,
                    'notes': order.notes,
                    'items': items_data,
                    'veg_items': veg_items,
                    'nonveg_items': nonveg_items,
                })
            return result

        return Response({
            'new': serialize_orders(pending),
            'preparing': serialize_orders(preparing),
            'ready': serialize_orders(ready),
            'counts': {
                'new': pending.count(),
                'preparing': preparing.count(),
                'ready': ready.count(),
            },
        })


class KitchenActionAPIView(APIView):
    permission_classes = [IsChefOrAbove]

    def post(self, request, order_id, action):
        order = CustomerOrder.objects.get(pk=order_id)
        if action == 'accept':
            try:
                accept_order(order, request.user)
            except ValueError as e:
                return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        elif action == 'reject':
            reason = request.data.get('reason', 'Rejected by kitchen')
            reject_order(order, reason)
        elif action == 'ready':
            mark_order_ready(order)
        elif action == 'item-ready':
            item = OrderItem.objects.get(pk=request.data.get('item_id'), order=order)
            mark_item_ready(item)
            order.refresh_from_db()
        elif action == 'mark-prepared':
            item = OrderItem.objects.get(pk=request.data.get('item_id'), order=order)
            try:
                mark_item_prepared(item, request.user)
            except InsufficientStockError as e:
                return Response({
                    'detail': str(e),
                    'shortages': e.shortages,
                    'insufficient_stock': True,
                }, status=status.HTTP_400_BAD_REQUEST)
            except ValueError as e:
                return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)
            order.refresh_from_db()
        else:
            return Response({'detail': 'Invalid action.'}, status=status.HTTP_400_BAD_REQUEST)
        return Response(CustomerOrderSerializer(order).data)


class ReviewViewSet(mixins.CreateModelMixin, viewsets.GenericViewSet):
    queryset = CustomerReview.objects.select_related('customer_order')
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.action == 'create':
            return CustomerReviewCreateSerializer
        return CustomerReviewSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        review = serializer.save()
        return Response(CustomerReviewSerializer(review).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['get'], url_path='summary')
    def summary(self, request):
        today = timezone.localdate()
        qs = CustomerReview.objects.filter(created_at__date=today)
        all_reviews = CustomerReview.objects.all()
        breakdown = {f'{i}_star': all_reviews.filter(rating=i).count() for i in range(1, 6)}
        emoji_counts = {}
        for emoji, _ in CustomerReview.EMOJI_CHOICES:
            emoji_counts[emoji] = qs.filter(emoji_reaction=emoji).count()
        recent = CustomerReviewSerializer(all_reviews.order_by('-created_at')[:10], many=True).data
        return Response({
            'total_reviews': all_reviews.count(),
            'today_reviews': qs.count(),
            'avg_overall': round(all_reviews.aggregate(v=Avg('rating'))['v'] or 0, 1),
            'avg_food': round(all_reviews.aggregate(v=Avg('food_rating'))['v'] or 0, 1),
            'avg_service': round(all_reviews.aggregate(v=Avg('service_rating'))['v'] or 0, 1),
            'avg_ambience': round(all_reviews.aggregate(v=Avg('ambience_rating'))['v'] or 0, 1),
            'today_avg_overall': round(qs.aggregate(v=Avg('rating'))['v'] or 0, 1),
            'today_avg_food': round(qs.aggregate(v=Avg('food_rating'))['v'] or 0, 1),
            'today_avg_service': round(qs.aggregate(v=Avg('service_rating'))['v'] or 0, 1),
            'rating_breakdown': breakdown,
            'emoji_counts': emoji_counts,
            'recent_reviews': recent,
        })


class ManagerDashboardExtrasAPIView(APIView):
    permission_classes = [IsManagerOrAdmin]

    def get(self, request):
        today = timezone.localdate()
        reviews_qs = CustomerReview.objects.filter(created_at__date=today)
        best_selling = (
            OrderItem.objects.filter(order__created_at__date=today)
            .values('item_name')
            .annotate(qty=Sum('quantity'), revenue=Sum('line_total'))
            .order_by('-qty')[:5]
        )
        waiter_perf = []
        closed_today = CustomerOrder.objects.filter(
            created_at__date=today, status=CustomerOrder.STATUS_CLOSED,
        ).select_related('waiter', 'bill', 'review')
        waiter_map = {}
        for order in closed_today:
            w = order.waiter
            key = w.id
            if key not in waiter_map:
                waiter_map[key] = {
                    'waiter__username': w.username,
                    'waiter__first_name': w.first_name,
                    'waiter__last_name': w.last_name,
                    'orders': 0,
                    'revenue': Decimal('0'),
                    'ratings': [],
                }
            waiter_map[key]['orders'] += 1
            if hasattr(order, 'bill') and order.bill:
                waiter_map[key]['revenue'] += order.bill.total_amount
            try:
                waiter_map[key]['ratings'].append(order.review.rating)
            except CustomerReview.DoesNotExist:
                pass
        for entry in waiter_map.values():
            rev = entry.pop('revenue')
            ratings = entry.pop('ratings')
            entry['revenue'] = float(rev)
            entry['avg_bill'] = round(float(rev) / entry['orders'], 2) if entry['orders'] else 0
            entry['avg_rating'] = round(sum(ratings) / len(ratings), 1) if ratings else None
            waiter_perf.append(entry)
        complimentary_total = (
            OrderItem.objects.filter(is_complimentary=True, order__created_at__date=today)
            .aggregate(total=Sum('unit_price'))
        )
        return Response({
            'reviews': {
                'total': reviews_qs.count(),
                'avg_overall': round(reviews_qs.aggregate(v=Avg('rating'))['v'] or 0, 1),
                'avg_food': round(reviews_qs.aggregate(v=Avg('food_rating'))['v'] or 0, 1),
                'avg_service': round(reviews_qs.aggregate(v=Avg('service_rating'))['v'] or 0, 1),
                'emoji_counts': {
                    emoji: reviews_qs.filter(emoji_reaction=emoji).count()
                    for emoji, _ in CustomerReview.EMOJI_CHOICES
                },
            },
            'best_selling': list(best_selling),
            'waiter_performance': waiter_perf,
            'complimentary_items_today': complimentary_total.get('total') or 0,
        })


class MenuUnavailableAPIView(APIView):
    permission_classes = [IsChefOrAbove]

    def post(self, request, menu_item_id):
        item = MenuItem.objects.get(pk=menu_item_id)
        item.unavailable_today = request.data.get('unavailable', True)
        item.save(update_fields=['unavailable_today'])
        return Response({'id': item.id, 'unavailable_today': item.unavailable_today})


class TableMergeAPIView(APIView):
    permission_classes = [IsManagerOrAdmin]

    def post(self, request):
        table_ids = request.data.get('table_ids', [])
        try:
            primary = merge_tables(table_ids)
        except ValueError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        tables = RestaurantTable.objects.filter(pk__in=table_ids).order_by('number')
        return Response({
            'merged': primary.number,
            'seats': primary.seats,
            'tables': [t.number for t in tables],
        })


class RecipeViewSet(viewsets.ModelViewSet):
    queryset = Recipe.objects.select_related('menu_item').prefetch_related('lines', 'lines__product')

    def get_permissions(self):
        if self.action in ('create', 'update', 'partial_update', 'destroy'):
            return [IsChefOrAbove()]
        return [IsAuthenticated()]

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return RecipeWriteSerializer
        return RecipeSerializer

    def list(self, request):
        for item in MenuItem.objects.filter(is_active=True):
            sync_recipe_from_legacy(item)
        recipes = self.get_queryset()
        items_without = MenuItem.objects.filter(is_active=True, recipe__isnull=True)
        data = RecipeSerializer(recipes, many=True).data
        for item in items_without:
            data.append({
                'id': None,
                'menu_item': item.id,
                'menu_item_name': item.name,
                'menu_item_category': item.category,
                'notes': '',
                'lines': [],
                'updated_at': None,
            })
        return Response(sorted(data, key=lambda r: r['menu_item_name']))

    def create(self, request):
        serializer = RecipeWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        recipe = serializer.save()
        return Response(RecipeSerializer(recipe).data, status=status.HTTP_201_CREATED)

    def update(self, request, pk=None):
        recipe = self.get_object()
        serializer = RecipeWriteSerializer(recipe, data=request.data)
        serializer.is_valid(raise_exception=True)
        recipe = serializer.save()
        return Response(RecipeSerializer(recipe).data)

    def destroy(self, request, pk=None):
        recipe = self.get_object()
        recipe.lines.all().delete()
        recipe.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
