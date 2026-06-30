import uuid
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase

from accounts.models import UserProfile
from products.models import Category, Product, Ingredient, UnitOfMeasure
from stock.models import Property, StockLedger, StockBalance
from orders.models import (
    CustomerOrder,
    MenuItem,
    Recipe,
    RecipeLine,
    OrderItem,
    RestaurantTable,
)


class OrderItemRecipeConsumptionTests(TestCase):
    def setUp(self):
        self.user_model = get_user_model()
        suffix = uuid.uuid4().hex[:8]
        self.category, _ = Category.objects.get_or_create(name=f'Raw Materials {suffix}')
        self.prop_chef = Property.objects.create(code=f'CHEF{suffix}', name=f'Chef Property {suffix}')
        self.prop_waiter = Property.objects.create(code=f'WAITER{suffix}', name=f'Waiter Property {suffix}')

        self.waiter = self.user_model.objects.create_user(
            username=f'waiter_{suffix}',
            email=f'waiter_{suffix}@example.com',
            password='pass',
        )
        UserProfile.objects.create(user=self.waiter, property=self.prop_waiter)

        self.chef = self.user_model.objects.create_user(
            username=f'chef_{suffix}',
            email=f'chef_{suffix}@example.com',
            password='pass',
        )
        UserProfile.objects.create(user=self.chef, property=self.prop_chef)

        self.unit_kg, _ = UnitOfMeasure.objects.get_or_create(
            name=f'Kilogram {suffix}',
            abbreviation=f'kg{suffix}',
            defaults={'conversion_factor': Decimal('1')},
        )
        self.ingredient = Ingredient.objects.create(
            name=f'Flour {suffix}',
            category=None,
            base_unit=self.unit_kg,
            cost_per_base_unit=Decimal('10.00'),
            par_level=Decimal('100'),
            supplier_name='Supplier',
        )
        self.product = Product.objects.create(
            name='Flour Product',
            sku='SR-000001',
            category=self.category,
            unit=Product.UNIT_KG,
            unit_cost=Decimal('5.00'),
            price=Decimal('10.00'),
        )
        self.menu_item = MenuItem.objects.create(
            name='Bread',
            category=MenuItem.CATEGORY_CHOICES[0][0],
            price=Decimal('100.00'),
            is_veg=True,
            spice_level=MenuItem.SPICE_MILD,
            preparation_time=10,
            calories=200,
            is_todays_special=False,
            image_url='',
            is_active=True,
        )
        self.recipe = Recipe.objects.create(menu_item=self.menu_item)
        self.recipe_line = RecipeLine.objects.create(
            recipe=self.recipe,
            product=self.product,
            ingredient=self.ingredient,
            quantity=Decimal('2.50'),
            unit=Product.UNIT_KG,
        )

        self.table = RestaurantTable.objects.create(number=1)
        self.order = CustomerOrder.objects.create(
            table=self.table,
            table_number=self.table.number,
            waiter=self.waiter,
            accepted_by=self.chef,
            covers=2,
        )

        self.order_item = OrderItem.objects.create(
            order=self.order,
            menu_item=self.menu_item,
            item_name='Bread',
            quantity=1,
            unit_price=Decimal('100.00'),
            line_total=Decimal('100.00'),
        )

        StockLedger.objects.create(
            property=self.prop_chef,
            ingredient=self.ingredient,
            transaction_type=StockLedger.TRANSACTION_RECEIVE,
            quantity_entered=Decimal('10.00'),
            unit_entered=self.unit_kg,
            unit_cost=Decimal('10.00'),
            reference='INITIAL',
            expected_quantity=Decimal('10.00'),
            recorded_by=self.chef,
        )

    def test_consumes_recipe_ingredients_when_item_ready(self):
        self.order_item.is_ready = True
        self.order_item.save(update_fields=['is_ready'])

        consume_entries = StockLedger.objects.filter(
            order_item=self.order_item,
            transaction_type=StockLedger.TRANSACTION_CONSUME,
        )
        self.assertEqual(consume_entries.count(), 1)

        entry = consume_entries.first()
        self.assertEqual(entry.property, self.prop_chef)
        self.assertEqual(entry.ingredient, self.ingredient)
        self.assertEqual(entry.quantity_entered, Decimal('2.50'))
        self.assertEqual(entry.unit_entered, self.unit_kg)
        self.assertEqual(entry.unit_cost, self.ingredient.cost_per_base_unit)
        self.assertEqual(entry.reference, f'ORDER-{self.order.order_no}-{self.order_item.pk}')

        balance = StockBalance.objects.get(property=self.prop_chef, ingredient=self.ingredient)
        self.assertEqual(balance.balance_in_base_unit, Decimal('7.50'))

    def test_recipe_consumption_is_idempotent(self):
        self.order_item.is_ready = True
        self.order_item.save(update_fields=['is_ready'])

        self.order_item.is_prepared = True
        self.order_item.save(update_fields=['is_prepared'])

        consume_entries = StockLedger.objects.filter(
            order_item=self.order_item,
            transaction_type=StockLedger.TRANSACTION_CONSUME,
        )
        self.assertEqual(consume_entries.count(), 1)

    def test_ready_item_without_recipe_does_not_create_ledger_entry(self):
        menu_item_no_recipe = MenuItem.objects.create(
            name='Water',
            category=MenuItem.CATEGORY_CHOICES[0][0],
            price=Decimal('10.00'),
            is_veg=True,
            spice_level=MenuItem.SPICE_MILD,
            preparation_time=1,
            calories=0,
            is_todays_special=False,
            image_url='',
            is_active=True,
        )
        order_item_no_recipe = OrderItem.objects.create(
            order=self.order,
            menu_item=menu_item_no_recipe,
            item_name='Water',
            quantity=1,
            unit_price=Decimal('10.00'),
            line_total=Decimal('10.00'),
        )

        order_item_no_recipe.is_ready = True
        order_item_no_recipe.save(update_fields=['is_ready'])

        self.assertFalse(
            StockLedger.objects.filter(order_item=order_item_no_recipe).exists()
        )
