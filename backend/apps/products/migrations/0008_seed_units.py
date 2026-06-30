from django.db import migrations


def create_units(apps, schema_editor):
    Unit = apps.get_model('products', 'UnitOfMeasure')
    # create base units
    units = [
        ('kilogram', 'kg', None, '1'),
        ('gram', 'g', 'kilogram', '0.001'),
        ('litre', 'L', None, '1'),
        ('millilitre', 'ml', 'litre', '0.001'),
        ('piece', 'pcs', None, '1'),
        ('dozen', 'dozen', 'piece', '12'),
        ('case', 'case', None, '1'),
    ]
    created = {}
    for name, abbr, base_name, factor in units:
        if base_name and base_name in created:
            base = created[base_name]
        else:
            base = None
        obj = Unit.objects.create(name=name, abbreviation=abbr, base_unit=base, conversion_factor=factor)
        created[name] = obj


class Migration(migrations.Migration):

    dependencies = [
        ('products', '0007_add_ingredient_models'),
    ]

    operations = [
        migrations.RunPython(create_units)
    ]
