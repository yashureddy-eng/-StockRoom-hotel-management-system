"""
Seed restaurant tables and menu items. Run after migrations:
  python seed_hotel_menu.py
"""
import os
import sys
import django

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'apps'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'stockroom.settings')
django.setup()

from decimal import Decimal

from products.models import Product
from orders.models import MenuItem, MenuItemIngredient, Recipe, RecipeLine, RestaurantTable


ALIASES = {
    'Chicken': 'Chicken (Whole)',
    'Fish': 'Fish (Rohu)',
    'Dal': 'Dal (Toor)',
    'Rice': 'Rice (Basmati)',
    'Tea': 'Tea Powder',
    'Coffee': 'Coffee Powder',
    'Mango': 'Lemon',
    'Vegetables': 'Potato',
}


def get_product(name):
    lookup = ALIASES.get(name, name)
    p = Product.objects.filter(name__icontains=lookup).first()
    if not p:
        p = Product.objects.filter(name__icontains=name).first()
    if not p:
        raise ValueError(f'Product not found: {name}')
    return p


MENU = [
    ('Veg Soup', 'veg_starter', 80, True, 'mild', 10, ['Onion', 'Tomato']),
    ('Paneer Tikka', 'veg_starter', 160, True, 'spicy', 20, ['Paneer']),
    ('Veg Spring Roll', 'veg_starter', 120, True, 'medium', 15, ['Potato']),
    ('Chicken Soup', 'nonveg_starter', 120, False, 'mild', 15, ['Chicken']),
    ('Chicken Tikka', 'nonveg_starter', 220, False, 'spicy', 25, ['Chicken']),
    ('Fish Fry', 'nonveg_starter', 200, False, 'medium', 20, ['Fish']),
    ('Dal Tadka', 'veg_main', 120, True, 'medium', 20, ['Dal', 'Onion']),
    ('Paneer Butter Masala', 'veg_main', 180, True, 'medium', 20, ['Paneer', 'Tomato']),
    ('Veg Biryani', 'veg_main', 160, True, 'medium', 30, ['Rice', 'Potato']),
    ('Mix Veg Curry', 'veg_main', 140, True, 'medium', 20, ['Potato']),
    ('Chicken Curry', 'nonveg_main', 180, False, 'medium', 25, ['Chicken', 'Onion']),
    ('Chicken Biryani', 'nonveg_main', 220, False, 'medium', 35, ['Chicken', 'Rice']),
    ('Mutton Curry', 'nonveg_main', 280, False, 'spicy', 40, ['Mutton', 'Onion']),
    ('Egg Curry', 'nonveg_main', 140, False, 'medium', 20, ['Eggs', 'Onion']),
    ('Fish Curry', 'nonveg_main', 200, False, 'spicy', 25, ['Fish', 'Onion']),
    ('Prawn Masala', 'nonveg_main', 280, False, 'spicy', 25, ['Prawns', 'Onion']),
    ('Steamed Rice', 'veg_rice', 60, True, 'mild', 10, ['Rice']),
    ('Roti', 'veg_rice', 15, True, 'mild', 5, ['Wheat Flour']),
    ('Butter Naan', 'veg_rice', 30, True, 'mild', 8, ['Wheat Flour', 'Butter']),
    ('Fried Rice', 'nonveg_rice', 120, False, 'medium', 15, ['Rice', 'Eggs']),
    ('Gulab Jamun', 'veg_dessert', 80, True, 'mild', 5, ['Sugar', 'Milk']),
    ('Ice Cream', 'veg_dessert', 100, True, 'mild', 2, ['Milk']),
    ('Masala Chai', 'hot_drinks', 30, True, 'mild', 5, ['Tea', 'Milk']),
    ('Filter Coffee', 'hot_drinks', 40, True, 'mild', 5, ['Coffee', 'Milk']),
    ('Pepsi', 'cold_drinks', 50, True, 'mild', 2, ['Cold Drink Pepsi']),
    ('Water Bottle', 'cold_drinks', 25, True, 'mild', 1, ['Mineral Water']),
    ('Mango Juice', 'juices', 80, True, 'mild', 3, ['Mango']),
    ('Chicken Dum Biryani', 'todays_special', 250, False, 'spicy', 45, ['Chicken', 'Rice']),
    ('Kids Pasta', 'kids_menu', 120, True, 'mild', 15, ['Wheat Flour', 'Butter']),
    ('Kids Nuggets', 'kids_menu', 150, False, 'mild', 20, ['Chicken']),
]


def main():
    for n, seats in [(1, 4), (2, 2), (3, 6), (4, 4), (5, 8), (6, 2), (7, 4), (8, 6)]:
        RestaurantTable.objects.get_or_create(number=n, defaults={'seats': seats})

    for name, cat, price, is_veg, spice, prep, ingredients in MENU:
        item, _ = MenuItem.objects.update_or_create(
            name=name,
            defaults={
                'category': cat,
                'price': Decimal(str(price)),
                'is_veg': is_veg,
                'spice_level': spice,
                'preparation_time': prep,
                'is_todays_special': cat == 'todays_special',
            },
        )
        MenuItemIngredient.objects.filter(menu_item=item).delete()
        recipe, _ = Recipe.objects.get_or_create(menu_item=item)
        recipe.lines.all().delete()
        for ing_name in ingredients:
            product = get_product(ing_name)
            MenuItemIngredient.objects.create(menu_item=item, product=product, quantity_used=1)
            RecipeLine.objects.create(
                recipe=recipe,
                product=product,
                ingredient_name=product.name,
                quantity=1,
                unit=product.unit,
            )

    print(f'Seeded {RestaurantTable.objects.count()} tables, {MenuItem.objects.count()} menu items.')


if __name__ == '__main__':
    main()
