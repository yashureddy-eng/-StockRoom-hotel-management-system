from django.db import migrations


def create_food_categories(apps, schema_editor):
    FoodCategory = apps.get_model('products', 'FoodCategory')
    categories = ['Starters', 'Main Course', 'Desserts', 'Beverages', 'Breads']
    for name in categories:
        FoodCategory.objects.get_or_create(name=name)


class Migration(migrations.Migration):

    dependencies = [
        ('products', '0008_seed_units'),
    ]

    operations = [
        migrations.RunPython(create_food_categories)
    ]
