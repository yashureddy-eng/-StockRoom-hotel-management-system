from django.contrib import admin

from .models import Category, Product


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'created_at']
    search_fields = ['name']


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'sku', 'category', 'unit', 'current_stock', 'min_stock_level', 'price']
    list_filter = ['category', 'unit']
    search_fields = ['name', 'sku']
    readonly_fields = ['sku', 'current_stock', 'created_at']
