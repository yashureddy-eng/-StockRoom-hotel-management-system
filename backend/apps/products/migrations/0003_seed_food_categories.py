from django.db import migrations

FOOD_CATEGORIES = [
    'Meat & Seafood',
    'Dairy & Eggs',
    'Vegetables & Fruits',
    'Dry Goods',
    'Spices & Condiments',
    'Beverages',
    'Bakery Items',
    'Cleaning Supplies',
]


def seed_food_categories(apps, schema_editor):
    Category = apps.get_model('products', 'Category')
    for name in FOOD_CATEGORIES:
        Category.objects.get_or_create(name=name, defaults={'description': ''})


def remove_food_categories(apps, schema_editor):
    Category = apps.get_model('products', 'Category')
    Category.objects.filter(name__in=FOOD_CATEGORIES).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('products', '0002_product_expiry_date_product_reorder_quantity_and_more'),
    ]

    operations = [
        migrations.RunPython(seed_food_categories, remove_food_categories),
    ]
