from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from stock.models import StockMovement

from .models import DailySummary, EarningsRecord, StockExpense


def _get_or_create_daily_summary(for_date):
    summary, _ = DailySummary.objects.get_or_create(date=for_date)
    return summary


def movement_unit_cost(movement):
    """Resolve purchase cost per unit — movement override, then product catalog cost."""
    if movement.unit_cost is not None and Decimal(str(movement.unit_cost)) > 0:
        return Decimal(str(movement.unit_cost))
    product = movement.product
    return product.effective_unit_cost()


@transaction.atomic
def update_daily_summary_on_earning(earnings: EarningsRecord):
    summary = DailySummary.objects.select_for_update().get_or_create(date=earnings.date)[0]
    summary.total_orders += 1
    summary.total_customers += 1
    summary.total_revenue = Decimal(str(summary.total_revenue)) + Decimal(str(earnings.total_earned))

    if earnings.payment_method == EarningsRecord.PAYMENT_CASH:
        summary.cash_collection = Decimal(str(summary.cash_collection)) + Decimal(str(earnings.total_earned))
    elif earnings.payment_method == EarningsRecord.PAYMENT_CARD:
        summary.card_collection = Decimal(str(summary.card_collection)) + Decimal(str(earnings.total_earned))
    elif earnings.payment_method == EarningsRecord.PAYMENT_UPI:
        summary.upi_collection = Decimal(str(summary.upi_collection)) + Decimal(str(earnings.total_earned))

    summary.recalculate_profit()
    summary.save()
    return summary


@transaction.atomic
def update_daily_summary_on_expense(expense: StockExpense):
    """Record purchase cash outflow as expense — separate from inventory asset value."""
    summary = DailySummary.objects.select_for_update().get_or_create(date=expense.date)[0]
    summary.total_stock_cost = Decimal(str(summary.total_stock_cost)) + Decimal(str(expense.total_cost))
    summary.recalculate_profit()
    summary.save()
    return summary


def create_earnings_from_bill(bill):
    if hasattr(bill, 'earnings_record'):
        return bill.earnings_record

    record = EarningsRecord.objects.create(
        bill=bill,
        order=bill.order,
        table_number=bill.order.table_number,
        waiter=bill.order.waiter,
        subtotal=bill.subtotal,
        tax_amount=bill.tax_amount,
        discount_amount=bill.discount_amount,
        total_earned=bill.total_amount,
        payment_method=bill.payment_method,
    )
    update_daily_summary_on_earning(record)
    return record


def create_stock_expense_from_movement(movement):
    """
    Record purchase cost as a cash expense ONLY for stock-IN receipts.
    Does NOT modify product stock quantity or inventory value — that is handled
    exclusively by StockMovement.save() increasing current_stock.
    """
    if movement.movement_type != StockMovement.TYPE_IN:
        return None
    if hasattr(movement, 'stock_expense'):
        return movement.stock_expense

    quantity = Decimal(str(movement.quantity))
    unit_cost = movement_unit_cost(movement)
    if unit_cost <= 0:
        return None

    total_cost = (quantity * unit_cost).quantize(Decimal('0.01'))

    expense = StockExpense.objects.create(
        stock_movement=movement,
        product=movement.product,
        quantity=quantity,
        unit_cost=unit_cost,
        total_cost=total_cost,
        purchased_by=movement.performed_by,
    )
    update_daily_summary_on_expense(expense)
    return expense
