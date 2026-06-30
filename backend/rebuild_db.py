#!/usr/bin/env python
import os
import sys
import django
from django.db import connection

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'stockroom.settings')
django.setup()

# Drop all tables
print("🗑️  Dropping all tables...")
with connection.cursor() as cursor:
    cursor.execute("SET FOREIGN_KEY_CHECKS=0")
    cursor.execute("SHOW TABLES")
    tables = cursor.fetchall()
    for (table,) in tables:
        cursor.execute(f"DROP TABLE IF EXISTS `{table}`")
        print(f"  Dropped: {table}")
    cursor.execute("SET FOREIGN_KEY_CHECKS=1")
    connection.commit()

print("\n✅ All tables dropped")

# Now run migrations
from django.core.management import call_command

print("\n🔄 Running migrations...")
call_command('migrate', verbosity=2, interactive=False)
print("\n✅ Migrations complete")

# Load seed data
from products.models import Category, Product
from accounts.models import User
from django.contrib.auth import get_user_model

print("\n🌱 Loading seed data...")

cats = [
    "Meat & Seafood",
    "Dairy & Eggs",
    "Vegetables & Fruits",
    "Dry Goods",
    "Spices & Condiments",
    "Beverages",
    "Bakery Items",
    "Cleaning Supplies",
]
for c in cats:
    Category.objects.get_or_create(name=c)
print("✅ Categories added")

meat = Category.objects.get(name="Meat & Seafood")
dairy = Category.objects.get(name="Dairy & Eggs")
veg = Category.objects.get(name="Vegetables & Fruits")
dry = Category.objects.get(name="Dry Goods")
spice = Category.objects.get(name="Spices & Condiments")
bev = Category.objects.get(name="Beverages")
bakery = Category.objects.get(name="Bakery Items")
cleaning = Category.objects.get(name="Cleaning Supplies")

products = [
    ("Chicken (Whole)", meat, "kg", 180, 10, 50),
    ("Mutton", meat, "kg", 450, 5, 20),
    ("Fish (Rohu)", meat, "kg", 200, 5, 15),
    ("Prawns", meat, "kg", 500, 3, 10),
    ("Milk", dairy, "litre", 55, 20, 60),
    ("Butter", dairy, "kg", 450, 2, 5),
    ("Paneer", dairy, "kg", 300, 3, 8),
    ("Curd", dairy, "kg", 80, 5, 15),
    ("Eggs", dairy, "pcs", 90, 10, 30),
    ("Onion", veg, "kg", 40, 10, 40),
    ("Tomato", veg, "kg", 50, 10, 35),
    ("Potato", veg, "kg", 30, 15, 50),
    ("Green Chilli", veg, "kg", 80, 2, 5),
    ("Garlic", veg, "kg", 150, 3, 6),
    ("Ginger", veg, "kg", 120, 2, 5),
    ("Coriander", veg, "kg", 60, 2, 4),
    ("Lemon", veg, "kg", 100, 3, 8),
    ("Rice (Basmati)", dry, "kg", 90, 20, 100),
    ("Wheat Flour", dry, "kg", 45, 10, 50),
    ("Dal (Toor)", dry, "kg", 120, 10, 30),
    ("Sugar", dry, "kg", 45, 5, 25),
    ("Salt", dry, "kg", 20, 5, 20),
    ("Cooking Oil", dry, "litre", 160, 10, 40),
    ("Turmeric Powder", spice, "kg", 200, 1, 3),
    ("Red Chilli Powder", spice, "kg", 250, 1, 3),
    ("Garam Masala", spice, "kg", 400, 1, 2),
    ("Cumin Seeds", spice, "kg", 300, 1, 2),
    ("Mustard Seeds", spice, "kg", 150, 1, 2),
    ("Tea Powder", bev, "kg", 400, 2, 8),
    ("Coffee Powder", bev, "kg", 600, 1, 3),
    ("Mineral Water", bev, "pcs", 20, 48, 120),
    ("Cold Drink Pepsi", bev, "pcs", 40, 24, 60),
    ("Bread Loaf", bakery, "pcs", 45, 10, 20),
    ("Butter Biscuits", bakery, "pcs", 30, 10, 30),
    ("Dish Soap", cleaning, "litre", 120, 5, 15),
    ("Floor Cleaner", cleaning, "litre", 150, 3, 8),
    ("Dustbin Bags", cleaning, "pcs", 80, 5, 10),
]

added = 0
for name, cat, unit, price, min_stock, stock in products:
    p, created = Product.objects.get_or_create(
        name=name,
        defaults={
            "category": cat,
            "unit": unit,
            "price": price,
            "unit_cost": price,
            "min_stock_level": min_stock,
        },
    )
    if created:
        Product.objects.filter(pk=p.pk).update(current_stock=stock)
        if not p.sku:
            Product.objects.filter(pk=p.pk).update(sku=f"SR-{p.pk:06d}")
        added += 1

print(f"✅ Products added: {added}")

# Create admin user
User = get_user_model()
admin_user, created = User.objects.get_or_create(
    username='admin',
    defaults={
        'email': 'admin@stockroom.local',
        'first_name': 'Admin',
        'role': 'admin',
        'is_staff': True,
        'is_superuser': True,
    }
)
if created:
    admin_user.set_password('admin123')
    admin_user.save()
    print(f"✅ Admin user created: admin / admin123")
else:
    print(f"⏩ Admin user already exists")

print("\n✅✅✅ Database setup complete!")
