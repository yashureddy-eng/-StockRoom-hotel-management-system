from django.db import migrations, models
import django.db.models.deletion


def migrate_recipe_line_ingredient(apps, schema_editor):
    RecipeLine = apps.get_model('orders', 'RecipeLine')
    Ingredient = apps.get_model('products', 'Ingredient')
    Product = apps.get_model('products', 'Product')

    for line in RecipeLine.objects.all():
        if line.ingredient_id:
            continue

        ingredient = None
        ingredient_name = (line.ingredient_name or '').strip()
        if ingredient_name:
            ingredient = Ingredient.objects.filter(name__iexact=ingredient_name).first()

        if ingredient is None and line.product_id:
            product = Product.objects.filter(pk=line.product_id).first()
            if product:
                ingredient = Ingredient.objects.filter(name__iexact=product.name).first()

        if ingredient is None and ingredient_name:
            ingredient = Ingredient.objects.filter(name__icontains=ingredient_name).first()

        if ingredient is None and line.product_id:
            product = Product.objects.filter(pk=line.product_id).first()
            if product:
                ingredient = Ingredient.objects.filter(name__icontains=product.name).first()

        if ingredient is not None:
            RecipeLine.objects.filter(pk=line.pk).update(ingredient_id=ingredient.pk)


class Migration(migrations.Migration):

    dependencies = [
        ('orders', '0004_recipe_and_prepared'),
        ('products', '0007_add_ingredient_models'),
    ]

    operations = [
        migrations.AddField(
            model_name='recipeline',
            name='ingredient',
            field=models.ForeignKey(
                null=True,
                blank=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name='order_recipe_lines',
                to='products.ingredient',
            ),
        ),
        migrations.RunPython(migrate_recipe_line_ingredient, reverse_code=migrations.RunPython.noop),
        migrations.RemoveField(
            model_name='recipeline',
            name='ingredient_name',
        ),
    ]
