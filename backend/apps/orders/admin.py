from django.contrib import admin

from .models import Bill, BillSplit, CustomerOrder, CustomerReview, MenuItem, MenuItemIngredient, OrderItem, Recipe, RecipeLine, RestaurantTable


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


class MenuItemIngredientInline(admin.TabularInline):
    model = MenuItemIngredient
    extra = 1


class RecipeLineInline(admin.TabularInline):
    model = RecipeLine
    extra = 1


@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):
    list_display = ['menu_item', 'updated_at']
    inlines = [RecipeLineInline]
    search_fields = ['menu_item__name']


@admin.register(RestaurantTable)
class RestaurantTableAdmin(admin.ModelAdmin):
    list_display = ['number', 'seats', 'status']


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'price', 'is_veg', 'is_active', 'unavailable_today']
    list_filter = ['category', 'is_veg', 'is_active']
    inlines = [MenuItemIngredientInline]


@admin.register(CustomerOrder)
class CustomerOrderAdmin(admin.ModelAdmin):
    list_display = ['order_no', 'table_number', 'waiter', 'status', 'created_at']
    inlines = [OrderItemInline]


@admin.register(Bill)
class BillAdmin(admin.ModelAdmin):
    list_display = ['bill_no', 'order', 'total_amount', 'status', 'payment_method', 'paid_at']


@admin.register(BillSplit)
class BillSplitAdmin(admin.ModelAdmin):
    list_display = ['bill', 'label', 'total_amount', 'created_at']


@admin.register(CustomerReview)
class CustomerReviewAdmin(admin.ModelAdmin):
    list_display = ['customer_order', 'rating', 'emoji_reaction', 'created_at']
