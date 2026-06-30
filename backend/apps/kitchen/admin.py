from django.contrib import admin

from .models import KitchenOrder, KitchenOrderItem


class KitchenOrderItemInline(admin.TabularInline):
    model = KitchenOrderItem
    extra = 0


@admin.register(KitchenOrder)
class KitchenOrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'ordered_by', 'status', 'approved_by', 'created_at']
    list_filter = ['status', 'created_at']
    inlines = [KitchenOrderItemInline]
    readonly_fields = ['created_at', 'updated_at']


@admin.register(KitchenOrderItem)
class KitchenOrderItemAdmin(admin.ModelAdmin):
    list_display = ['kitchen_order', 'product', 'quantity_requested', 'quantity_approved']
