# Generated migration to add missing columns

from django.db import migrations, models


def add_columns_if_not_exist(apps, schema_editor):
    # Check if columns exist and add them if they don't
    with schema_editor.connection.cursor() as cursor:
        # Check and add par_level column
        cursor.execute("SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME='products_product' AND COLUMN_NAME='par_level'")
        if not cursor.fetchone():
            cursor.execute("ALTER TABLE products_product ADD COLUMN par_level DECIMAL(12, 2) DEFAULT 10")
        
        # Check and add unit_cost column
        cursor.execute("SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME='products_product' AND COLUMN_NAME='unit_cost'")
        if not cursor.fetchone():
            cursor.execute("ALTER TABLE products_product ADD COLUMN unit_cost DECIMAL(12, 2) DEFAULT 0")


class Migration(migrations.Migration):

    dependencies = [
        ('products', '0005_unit_cost_fields'),
    ]

    operations = [
        migrations.RunPython(add_columns_if_not_exist),
    ]
