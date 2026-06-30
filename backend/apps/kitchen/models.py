from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction

from products.models import Product
from stock.models import StockMovement


class KitchenOrder(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_APPROVED = 'approved'
    STATUS_REJECTED = 'rejected'

    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_APPROVED, 'Approved'),
        (STATUS_REJECTED, 'Rejected'),
    ]

    ordered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='kitchen_orders',
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='approved_orders',
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Kitchen Order #{self.pk} ({self.status})'

    def approve(self, performed_by, item_quantities=None):
        if self.status != self.STATUS_PENDING:
            raise ValidationError('Only pending orders can be approved.')

        item_quantities = item_quantities or {}

        with transaction.atomic():
            order = KitchenOrder.objects.select_for_update().get(pk=self.pk)
            if order.status != self.STATUS_PENDING:
                raise ValidationError('Only pending orders can be approved.')

            for item in order.items.select_related('product'):
                qty = item_quantities.get(item.id, item.quantity_approved or item.quantity_requested)
                qty = Decimal(str(qty))
                if qty <= 0:
                    continue

                item.quantity_approved = qty
                item.save(update_fields=['quantity_approved'])

                StockMovement.objects.create(
                    product=item.product,
                    movement_type=StockMovement.TYPE_OUT,
                    quantity=qty,
                    reason=f'Kitchen Order #{order.id}',
                    reference_no=f'KO-{order.id}',
                    performed_by=performed_by,
                )

            order.approved_by = performed_by
            order.status = self.STATUS_APPROVED
            order.save(update_fields=['approved_by', 'status', 'updated_at'])
            return order

    def reject(self, performed_by):
        if self.status != self.STATUS_PENDING:
            raise ValidationError('Only pending orders can be rejected.')

        self.approved_by = performed_by
        self.status = self.STATUS_REJECTED
        self.save(update_fields=['approved_by', 'status', 'updated_at'])
        return self


class KitchenOrderItem(models.Model):
    kitchen_order = models.ForeignKey(
        KitchenOrder,
        on_delete=models.CASCADE,
        related_name='items',
    )
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity_requested = models.DecimalField(max_digits=12, decimal_places=2)
    quantity_approved = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f'{self.product.name} x {self.quantity_requested}'
