from decimal import Decimal

from django.conf import settings
from django.db import models


class EarningsRecord(models.Model):
    PAYMENT_CASH = 'cash'
    PAYMENT_CARD = 'card'
    PAYMENT_UPI = 'upi'

    PAYMENT_METHODS = [
        (PAYMENT_CASH, 'Cash'),
        (PAYMENT_CARD, 'Card'),
        (PAYMENT_UPI, 'UPI'),
    ]

    bill = models.OneToOneField(
        'orders.Bill',
        on_delete=models.PROTECT,
        related_name='earnings_record',
    )
    order = models.ForeignKey(
        'orders.CustomerOrder',
        on_delete=models.PROTECT,
        related_name='earnings_records',
    )
    table_number = models.IntegerField()
    waiter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='earnings_records',
    )
    subtotal = models.DecimalField(max_digits=12, decimal_places=2)
    tax_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_earned = models.DecimalField(max_digits=12, decimal_places=2)
    payment_method = models.CharField(max_length=10, choices=PAYMENT_METHODS)
    earned_at = models.DateTimeField(auto_now_add=True)
    date = models.DateField(auto_now_add=True)

    class Meta:
        ordering = ['-earned_at']

    def __str__(self):
        return f'Earnings #{self.pk} — ₹{self.total_earned}'


class StockExpense(models.Model):
    stock_movement = models.OneToOneField(
        'stock.StockMovement',
        on_delete=models.PROTECT,
        related_name='stock_expense',
    )
    product = models.ForeignKey(
        'products.Product',
        on_delete=models.PROTECT,
        related_name='stock_expenses',
    )
    quantity = models.DecimalField(max_digits=12, decimal_places=2)
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2)
    total_cost = models.DecimalField(max_digits=12, decimal_places=2)
    purchased_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='stock_expenses',
    )
    purchased_at = models.DateTimeField(auto_now_add=True)
    date = models.DateField(auto_now_add=True)

    class Meta:
        ordering = ['-purchased_at']

    def __str__(self):
        return f'Stock expense #{self.pk} — ₹{self.total_cost}'


class DailySummary(models.Model):
    date = models.DateField(unique=True)
    total_orders = models.IntegerField(default=0)
    total_revenue = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    total_stock_cost = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    gross_profit = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    total_customers = models.IntegerField(default=0)
    avg_order_value = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    cash_collection = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    card_collection = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    upi_collection = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date']
        verbose_name_plural = 'daily summaries'

    def recalculate_profit(self):
        self.gross_profit = Decimal(str(self.total_revenue)) - Decimal(str(self.total_stock_cost))
        if self.total_orders > 0:
            self.avg_order_value = Decimal(str(self.total_revenue)) / self.total_orders
        else:
            self.avg_order_value = Decimal('0')

    def __str__(self):
        return f'DailySummary {self.date}'
