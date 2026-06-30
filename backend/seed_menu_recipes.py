#!/usr/bin/env python
"""
Seed script to populate Menu Items and Recipes
Creates 30+ menu items across 12 categories with linked recipes and ingredients
"""

import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'stockroom.settings')
django.setup()

from decimal import Decimal
from orders.models import MenuItem, Recipe, RecipeLine
from products.models import Product

def create_menu_items_and_recipes():
    """Create menu items with recipes and ingredient mappings"""
    
    # Get available products or create dummy ones if needed
    products = {
        'paneer': Product.objects.filter(name__icontains='paneer').first(),
        'chicken': Product.objects.filter(name__icontains='chicken').first(),
        'mutton': Product.objects.filter(name__icontains='mutton').first(),
        'fish': Product.objects.filter(name__icontains='fish').first(),
        'butter': Product.objects.filter(name__icontains='butter').first(),
        'cream': Product.objects.filter(name__icontains='cream').first(),
        'yogurt': Product.objects.filter(name__icontains='yogurt').first(),
        'oil': Product.objects.filter(name__icontains='oil').first(),
        'ghee': Product.objects.filter(name__icontains='ghee').first(),
        'rice': Product.objects.filter(name__icontains='rice').first(),
        'flour': Product.objects.filter(name__icontains='flour').first(),
        'tomato': Product.objects.filter(name__icontains='tomato').first(),
        'onion': Product.objects.filter(name__icontains='onion').first(),
        'garlic': Product.objects.filter(name__icontains='garlic').first(),
        'ginger': Product.objects.filter(name__icontains='ginger').first(),
        'spice': Product.objects.filter(name__icontains='spice').first(),
        'chili': Product.objects.filter(name__icontains='chili').first(),
        'turmeric': Product.objects.filter(name__icontains='turmeric').first(),
        'cumin': Product.objects.filter(name__icontains='cumin').first(),
        'milk': Product.objects.filter(name__icontains='milk').first(),
        'egg': Product.objects.filter(name__icontains='egg').first(),
        'lemon': Product.objects.filter(name__icontains='lemon').first(),
        'green_chili': Product.objects.filter(name__icontains='green chili').first(),
        'coriander': Product.objects.filter(name__icontains='coriander').first(),
        'mint': Product.objects.filter(name__icontains='mint').first(),
        'bread': Product.objects.filter(name__icontains='bread').first(),
        'naan': Product.objects.filter(name__icontains='naan').first(),
        'sugar': Product.objects.filter(name__icontains='sugar').first(),
        'salt': Product.objects.filter(name__icontains='salt').first(),
        'pepper': Product.objects.filter(name__icontains='pepper').first(),
    }
    
    # Filter out None values and get first available product as fallback
    available_products = [p for p in products.values() if p]
    
    if not available_products:
        print("❌ No products found! Please seed products first.")
        return
    
    # Default product for ingredients not found
    default_product = available_products[0]
    
    menu_data = [
        # VEG STARTERS
        {
            'name': 'Paneer Tikka',
            'category': 'veg_starter',
            'price': 280,
            'is_veg': True,
            'spice_level': 'medium',
            'preparation_time': 20,
            'notes': 'Paneer marinated in yogurt and spices, grilled to perfection',
            'ingredients': [
                ('Paneer', Decimal('250'), 'gm'),
                ('Yogurt', Decimal('100'), 'ml'),
                ('Oil', Decimal('30'), 'ml'),
                ('Spice Mix', Decimal('20'), 'gm'),
                ('Lemon', Decimal('1'), 'pcs'),
            ]
        },
        {
            'name': 'Hara Bhara Kebab',
            'category': 'veg_starter',
            'price': 220,
            'is_veg': True,
            'spice_level': 'mild',
            'preparation_time': 18,
            'notes': 'Green vegetable kebabs with aromatic spices',
            'ingredients': [
                ('Green Chili', Decimal('50'), 'gm'),
                ('Coriander', Decimal('30'), 'gm'),
                ('Mint', Decimal('20'), 'gm'),
                ('Oil', Decimal('25'), 'ml'),
                ('Salt', Decimal('5'), 'gm'),
            ]
        },
        {
            'name': 'Aloo Tikki',
            'category': 'veg_starter',
            'price': 150,
            'is_veg': True,
            'spice_level': 'mild',
            'preparation_time': 15,
            'notes': 'Crispy potato and pea patties served with chutney',
            'ingredients': [
                ('Potato', Decimal('500'), 'gm'),
                ('Onion', Decimal('100'), 'gm'),
                ('Oil', Decimal('20'), 'ml'),
                ('Salt', Decimal('5'), 'gm'),
                ('Cumin', Decimal('3'), 'gm'),
            ]
        },
        {
            'name': 'Vegetable Pakora',
            'category': 'veg_starter',
            'price': 180,
            'is_veg': True,
            'spice_level': 'mild',
            'preparation_time': 12,
            'notes': 'Mixed vegetables dipped in spiced gram flour batter and fried',
            'ingredients': [
                ('Flour', Decimal('200'), 'gm'),
                ('Onion', Decimal('150'), 'gm'),
                ('Oil', Decimal('40'), 'ml'),
                ('Turmeric', Decimal('2'), 'gm'),
                ('Salt', Decimal('5'), 'gm'),
            ]
        },
        
        # VEG MAIN COURSES
        {
            'name': 'Paneer Butter Masala',
            'category': 'veg_main',
            'price': 320,
            'is_veg': True,
            'spice_level': 'medium',
            'preparation_time': 25,
            'notes': 'Soft paneer cubes in creamy tomato gravy',
            'ingredients': [
                ('Paneer', Decimal('400'), 'gm'),
                ('Butter', Decimal('100'), 'gm'),
                ('Cream', Decimal('100'), 'ml'),
                ('Tomato', Decimal('400'), 'gm'),
                ('Oil', Decimal('30'), 'ml'),
                ('Spice Mix', Decimal('25'), 'gm'),
            ]
        },
        {
            'name': 'Chana Masala',
            'category': 'veg_main',
            'price': 220,
            'is_veg': True,
            'spice_level': 'medium',
            'preparation_time': 20,
            'notes': 'Chickpeas cooked in aromatic tomato-based gravy',
            'ingredients': [
                ('Chickpeas', Decimal('300'), 'gm'),
                ('Tomato', Decimal('300'), 'gm'),
                ('Onion', Decimal('200'), 'gm'),
                ('Oil', Decimal('25'), 'ml'),
                ('Spice Mix', Decimal('20'), 'gm'),
            ]
        },
        {
            'name': 'Dal Makhani',
            'category': 'veg_main',
            'price': 280,
            'is_veg': True,
            'spice_level': 'mild',
            'preparation_time': 30,
            'notes': 'Creamy lentil curry slow-cooked with butter and cream',
            'ingredients': [
                ('Lentils', Decimal('250'), 'gm'),
                ('Butter', Decimal('80'), 'gm'),
                ('Cream', Decimal('80'), 'ml'),
                ('Tomato', Decimal('200'), 'gm'),
                ('Oil', Decimal('20'), 'ml'),
            ]
        },
        {
            'name': 'Baingan Bharta',
            'category': 'veg_main',
            'price': 200,
            'is_veg': True,
            'spice_level': 'medium',
            'preparation_time': 22,
            'notes': 'Mashed roasted eggplant cooked with tomatoes and spices',
            'ingredients': [
                ('Eggplant', Decimal('400'), 'gm'),
                ('Tomato', Decimal('250'), 'gm'),
                ('Onion', Decimal('150'), 'gm'),
                ('Oil', Decimal('25'), 'ml'),
                ('Spice Mix', Decimal('15'), 'gm'),
            ]
        },
        
        # VEG RICE & BREAD
        {
            'name': 'Veg Biryani',
            'category': 'veg_rice',
            'price': 250,
            'is_veg': True,
            'spice_level': 'medium',
            'preparation_time': 35,
            'notes': 'Aromatic basmati rice cooked with vegetables and spices',
            'ingredients': [
                ('Rice', Decimal('400'), 'gm'),
                ('Vegetables', Decimal('300'), 'gm'),
                ('Onion', Decimal('200'), 'gm'),
                ('Oil', Decimal('30'), 'ml'),
                ('Spice Mix', Decimal('25'), 'gm'),
            ]
        },
        {
            'name': 'Garlic Naan',
            'category': 'veg_rice',
            'price': 80,
            'is_veg': True,
            'spice_level': 'mild',
            'preparation_time': 10,
            'notes': 'Soft naan bread topped with garlic and butter',
            'ingredients': [
                ('Flour', Decimal('250'), 'gm'),
                ('Yogurt', Decimal('100'), 'ml'),
                ('Garlic', Decimal('20'), 'gm'),
                ('Butter', Decimal('30'), 'gm'),
                ('Salt', Decimal('5'), 'gm'),
            ]
        },
        {
            'name': 'Jeera Rice',
            'category': 'veg_rice',
            'price': 120,
            'is_veg': True,
            'spice_level': 'mild',
            'preparation_time': 18,
            'notes': 'Fragrant basmati rice tempered with cumin seeds',
            'ingredients': [
                ('Rice', Decimal('200'), 'gm'),
                ('Cumin', Decimal('5'), 'gm'),
                ('Oil', Decimal('20'), 'ml'),
                ('Salt', Decimal('3'), 'gm'),
                ('Ghee', Decimal('10'), 'ml'),
            ]
        },
        
        # VEG DESSERTS
        {
            'name': 'Gulab Jamun',
            'category': 'veg_dessert',
            'price': 120,
            'is_veg': True,
            'spice_level': 'mild',
            'preparation_time': 25,
            'notes': 'Soft milk solid dumplings soaked in sugar syrup',
            'ingredients': [
                ('Milk Powder', Decimal('200'), 'gm'),
                ('Sugar', Decimal('150'), 'gm'),
                ('Oil', Decimal('40'), 'ml'),
                ('Cardamom', Decimal('5'), 'gm'),
            ]
        },
        {
            'name': 'Kheer',
            'category': 'veg_dessert',
            'price': 100,
            'is_veg': True,
            'spice_level': 'mild',
            'preparation_time': 20,
            'notes': 'Rice pudding cooked with milk and dry fruits',
            'ingredients': [
                ('Rice', Decimal('100'), 'gm'),
                ('Milk', Decimal('500'), 'ml'),
                ('Sugar', Decimal('100'), 'gm'),
                ('Dry Fruits', Decimal('50'), 'gm'),
                ('Cardamom', Decimal('3'), 'gm'),
            ]
        },
        
        # NON-VEG STARTERS
        {
            'name': 'Chicken Tikka',
            'category': 'nonveg_starter',
            'price': 320,
            'is_veg': False,
            'spice_level': 'medium',
            'preparation_time': 22,
            'notes': 'Tender chicken pieces marinated and grilled',
            'ingredients': [
                ('Chicken', Decimal('400'), 'gm'),
                ('Yogurt', Decimal('100'), 'ml'),
                ('Oil', Decimal('30'), 'ml'),
                ('Spice Mix', Decimal('20'), 'gm'),
                ('Lemon', Decimal('1'), 'pcs'),
            ]
        },
        {
            'name': 'Tandoori Chicken',
            'category': 'nonveg_starter',
            'price': 350,
            'is_veg': False,
            'spice_level': 'spicy',
            'preparation_time': 30,
            'notes': 'Whole chicken marinated in yogurt and spices, roasted',
            'ingredients': [
                ('Chicken', Decimal('800'), 'gm'),
                ('Yogurt', Decimal('200'), 'ml'),
                ('Oil', Decimal('40'), 'ml'),
                ('Spice Mix', Decimal('30'), 'gm'),
                ('Lemon', Decimal('2'), 'pcs'),
            ]
        },
        {
            'name': 'Mutton Seekh Kebab',
            'category': 'nonveg_starter',
            'price': 380,
            'is_veg': False,
            'spice_level': 'spicy',
            'preparation_time': 25,
            'notes': 'Minced mutton shaped on skewers and grilled',
            'ingredients': [
                ('Mutton', Decimal('400'), 'gm'),
                ('Onion', Decimal('150'), 'gm'),
                ('Oil', Decimal('30'), 'ml'),
                ('Spice Mix', Decimal('25'), 'gm'),
                ('Lemon', Decimal('1'), 'pcs'),
            ]
        },
        {
            'name': 'Fish Fry',
            'category': 'nonveg_starter',
            'price': 320,
            'is_veg': False,
            'spice_level': 'medium',
            'preparation_time': 20,
            'notes': 'Crispy fried fish pieces with aromatic spices',
            'ingredients': [
                ('Fish', Decimal('350'), 'gm'),
                ('Oil', Decimal('40'), 'ml'),
                ('Flour', Decimal('100'), 'gm'),
                ('Spice Mix', Decimal('15'), 'gm'),
                ('Salt', Decimal('5'), 'gm'),
            ]
        },
        
        # NON-VEG MAIN COURSES
        {
            'name': 'Butter Chicken',
            'category': 'nonveg_main',
            'price': 380,
            'is_veg': False,
            'spice_level': 'medium',
            'preparation_time': 25,
            'notes': 'Tender chicken in creamy tomato gravy with butter',
            'ingredients': [
                ('Chicken', Decimal('500'), 'gm'),
                ('Butter', Decimal('100'), 'gm'),
                ('Cream', Decimal('100'), 'ml'),
                ('Tomato', Decimal('400'), 'gm'),
                ('Oil', Decimal('30'), 'ml'),
            ]
        },
        {
            'name': 'Lamb Rogan Josh',
            'category': 'nonveg_main',
            'price': 420,
            'is_veg': False,
            'spice_level': 'medium',
            'preparation_time': 40,
            'notes': 'Tender lamb cooked in aromatic yogurt-based gravy',
            'ingredients': [
                ('Mutton', Decimal('600'), 'gm'),
                ('Yogurt', Decimal('150'), 'ml'),
                ('Tomato', Decimal('300'), 'gm'),
                ('Oil', Decimal('40'), 'ml'),
                ('Spice Mix', Decimal('30'), 'gm'),
            ]
        },
        {
            'name': 'Chikhalwali Masala',
            'category': 'nonveg_main',
            'price': 380,
            'is_veg': False,
            'spice_level': 'spicy',
            'preparation_time': 30,
            'notes': 'Spiced chicken in a thick brown gravy',
            'ingredients': [
                ('Chicken', Decimal('500'), 'gm'),
                ('Onion', Decimal('300'), 'gm'),
                ('Tomato', Decimal('300'), 'gm'),
                ('Oil', Decimal('40'), 'ml'),
                ('Spice Mix', Decimal('35'), 'gm'),
            ]
        },
        {
            'name': 'Fish Curry',
            'category': 'nonveg_main',
            'price': 350,
            'is_veg': False,
            'spice_level': 'medium',
            'preparation_time': 25,
            'notes': 'Fish in coconut-based curry with traditional spices',
            'ingredients': [
                ('Fish', Decimal('400'), 'gm'),
                ('Coconut', Decimal('100'), 'gm'),
                ('Tomato', Decimal('250'), 'gm'),
                ('Oil', Decimal('30'), 'ml'),
                ('Spice Mix', Decimal('20'), 'gm'),
            ]
        },
        
        # NON-VEG RICE & BREAD
        {
            'name': 'Chicken Biryani',
            'category': 'nonveg_rice',
            'price': 300,
            'is_veg': False,
            'spice_level': 'medium',
            'preparation_time': 40,
            'notes': 'Fragrant basmati rice layered with chicken',
            'ingredients': [
                ('Rice', Decimal('400'), 'gm'),
                ('Chicken', Decimal('300'), 'gm'),
                ('Onion', Decimal('200'), 'gm'),
                ('Oil', Decimal('40'), 'ml'),
                ('Spice Mix', Decimal('30'), 'gm'),
            ]
        },
        {
            'name': 'Butter Naan',
            'category': 'nonveg_rice',
            'price': 100,
            'is_veg': False,
            'spice_level': 'mild',
            'preparation_time': 10,
            'notes': 'Soft naan bread brushed with butter',
            'ingredients': [
                ('Flour', Decimal('250'), 'gm'),
                ('Yogurt', Decimal('100'), 'ml'),
                ('Butter', Decimal('50'), 'gm'),
                ('Salt', Decimal('5'), 'gm'),
            ]
        },
        {
            'name': 'Pav Bhaji',
            'category': 'nonveg_rice',
            'price': 150,
            'is_veg': False,
            'spice_level': 'medium',
            'preparation_time': 15,
            'notes': 'Spiced vegetable curry served with buttered bread',
            'ingredients': [
                ('Bread', Decimal('200'), 'gm'),
                ('Vegetables', Decimal('300'), 'gm'),
                ('Butter', Decimal('50'), 'gm'),
                ('Oil', Decimal('20'), 'ml'),
                ('Spice Mix', Decimal('25'), 'gm'),
            ]
        },
        
        # HOT DRINKS
        {
            'name': 'Tea',
            'category': 'hot_drinks',
            'price': 50,
            'is_veg': True,
            'spice_level': 'mild',
            'preparation_time': 5,
            'notes': 'Hot Indian tea with milk and sugar',
            'ingredients': [
                ('Tea Leaves', Decimal('5'), 'gm'),
                ('Milk', Decimal('100'), 'ml'),
                ('Sugar', Decimal('10'), 'gm'),
                ('Water', Decimal('150'), 'ml'),
            ]
        },
        {
            'name': 'Coffee',
            'category': 'hot_drinks',
            'price': 60,
            'is_veg': True,
            'spice_level': 'mild',
            'preparation_time': 5,
            'notes': 'Hot filter coffee with milk',
            'ingredients': [
                ('Coffee Powder', Decimal('10'), 'gm'),
                ('Milk', Decimal('100'), 'ml'),
                ('Sugar', Decimal('10'), 'gm'),
                ('Water', Decimal('150'), 'ml'),
            ]
        },
        {
            'name': 'Hot Chocolate',
            'category': 'hot_drinks',
            'price': 70,
            'is_veg': True,
            'spice_level': 'mild',
            'preparation_time': 5,
            'notes': 'Rich hot chocolate with whipped cream',
            'ingredients': [
                ('Chocolate Powder', Decimal('20'), 'gm'),
                ('Milk', Decimal('150'), 'ml'),
                ('Sugar', Decimal('15'), 'gm'),
                ('Water', Decimal('100'), 'ml'),
            ]
        },
        
        # COLD DRINKS
        {
            'name': 'Cold Coffee',
            'category': 'cold_drinks',
            'price': 80,
            'is_veg': True,
            'spice_level': 'mild',
            'preparation_time': 3,
            'notes': 'Chilled coffee with ice and milk',
            'ingredients': [
                ('Coffee Powder', Decimal('10'), 'gm'),
                ('Milk', Decimal('150'), 'ml'),
                ('Sugar', Decimal('15'), 'gm'),
                ('Ice', Decimal('50'), 'gm'),
            ]
        },
        {
            'name': 'Soft Drink',
            'category': 'cold_drinks',
            'price': 50,
            'is_veg': True,
            'spice_level': 'mild',
            'preparation_time': 1,
            'notes': 'Chilled soft drink with ice',
            'ingredients': [
                ('Soft Drink', Decimal('250'), 'ml'),
                ('Ice', Decimal('50'), 'gm'),
            ]
        },
        {
            'name': 'Lassi',
            'category': 'cold_drinks',
            'price': 70,
            'is_veg': True,
            'spice_level': 'mild',
            'preparation_time': 2,
            'notes': 'Traditional yogurt drink with salt or sugar',
            'ingredients': [
                ('Yogurt', Decimal('200'), 'ml'),
                ('Water', Decimal('100'), 'ml'),
                ('Salt', Decimal('3'), 'gm'),
                ('Ice', Decimal('40'), 'gm'),
            ]
        },
        
        # FRESH JUICES
        {
            'name': 'Orange Juice',
            'category': 'juices',
            'price': 100,
            'is_veg': True,
            'spice_level': 'mild',
            'preparation_time': 3,
            'notes': 'Fresh squeezed orange juice',
            'ingredients': [
                ('Orange', Decimal('300'), 'gm'),
                ('Sugar', Decimal('10'), 'gm'),
                ('Water', Decimal('50'), 'ml'),
            ]
        },
        {
            'name': 'Mango Juice',
            'category': 'juices',
            'price': 120,
            'is_veg': True,
            'spice_level': 'mild',
            'preparation_time': 3,
            'notes': 'Fresh mango juice with pulp',
            'ingredients': [
                ('Mango', Decimal('300'), 'gm'),
                ('Sugar', Decimal('15'), 'gm'),
                ('Water', Decimal('50'), 'ml'),
            ]
        },
        
        # TODAY'S SPECIAL
        {
            'name': "Chef's Special Biryani",
            'category': 'todays_special',
            'price': 350,
            'is_veg': False,
            'spice_level': 'medium',
            'preparation_time': 45,
            'notes': 'Special blend biryani with premium ingredients',
            'ingredients': [
                ('Rice', Decimal('500'), 'gm'),
                ('Chicken', Decimal('400'), 'gm'),
                ('Butter', Decimal('80'), 'gm'),
                ('Onion', Decimal('250'), 'gm'),
                ('Spice Mix', Decimal('40'), 'gm'),
            ]
        },
        {
            'name': 'Seasonal Vegetable Platter',
            'category': 'todays_special',
            'price': 280,
            'is_veg': True,
            'spice_level': 'mild',
            'preparation_time': 30,
            'notes': 'Mix of seasonal fresh vegetables prepared fresh',
            'ingredients': [
                ('Seasonal Vegetables', Decimal('400'), 'gm'),
                ('Oil', Decimal('30'), 'ml'),
                ('Spice Mix', Decimal('25'), 'gm'),
                ('Butter', Decimal('50'), 'gm'),
            ]
        },
        
        # KIDS MENU
        {
            'name': 'Chicken Nuggets',
            'category': 'kids_menu',
            'price': 180,
            'is_veg': False,
            'spice_level': 'mild',
            'preparation_time': 12,
            'notes': 'Crispy chicken nuggets with sauce',
            'ingredients': [
                ('Chicken', Decimal('200'), 'gm'),
                ('Flour', Decimal('100'), 'gm'),
                ('Oil', Decimal('30'), 'ml'),
                ('Salt', Decimal('5'), 'gm'),
            ]
        },
        {
            'name': 'Mac & Cheese',
            'category': 'kids_menu',
            'price': 150,
            'is_veg': True,
            'spice_level': 'mild',
            'preparation_time': 10,
            'notes': 'Creamy pasta with melted cheese',
            'ingredients': [
                ('Pasta', Decimal('150'), 'gm'),
                ('Cheese', Decimal('100'), 'gm'),
                ('Butter', Decimal('30'), 'gm'),
                ('Milk', Decimal('100'), 'ml'),
            ]
        },
    ]
    
    created_count = 0
    recipe_count = 0
    line_count = 0
    
    print("\n" + "="*70)
    print("🍽️  SEEDING MENU ITEMS & RECIPES")
    print("="*70)
    
    for item_data in menu_data:
        # Extract ingredients before removing from dict
        ingredients = item_data.pop('ingredients', [])
        
        # Create or get MenuItem
        menu_item, created = MenuItem.objects.get_or_create(
            name=item_data['name'],
            defaults={
                'category': item_data['category'],
                'price': Decimal(str(item_data['price'])),
                'is_veg': item_data['is_veg'],
                'spice_level': item_data['spice_level'],
                'preparation_time': item_data['preparation_time'],
                'is_active': True,
            }
        )
        
        if created:
            created_count += 1
            print(f"✅ MenuItem: {menu_item.name} ({menu_item.category})")
        
        # Create Recipe
        recipe, recipe_created = Recipe.objects.get_or_create(
            menu_item=menu_item,
            defaults={'notes': item_data.get('notes', '')}
        )
        
        if recipe_created:
            recipe_count += 1
        
        # Create Recipe Lines
        for ingredient_name, quantity, unit in ingredients:
            # Try to find the product, fallback to first available
            product = None
            for key, prod in products.items():
                if prod and key.lower() in ingredient_name.lower():
                    product = prod
                    break
            
            if not product:
                product = default_product
            
            recipe_line, line_created = RecipeLine.objects.get_or_create(
                recipe=recipe,
                product=product,
                defaults={
                    'ingredient_name': ingredient_name,
                    'quantity': quantity,
                    'unit': unit,
                }
            )
            
            if line_created:
                line_count += 1
    
    print("\n" + "="*70)
    print(f"✅ Created {created_count} Menu Items")
    print(f"✅ Created {recipe_count} Recipes")
    print(f"✅ Created {line_count} Recipe Lines (Ingredients)")
    print("="*70 + "\n")
    
    # Verify
    total_items = MenuItem.objects.count()
    total_recipes = Recipe.objects.count()
    total_lines = RecipeLine.objects.count()
    
    print(f"📊 TOTAL COUNT:")
    print(f"   Menu Items: {total_items}")
    print(f"   Recipes: {total_recipes}")
    print(f"   Recipe Lines: {total_lines}")
    print("="*70 + "\n")

if __name__ == '__main__':
    try:
        create_menu_items_and_recipes()
        print("✅✅✅ Menu items and recipes seeded successfully!")
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
