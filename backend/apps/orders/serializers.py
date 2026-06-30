from rest_framework import serializers

from products.models import Product, Ingredient

from .models import Bill, CustomerOrder, CustomerReview, MenuItem, OrderItem, Recipe, RecipeLine, RestaurantTable
from .services import menu_item_payload


class RestaurantTableSerializer(serializers.ModelSerializer):
    class Meta:
        model = RestaurantTable
        fields = ['id', 'number', 'seats', 'status']


class OrderItemSerializer(serializers.ModelSerializer):
    is_veg = serializers.SerializerMethodField()
    menu_item_id = serializers.IntegerField(source='menu_item.id', read_only=True, allow_null=True)
    category = serializers.SerializerMethodField()
    is_beverage = serializers.SerializerMethodField()

    class Meta:
        model = OrderItem
        fields = [
            'id', 'menu_item_id', 'item_name', 'quantity', 'unit_price',
            'line_total', 'is_complimentary', 'is_ready', 'is_prepared', 'is_veg', 'category', 'is_beverage',
        ]
        read_only_fields = ['id', 'line_total', 'is_ready', 'is_prepared']

    def get_is_veg(self, obj):
        return obj.menu_item.is_veg if obj.menu_item_id else True

    def get_category(self, obj):
        return obj.menu_item.category if obj.menu_item_id else ''

    def get_is_beverage(self, obj):
        cat = self.get_category(obj)
        return cat in ('hot_drinks', 'cold_drinks', 'juices')


class BillSerializer(serializers.ModelSerializer):
    waiter_name = serializers.SerializerMethodField()
    table_number = serializers.IntegerField(source='order.table_number', read_only=True)
    covers = serializers.IntegerField(source='order.covers', read_only=True)
    order_no = serializers.CharField(source='order.order_no', read_only=True)

    class Meta:
        model = Bill
        fields = [
            'id', 'bill_no', 'order', 'order_no', 'table_number', 'covers',
            'waiter_name', 'subtotal', 'tax_amount', 'discount_amount',
            'total_amount', 'payment_method', 'transaction_id', 'status', 'paid_at', 'created_at',
        ]
        read_only_fields = fields

    def get_waiter_name(self, obj):
        u = obj.order.waiter
        return f'{u.first_name} {u.last_name}'.strip() or u.username


class CustomerOrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    bill = BillSerializer(read_only=True)
    waiter_name = serializers.CharField(source='waiter.username', read_only=True)
    accepted_by_name = serializers.SerializerMethodField()
    can_edit = serializers.SerializerMethodField()

    class Meta:
        model = CustomerOrder
        fields = [
            'id', 'order_no', 'table', 'table_number', 'waiter', 'waiter_name',
            'covers', 'status', 'notes', 'rejection_reason', 'items', 'bill',
            'accepted_by', 'accepted_by_name', 'accepted_at', 'ready_at', 'served_at',
            'estimated_prep_minutes', 'can_edit', 'created_at', 'updated_at',
        ]

    def get_accepted_by_name(self, obj):
        if not obj.accepted_by:
            return None
        u = obj.accepted_by
        return f'{u.first_name} {u.last_name}'.strip() or u.username

    def get_can_edit(self, obj):
        return obj.can_edit()


class PlaceOrderItemSerializer(serializers.Serializer):
    menu_item_id = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1)


class PlaceOrderSerializer(serializers.Serializer):
    table_id = serializers.IntegerField()
    covers = serializers.IntegerField(min_value=1, default=2)
    notes = serializers.CharField(required=False, allow_blank=True)
    items = PlaceOrderItemSerializer(many=True, required=False, default=list)

    def create(self, validated_data):
        from .services import get_servings_available

        table = RestaurantTable.objects.get(pk=validated_data['table_id'])
        if table.status == RestaurantTable.STATUS_OCCUPIED:
            active = table.orders.exclude(
                status__in=[CustomerOrder.STATUS_CLOSED, CustomerOrder.STATUS_CANCELLED, CustomerOrder.STATUS_REJECTED],
            ).first()
            if active and active.status != CustomerOrder.STATUS_OPEN:
                raise serializers.ValidationError('Table is occupied.')

        order = CustomerOrder.objects.create(
            table=table,
            table_number=table.number,
            waiter=self.context['request'].user,
            covers=validated_data.get('covers', 2),
            notes=validated_data.get('notes', ''),
            status=CustomerOrder.STATUS_OPEN,
        )
        table.status = RestaurantTable.STATUS_OCCUPIED
        table.save(update_fields=['status'])

        for item_data in validated_data['items']:
            menu_item = MenuItem.objects.get(pk=item_data['menu_item_id'])
            stock = get_servings_available(menu_item, item_data['quantity'])
            if not stock['available']:
                raise serializers.ValidationError(stock['message'])
            OrderItem.objects.create(
                order=order,
                menu_item=menu_item,
                item_name=menu_item.name,
                quantity=item_data['quantity'],
                unit_price=menu_item.price,
            )
        order.recalculate_prep_time()
        return order


