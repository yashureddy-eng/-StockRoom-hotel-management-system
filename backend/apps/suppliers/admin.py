from django.contrib import admin

from .models import PurchaseOrder, Supplier


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ['name', 'contact_person', 'email', 'phone', 'created_at']
    search_fields = ['name', 'contact_person', 'email']


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'supplier',
        'product',
        'quantity_ordered',
        'quantity_received',
        'status',
        'ordered_at',
    ]
    list_filter = ['status', 'ordered_at']
    search_fields = ['supplier__name', 'product__name']
    readonly_fields = ['quantity_received', 'status', 'ordered_at']
