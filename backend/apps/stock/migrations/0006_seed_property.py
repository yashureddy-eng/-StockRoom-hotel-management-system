from django.db import migrations


def create_default_property(apps, schema_editor):
    Property = apps.get_model('stock', 'Property')
    Property.objects.get_or_create(code='MAIN', defaults={'name': 'Main Property', 'address': 'Default property'})


class Migration(migrations.Migration):
    dependencies = [
        ('stock', '0005_add_ledger_models'),
    ]

    operations = [
        migrations.RunPython(create_default_property)
    ]
