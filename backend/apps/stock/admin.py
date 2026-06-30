from django.contrib import admin

from .models import StockMovement


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = [
        'product',
        'movement_type',
        'quantity',
        'performed_by',
        'reference_no',
        'timestamp',
    ]
    list_filter = ['movement_type', 'timestamp']
    search_fields = ['product__name', 'product__sku', 'reference_no', 'reason']
    readonly_fields = [
        'product',
        'movement_type',
        'quantity',
        'reason',
        'reference_no',
        'performed_by',
        'timestamp',
    ]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
