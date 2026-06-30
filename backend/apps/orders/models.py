from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils import timezone

from products.models import Product, Ingredient


class RestaurantTable(models.Model):
    STATUS_FREE = 'free'
    STATUS_OCCUPIED = 'occupied'

    STATUS_CHOICES = [
        (STATUS_FREE, 'Free'),
        (STATUS_OCCUPIED, 'Occupied'),
    ]

    number = models.PositiveIntegerField(unique=True)
    seats = models.PositiveIntegerField(default=4)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_FREE)
    merged_with = models.ForeignKey(
        'self', null=True, blank=True, on_delete=models.SET_NULL, related_name='merged_tables',
    )

    class Meta:
        ordering = ['number']

    def __str__(self):
        return f'Table {self.number}'

    def mark_free(self):
        self.status = self.STATUS_FREE
        self.save(update_fields=['status'])


class MenuItem(models.Model):
    CATEGORY_CHOICES = [
        ('veg_starter', '🥗 Veg Starter'),
        ('veg_main', '🍛 Veg Main Course'),
        ('veg_rice', '🍚 Veg Rice & Bread'),
        ('veg_dessert', '🍮 Veg Dessert'),
        ('nonveg_starter', '🍗 Non-Veg Starter'),
        ('nonveg_main', '🍖 Non-Veg Main Course'),
        ('nonveg_rice', '🍚 Non-Veg Rice & Bread'),
        ('hot_drinks', '☕ Hot Drinks'),
        ('cold_drinks', '🥤 Cold Drinks'),
        ('juices', '🍹 Fresh Juices'),
        ('todays_special', "⭐ Today's Special"),
        ('kids_menu', '👶 Kids Menu'),
    ]

    SPICE_MILD = 'mild'
    SPICE_MEDIUM = 'medium'
    SPICE_SPICY = 'spicy'
    SPICE_EXTRA = 'extra_spicy'
    SPICE_CHOICES = [
        (SPICE_MILD, 'Mild'),
        (SPICE_MEDIUM, 'Medium'),
        (SPICE_SPICY, 'Spicy'),
        (SPICE_EXTRA, 'Extra Spicy'),
    ]

    name = models.CharField(max_length=200)
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    is_veg = models.BooleanField(default=True)
    spice_level = models.CharField(max_length=20, choices=SPICE_CHOICES, default=SPICE_MEDIUM)
    preparation_time = models.PositiveIntegerField(default=15)
    calories = models.PositiveIntegerField(null=True, blank=True)
    is_todays_special = models.BooleanField(default=False)
    image_url = models.CharField(max_length=500, blank=True)
    available_from = models.TimeField(null=True, blank=True)
    available_till = models.TimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    unavailable_today = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['category', 'name']

    def __str__(self):
        return self.name


class MenuItemIngredient(models.Model):
    menu_item = models.ForeignKey(MenuItem, on_delete=models.CASCADE, related_name='ingredients')
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity_used = models.DecimalField(max_digits=12, decimal_places=3, default=1)

    class Meta:
        unique_together = ['menu_item', 'product']

    def __str__(self):
        return f'{self.menu_item.name} — {self.product.name}'


class Recipe(models.Model):
    menu_item = models.OneToOneField(MenuItem, on_delete=models.CASCADE, related_name='recipe')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['menu_item__name']

    def __str__(self):
        return f'Recipe: {self.menu_item.name}'


class RecipeLine(models.Model):
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE, related_name='lines')
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='recipe_lines')
    ingredient = models.ForeignKey(
        Ingredient,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name='order_recipe_lines',
    )
    quantity = models.DecimalField(max_digits=12, decimal_places=3, default=1)
    unit = models.CharField(max_length=20, choices=Product.UNIT_CHOICES, default=Product.UNIT_KG)

    class Meta:
        unique_together = ['recipe', 'product']
        ordering = ['ingredient__name']

    @property
    def ingredient_name(self):
        return self.ingredient.name if self.ingredient_id else ''

    def save(self, *args, **kwargs):
        if not self.unit and self.product_id:
            self.unit = self.product.unit
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.ingredient_name} {self.quantity} {self.unit}'


