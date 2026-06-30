from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction

from products.models import Product


# New ledger-first models (Property, StockLedger, StockBalance, PurchaseRequest)


class Property(models.Model):
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=20, unique=True)
    address = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'Properties'
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.code})'


class PurchaseRequest(models.Model):
    property = models.ForeignKey(Property, on_delete=models.PROTECT, related_name='purchase_requests')
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)
    is_approved = models.BooleanField(default=False)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'PR {self.pk} @ {self.property.code}'


class StockLedger(models.Model):
    TRANSACTION_RECEIVE = 'receive'
    TRANSACTION_ISSUE = 'issue'
    TRANSACTION_CONSUME = 'consume'
    TRANSACTION_WASTE = 'waste'
    TRANSACTION_ADJUST_UP = 'adjust_up'
    TRANSACTION_ADJUST_DOWN = 'adjust_down'
    TRANSACTION_RETURN = 'return'

    TRANSACTION_TYPE_CHOICES = [
        (TRANSACTION_RECEIVE, 'Received from Supplier'),
        (TRANSACTION_ISSUE, 'Issued to Kitchen'),
        (TRANSACTION_CONSUME, 'Consumed (Recipe)'),
        (TRANSACTION_WASTE, 'Wastage / Spoilage'),
        (TRANSACTION_ADJUST_UP, 'Adjustment (Increase)'),
        (TRANSACTION_ADJUST_DOWN, 'Adjustment (Decrease)'),
        (TRANSACTION_RETURN, 'Returned to Supplier'),
    ]

    POSITIVE_TYPES = {TRANSACTION_RECEIVE, TRANSACTION_ADJUST_UP}
    NEGATIVE_TYPES = {TRANSACTION_ISSUE, TRANSACTION_CONSUME, TRANSACTION_WASTE,
                      TRANSACTION_ADJUST_DOWN, TRANSACTION_RETURN}

    property = models.ForeignKey(Property, on_delete=models.PROTECT, related_name='stock_ledger_entries')
    # ingredient: reused Product model as the repo currently models ingredients as Product
    ingredient = models.ForeignKey('products.Ingredient', on_delete=models.PROTECT, related_name='ledger_entries')
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPE_CHOICES)
    quantity_in_base_unit = models.DecimalField(max_digits=18, decimal_places=6)
    quantity_entered = models.DecimalField(max_digits=12, decimal_places=4)
    unit_entered = models.ForeignKey('products.UnitOfMeasure', on_delete=models.PROTECT, related_name='ledger_entries')
    unit_cost = models.DecimalField(max_digits=12, decimal_places=4, default=0)
    total_cost = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    reference = models.CharField(max_length=200, blank=True)
    note = models.TextField(blank=True)
    is_short_delivery = models.BooleanField(default=False)
    expected_quantity = models.DecimalField(max_digits=12, decimal_places=4, null=True, blank=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='stock_entries')
    created_at = models.DateTimeField(auto_now_add=True)
    order_item = models.ForeignKey('orders.OrderItem', null=True, blank=True, on_delete=models.SET_NULL, related_name='stock_deductions')
    purchase_request = models.ForeignKey(PurchaseRequest, null=True, blank=True, on_delete=models.SET_NULL, related_name='deliveries')

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['property', 'ingredient']),
            models.Index(fields=['transaction_type']),
            models.Index(fields=['created_at']),
        ]

    def save(self, *args, **kwargs):
        from decimal import Decimal
        base_qty = self.unit_entered.to_base(self.quantity_entered)
        if self.transaction_type in self.NEGATIVE_TYPES:
            self.quantity_in_base_unit = -abs(base_qty)
        else:
            self.quantity_in_base_unit = abs(base_qty)
        self.total_cost = abs(self.quantity_in_base_unit) * Decimal(str(self.unit_cost))
        super().save(*args, **kwargs)

    def __str__(self):
        return f'[{self.transaction_type}] {self.ingredient.name} {self.quantity_in_base_unit} @ {self.property.code}'


class StockBalance(models.Model):
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='balances')
    ingredient = models.ForeignKey('products.Ingredient', on_delete=models.CASCADE, related_name='balances')
    balance_in_base_unit = models.DecimalField(max_digits=18, decimal_places=6, default=0)
    last_updated = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['property', 'ingredient']

    def __str__(self):
        return f'{self.property.code} | {self.ingredient.name}: {self.balance_in_base_unit}'


class StockMovement(models.Model):
    TYPE_IN = 'IN'
    TYPE_OUT = 'OUT'
    TYPE_DEFECT = 'DEFECT'
    TYPE_WASTE = 'WASTE'
    TYPE_ADJUST = 'ADJUST'
    TYPE_RETURN = 'RETURN'
    TYPE_KITCHEN_ISSUE = 'KITCHEN_ISSUE'
    TYPE_SPOILAGE = 'SPOILAGE'
    TYPE_RECIPE = 'RECIPE'

    MOVEMENT_TYPES = [
        (TYPE_IN, 'Stock In'),
        (TYPE_OUT, 'Stock Out'),
        (TYPE_DEFECT, 'Defect'),
        (TYPE_WASTE, 'Waste'),
        (TYPE_ADJUST, 'Adjustment'),
        (TYPE_RETURN, 'Returned to Vendor'),
        (TYPE_KITCHEN_ISSUE, 'Kitchen Issue'),
        (TYPE_SPOILAGE, 'Spoilage'),
        (TYPE_RECIPE, 'Recipe Consumption'),
    ]

    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='movements')
    movement_type = models.CharField(max_length=20, choices=MOVEMENT_TYPES)
    quantity = models.DecimalField(max_digits=12, decimal_places=2)
    unit_cost = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True,
        help_text='Actual purchase cost per unit for this receipt (defaults to product unit_cost)',
    )
    reason = models.TextField()
    reference_no = models.CharField(max_length=100, blank=True)
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='stock_movements',
    )
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f'{self.movement_type} {self.quantity} — {self.product.name}'

    def save(self, *args, **kwargs):
        if self.pk is not None:
            raise ValidationError('Stock movement records cannot be modified.')

        quantity = Decimal(str(self.quantity))
        if quantity < 0:
            raise ValidationError('Quantity must be zero or greater.')

        with transaction.atomic():
            product = Product.objects.select_for_update().get(pk=self.product_id)

            if self.movement_type == self.TYPE_IN:
                if quantity == 0:
                    raise ValidationError('IN movement quantity must be greater than zero.')
                product.current_stock += quantity
            elif self.movement_type in (
                self.TYPE_OUT,
                self.TYPE_DEFECT,
                self.TYPE_WASTE,
                self.TYPE_RETURN,
                self.TYPE_KITCHEN_ISSUE,
                self.TYPE_SPOILAGE,
                self.TYPE_RECIPE,
            ):
                if quantity == 0:
                    raise ValidationError(f'{self.movement_type} movement quantity must be greater than zero.')
                if product.current_stock < quantity:
                    raise ValidationError(
                        f'Insufficient stock for {self.product.name}. '
                        f'Available: {product.current_stock}, requested: {quantity}.'
                    )
                product.current_stock -= quantity
            elif self.movement_type == self.TYPE_ADJUST:
                if quantity < 0:
                    raise ValidationError('ADJUST quantity cannot be negative.')
                product.current_stock = quantity
            else:
                raise ValidationError('Invalid movement type.')

            product.save(update_fields=['current_stock'])
            super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError('Stock movement records cannot be deleted.')
