from django.contrib import admin

from .models import DailySummary, EarningsRecord, StockExpense


@admin.register(EarningsRecord)
class EarningsRecordAdmin(admin.ModelAdmin):
    list_display = ['id', 'table_number', 'waiter', 'total_earned', 'payment_method', 'date']
    list_filter = ['date', 'payment_method']


@admin.register(StockExpense)
class StockExpenseAdmin(admin.ModelAdmin):
    list_display = ['id', 'product', 'quantity', 'total_cost', 'purchased_by', 'date']


@admin.register(DailySummary)
class DailySummaryAdmin(admin.ModelAdmin):
    list_display = ['date', 'total_orders', 'total_revenue', 'total_stock_cost', 'gross_profit']