class SendToKitchenSerializer(serializers.Serializer):
    def save(self, **kwargs):
        order = self.context['order']
        if not order.can_edit():
            raise serializers.ValidationError('Order cannot be modified after kitchen accepted.')
        order.status = CustomerOrder.STATUS_PENDING
        order.save(update_fields=['status', 'updated_at'])
        return order


class BillPaySerializer(serializers.Serializer):
    payment_method = serializers.ChoiceField(choices=Bill.PAYMENT_METHODS)
    transaction_id = serializers.CharField(required=False, allow_blank=True, default='')

    def save(self, **kwargs):
        bill = self.context['bill']
        return bill.mark_paid(
            self.validated_data['payment_method'],
            self.validated_data.get('transaction_id', ''),
        )


class CustomerReviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerReview
        fields = [
            'id', 'customer_order', 'table_number', 'rating', 'food_rating',
            'service_rating', 'ambience_rating', 'review_text', 'emoji_reaction', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']


class CustomerReviewCreateSerializer(serializers.Serializer):
    order_id = serializers.IntegerField()
    rating = serializers.IntegerField(min_value=1, max_value=5)
    food_rating = serializers.IntegerField(min_value=1, max_value=5)
    service_rating = serializers.IntegerField(min_value=1, max_value=5)
    ambience_rating = serializers.IntegerField(min_value=1, max_value=5, required=False, default=4)
    review_text = serializers.CharField(required=False, allow_blank=True)
    emoji_reaction = serializers.ChoiceField(choices=CustomerReview.EMOJI_CHOICES, required=False, allow_blank=True)

    def create(self, validated_data):
        order = CustomerOrder.objects.get(pk=validated_data.pop('order_id'))
        if order.status != CustomerOrder.STATUS_CLOSED:
            raise serializers.ValidationError('Review only after bill is paid.')
        review, _ = CustomerReview.objects.update_or_create(
            customer_order=order,
            defaults={
                'table_number': order.table_number,
                **validated_data,
            },
        )
        return review


class RecipeLineSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    ingredient_name = serializers.CharField(source='ingredient.name', read_only=True)

    class Meta:
        model = RecipeLine
        fields = ['id', 'product', 'product_name', 'ingredient', 'ingredient_name', 'quantity', 'unit']

    def validate(self, attrs):
        product = attrs.get('product') or (self.instance.product if self.instance else None)
        if product and not attrs.get('unit'):
            attrs['unit'] = product.unit
        return attrs


class RecipeLineWriteSerializer(serializers.Serializer):
    id = serializers.IntegerField(required=False)
    product = serializers.IntegerField()
    ingredient = serializers.IntegerField()
    quantity = serializers.DecimalField(max_digits=12, decimal_places=3)
    unit = serializers.CharField(max_length=20, required=False)


class RecipeSerializer(serializers.ModelSerializer):
    menu_item_name = serializers.CharField(source='menu_item.name', read_only=True)
    menu_item_category = serializers.CharField(source='menu_item.category', read_only=True)
    lines = RecipeLineSerializer(many=True, read_only=True)

    class Meta:
        model = Recipe
        fields = ['id', 'menu_item', 'menu_item_name', 'menu_item_category', 'notes', 'lines', 'updated_at']


class RecipeWriteSerializer(serializers.Serializer):
    menu_item = serializers.IntegerField()
    notes = serializers.CharField(required=False, allow_blank=True, default='')
    lines = RecipeLineWriteSerializer(many=True)

    def create(self, validated_data):
        from products.models import Ingredient
        from .recipe_services import ensure_recipe

        menu_item = MenuItem.objects.get(pk=validated_data['menu_item'])
        recipe, _ = Recipe.objects.get_or_create(menu_item=menu_item)
        recipe.notes = validated_data.get('notes', '')
        recipe.save(update_fields=['notes', 'updated_at'])
        recipe.lines.all().delete()
        for line_data in validated_data['lines']:
            product = Product.objects.get(pk=line_data['product'])
            ingredient = Ingredient.objects.get(pk=line_data['ingredient'])
            RecipeLine.objects.create(
                recipe=recipe,
                product=product,
                ingredient=ingredient,
                quantity=line_data['quantity'],
                unit=line_data.get('unit') or product.unit,
            )
        return recipe

    def update(self, instance, validated_data):
        from products.models import Ingredient

        instance.notes = validated_data.get('notes', instance.notes)
        instance.save(update_fields=['notes', 'updated_at'])
        if 'lines' in validated_data:
            instance.lines.all().delete()
            for line_data in validated_data['lines']:
                product = Product.objects.get(pk=line_data['product'])
                ingredient = Ingredient.objects.get(pk=line_data['ingredient'])
                RecipeLine.objects.create(
                    recipe=instance,
                    product=product,
                    ingredient=ingredient,
                    quantity=line_data['quantity'],
                    unit=line_data.get('unit') or product.unit,
                )
        return instance
