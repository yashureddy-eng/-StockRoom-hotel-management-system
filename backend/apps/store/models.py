from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils import timezone

from products.models import Product


class DeliveryReceipt(models.Model):
    receipt_no = models.CharField(max_length=20, unique=True, blank=True)
    purchase_order = models.ForeignKey(
        'suppliers.PurchaseOrder', null=True, blank=True,
        on_delete=models.SET_NULL, related_name='delivery_receipts',
    )
    purchase_request = models.ForeignKey(
        'store.PurchaseRequest', null=True, blank=True,
        on_delete=models.SET_NULL, related_name='delivery_receipts',
    )
    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='delivery_receipts',
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        creating = self.pk is None
        super().save(*args, **kwargs)
        if creating and not self.receipt_no:
            self.receipt_no = f'DLV-{self.pk:05d}'
            DeliveryReceipt.objects.filter(pk=self.pk).update(receipt_no=self.receipt_no)


class DeliveryReceiptLine(models.Model):
    receipt = models.ForeignKey(DeliveryReceipt, on_delete=models.CASCADE, related_name='lines')
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity_ordered = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    quantity_received = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    quantity_short = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    quantity_damaged = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    notes = models.CharField(max_length=255, blank=True)


class KitchenIssueSlip(models.Model):
    slip_no = models.CharField(max_length=30, unique=True)
    issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='kitchen_issue_slips',
    )
    manual_entry = models.BooleanField(default=False)
    notes = models.TextField(blank=True)
    issued_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-issued_at']


class KitchenIssueLine(models.Model):
    slip = models.ForeignKey(KitchenIssueSlip, on_delete=models.CASCADE, related_name='lines')
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=12, decimal_places=2)


class RecipeConsumptionLog(models.Model):
    SOURCE_POS = 'pos'
    SOURCE_MANUAL = 'manual'
    SOURCE_AUTO = 'auto'
    SOURCE_CHOICES = [
        (SOURCE_POS, 'POS'),
        (SOURCE_MANUAL, 'Manual'),
        (SOURCE_AUTO, 'Automatic'),
    ]

    menu_item = models.ForeignKey('orders.MenuItem', on_delete=models.PROTECT, related_name='consumption_logs')
    quantity_prepared = models.PositiveIntegerField(default=1)
    source = models.CharField(max_length=10, choices=SOURCE_CHOICES)
    order_ref = models.CharField(max_length=50, blank=True)
    logged_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='recipe_consumption_logs',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class PurchaseRequest(models.Model):
    STATUS_DRAFT = 'draft'
    STATUS_PENDING_FB = 'pending_fb'
    STATUS_APPROVED_FB = 'approved_fb'
    STATUS_PENDING_PURCHASE = 'pending_purchase'
    STATUS_CONVERTED = 'converted'
    STATUS_REJECTED = 'rejected'

    STATUS_CHOICES = [
        (STATUS_DRAFT, 'Draft'),
        (STATUS_PENDING_FB, 'Pending F&B Approval'),
        (STATUS_APPROVED_FB, 'Approved by F&B'),
        (STATUS_PENDING_PURCHASE, 'Pending Purchase'),
        (STATUS_CONVERTED, 'Converted to PO'),
        (STATUS_REJECTED, 'Rejected'),
    ]

    request_no = models.CharField(max_length=20, unique=True, blank=True)
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='purchase_requests',
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_DRAFT)
    notes = models.TextField(blank=True)
    fb_reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='fb_reviewed_requests',
    )
    fb_reviewed_at = models.DateTimeField(null=True, blank=True)
    fb_notes = models.TextField(blank=True)
    purchase_reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='purchase_reviewed_requests',
    )
    purchase_reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        creating = self.pk is None
        super().save(*args, **kwargs)
        if creating and not self.request_no:
            self.request_no = f'PR-{self.pk:05d}'
            PurchaseRequest.objects.filter(pk=self.pk).update(request_no=self.request_no)


class PurchaseRequestLine(models.Model):
    request = models.ForeignKey(PurchaseRequest, on_delete=models.CASCADE, related_name='lines')
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity_requested = models.DecimalField(max_digits=12, decimal_places=2)
    quantity_approved = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    notes = models.CharField(max_length=255, blank=True)


class ReconciliationPeriod(models.Model):
    year = models.PositiveIntegerField()
    month = models.PositiveIntegerField()
    generated_at = models.DateTimeField(auto_now_add=True)
    generated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='reconciliation_periods',
    )

    class Meta:
        unique_together = ['year', 'month']
        ordering = ['-year', '-month']


class ReconciliationLine(models.Model):
    period = models.ForeignKey(ReconciliationPeriod, on_delete=models.CASCADE, related_name='lines')
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    theoretical_qty = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    actual_qty = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    variance = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    explanation = models.TextField(blank=True)
    explained_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='reconciliation_explanations',
    )

    class Meta:
        unique_together = ['period', 'product']


class StockAlertNotification(models.Model):
    LEVEL_APPROACHING = 'approaching'
    LEVEL_BREACHED = 'breached'
    LEVEL_CHOICES = [(LEVEL_APPROACHING, 'Approaching'), (LEVEL_BREACHED, 'Breached')]

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='stock_alerts')
    alert_level = models.CharField(max_length=20, choices=LEVEL_CHOICES)
    message = models.TextField()
    notify_roles = models.CharField(max_length=100, default='manager,admin,chef')
    action_required = models.CharField(max_length=255, default='Review and raise purchase request')
    is_acknowledged = models.BooleanField(default=False)
    acknowledged_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='acknowledged_alerts',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
