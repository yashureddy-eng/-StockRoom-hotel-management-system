from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction

from products.models import Product
from stock.models import StockMovement


class Supplier(models.Model):
    name = models.CharField(max_length=200)
    contact_person = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class PurchaseOrder(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_PARTIAL = 'partial'
    STATUS_COMPLETED = 'completed'

    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_PARTIAL, 'Partial'),
        (STATUS_COMPLETED, 'Completed'),
    ]

    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name='purchase_orders')
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='purchase_orders')
    quantity_ordered = models.DecimalField(max_digits=12, decimal_places=2)
    quantity_received = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    unit_cost = models.DecimalField(
        max_digits=12, decimal_places=2, default=0,
        help_text='Agreed purchase price per unit for this PO',
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    ordered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-ordered_at']

    def __str__(self):
        return f'PO-{self.pk:06d} — {self.product.name}'

    @property
    def po_number(self):
        return f'PO-{self.pk:06d}'

    @property
    def quantity_remaining(self):
        return Decimal(str(self.quantity_ordered)) - Decimal(str(self.quantity_received))

    def receive_stock(self, quantity, performed_by):
        quantity = Decimal(str(quantity))
        if quantity <= 0:
            raise ValidationError('Receive quantity must be greater than zero.')
        if self.status == self.STATUS_COMPLETED:
            raise ValidationError('Purchase order is already completed.')

        with transaction.atomic():
            po = PurchaseOrder.objects.select_for_update().get(pk=self.pk)
            remaining = po.quantity_remaining

            if quantity > remaining:
                raise ValidationError(
                    f'Cannot receive {quantity}. Only {remaining} remaining on this order.'
                )

            po.quantity_received = Decimal(str(po.quantity_received)) + quantity
            if po.quantity_received >= po.quantity_ordered:
                po.status = self.STATUS_COMPLETED
            else:
                po.status = self.STATUS_PARTIAL
            po.save(update_fields=['quantity_received', 'status'])

            StockMovement.objects.create(
                product=po.product,
                movement_type=StockMovement.TYPE_IN,
                quantity=quantity,
                unit_cost=po.unit_cost or po.product.effective_unit_cost(),
                reason=f'Purchase order receipt from {po.supplier.name}',
                reference_no=po.po_number,
                performed_by=performed_by,
            )
            return po