class CustomerOrder(models.Model):
    STATUS_OPEN = 'open'
    STATUS_PENDING = 'pending'
    STATUS_PREPARING = 'preparing'
    STATUS_READY = 'ready'
    STATUS_SERVED = 'served'
    STATUS_REJECTED = 'rejected'
    STATUS_CLOSED = 'closed'
    STATUS_CANCELLED = 'cancelled'

    STATUS_CHOICES = [
        (STATUS_OPEN, 'Open'),
        (STATUS_PENDING, 'Pending Kitchen'),
        (STATUS_PREPARING, 'Preparing'),
        (STATUS_READY, 'Ready'),
        (STATUS_SERVED, 'Served'),
        (STATUS_REJECTED, 'Rejected'),
        (STATUS_CLOSED, 'Closed'),
        (STATUS_CANCELLED, 'Cancelled'),
    ]

    order_no = models.CharField(max_length=20, unique=True, blank=True)
    table = models.ForeignKey(RestaurantTable, on_delete=models.PROTECT, related_name='orders', null=True, blank=True)
    table_number = models.IntegerField()
    waiter = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='customer_orders',
    )
    covers = models.PositiveIntegerField(default=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_OPEN)
    notes = models.TextField(blank=True)
    rejection_reason = models.TextField(blank=True)
    accepted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='accepted_orders',
    )
    accepted_at = models.DateTimeField(null=True, blank=True)
    ready_at = models.DateTimeField(null=True, blank=True)
    served_at = models.DateTimeField(null=True, blank=True)
    estimated_prep_minutes = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.order_no:
            super().save(*args, **kwargs)
            self.order_no = f'ORD-{self.pk:04d}'
            CustomerOrder.objects.filter(pk=self.pk).update(order_no=self.order_no)
        else:
            super().save(*args, **kwargs)

    def __str__(self):
        return self.order_no or f'Order #{self.pk}'

    @property
    def subtotal(self):
        return sum((item.line_total for item in self.items.all()), Decimal('0'))

    def can_edit(self):
        return self.status in (self.STATUS_OPEN, self.STATUS_PENDING)

    def recalculate_prep_time(self):
        times = [item.menu_item.preparation_time for item in self.items.select_related('menu_item') if item.menu_item_id]
        self.estimated_prep_minutes = max(times) + (len(times) - 1) * 5 if times else 15
        self.save(update_fields=['estimated_prep_minutes'])


class OrderItem(models.Model):
    order = models.ForeignKey(CustomerOrder, on_delete=models.CASCADE, related_name='items')
    menu_item = models.ForeignKey(MenuItem, on_delete=models.PROTECT, null=True, blank=True)
    item_name = models.CharField(max_length=200)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    line_total = models.DecimalField(max_digits=12, decimal_places=2)
    is_complimentary = models.BooleanField(default=False)
    is_ready = models.BooleanField(default=False)
    is_prepared = models.BooleanField(default=False)

    class Meta:
        ordering = ['id']

    def save(self, *args, **kwargs):
        if self.is_complimentary:
            self.line_total = Decimal('0')
        else:
            self.line_total = Decimal(str(self.unit_price)) * self.quantity
        super().save(*args, **kwargs)


class Bill(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_PAID = 'paid'
    STATUS_CHOICES = [(STATUS_PENDING, 'Pending'), (STATUS_PAID, 'Paid')]

    PAYMENT_CASH = 'cash'
    PAYMENT_CARD = 'card'
    PAYMENT_UPI = 'upi'
    PAYMENT_METHODS = [
        (PAYMENT_CASH, 'Cash'),
        (PAYMENT_CARD, 'Card'),
        (PAYMENT_UPI, 'UPI'),
    ]

    bill_no = models.CharField(max_length=20, unique=True, blank=True)
    order = models.OneToOneField(CustomerOrder, on_delete=models.PROTECT, related_name='bill')
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    tax_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    payment_method = models.CharField(max_length=10, choices=PAYMENT_METHODS, blank=True)
    transaction_id = models.CharField(max_length=100, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        super().save(*args, **kwargs)
        if is_new and not self.bill_no:
            self.bill_no = f'BILL-{self.pk:04d}'
            Bill.objects.filter(pk=self.pk).update(bill_no=self.bill_no)

    def recalculate_totals(self):
        subtotal = self.order.subtotal
        cgst = subtotal * Decimal('0.025')
        sgst = subtotal * Decimal('0.025')
        self.subtotal = subtotal
        self.tax_amount = cgst + sgst
        self.total_amount = subtotal + self.tax_amount - Decimal(str(self.discount_amount))
        self.save(update_fields=['subtotal', 'tax_amount', 'total_amount'])

    def mark_paid(self, payment_method, transaction_id=''):
        from financials.services import create_earnings_from_bill

        if self.status == self.STATUS_PAID:
            return self
        self.payment_method = payment_method
        self.transaction_id = transaction_id
        self.status = self.STATUS_PAID
        self.paid_at = timezone.now()
        self.save()
        self.order.status = CustomerOrder.STATUS_CLOSED
        self.order.save(update_fields=['status'])
        if self.order.table_id:
            self.order.table.mark_free()
        create_earnings_from_bill(self)
        return self


class BillSplit(models.Model):
    bill = models.ForeignKey(Bill, on_delete=models.CASCADE, related_name='splits')
    label = models.CharField(max_length=50)
    item_ids = models.JSONField(default=list)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    tax_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)


class CustomerReview(models.Model):
    EMOJI_CHOICES = [
        ('😞', '😞'),
        ('😐', '😐'),
        ('🙂', '🙂'),
        ('😊', '😊'),
        ('🤩', '🤩'),
    ]

    customer_order = models.OneToOneField(CustomerOrder, on_delete=models.CASCADE, related_name='review')
    table_number = models.IntegerField()
    rating = models.PositiveSmallIntegerField()
    food_rating = models.PositiveSmallIntegerField()
    service_rating = models.PositiveSmallIntegerField()
    ambience_rating = models.PositiveSmallIntegerField(default=4)
    review_text = models.TextField(blank=True)
    emoji_reaction = models.CharField(max_length=10, choices=EMOJI_CHOICES, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
