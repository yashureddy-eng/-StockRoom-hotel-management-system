from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):

    dependencies = [
        ('stock', '0004_unit_cost_fields'),
        ('products', '0007_add_ingredient_models'),
        ('orders', '0004_recipe_and_prepared'),
    ]

    operations = [
        migrations.CreateModel(
            name='Property',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=200)),
                ('code', models.CharField(max_length=20, unique=True)),
                ('address', models.TextField(blank=True)),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={'verbose_name_plural': 'Properties', 'ordering': ['name']},
        ),
        migrations.CreateModel(
            name='PurchaseRequest',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('is_approved', models.BooleanField(default=False)),
                ('property', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='purchase_requests', to='stock.property')),
                ('requested_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='accounts.user')),
            ],
            options={'ordering': ['-created_at']},
        ),
        migrations.CreateModel(
            name='StockLedger',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('transaction_type', models.CharField(choices=[('receive', 'Received from Supplier'), ('issue', 'Issued to Kitchen'), ('consume', 'Consumed (Recipe)'), ('waste', 'Wastage / Spoilage'), ('adjust_up', 'Adjustment (Increase)'), ('adjust_down', 'Adjustment (Decrease)'), ('return', 'Returned to Supplier')], max_length=20)),
                ('quantity_in_base_unit', models.DecimalField(max_digits=18, decimal_places=6)),
                ('quantity_entered', models.DecimalField(max_digits=12, decimal_places=4)),
                ('unit_cost', models.DecimalField(decimal_places=4, default=0, max_digits=12)),
                ('total_cost', models.DecimalField(decimal_places=2, default=0, max_digits=14)),
                ('reference', models.CharField(blank=True, max_length=200)),
                ('note', models.TextField(blank=True)),
                ('is_short_delivery', models.BooleanField(default=False)),
                ('expected_quantity', models.DecimalField(blank=True, decimal_places=4, null=True, max_digits=12)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('ingredient', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='ledger_entries', to='products.ingredient')),
                ('order_item', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='stock_deductions', to='orders.orderitem')),
                ('purchase_request', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='deliveries', to='stock.purchaserequest')),
                ('property', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='stock_ledger_entries', to='stock.property')),
                ('recorded_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='stock_entries', to='accounts.user')),
                ('unit_entered', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='ledger_entries', to='products.unitofmeasure')),
            ],
            options={'ordering': ['-created_at']},
        ),
        migrations.CreateModel(
            name='StockBalance',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('balance_in_base_unit', models.DecimalField(decimal_places=6, default=0, max_digits=18)),
                ('last_updated', models.DateTimeField(auto_now=True)),
                ('ingredient', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='balances', to='products.ingredient')),
                ('property', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='balances', to='stock.property')),
            ],
            options={'unique_together': {('property', 'ingredient')}},
        ),
        migrations.AddIndex(
            model_name='stockledger',
            index=models.Index(fields=['property', 'ingredient'], name='stock_ledger_pro_ingredient_idx'),
        ),
        migrations.AddIndex(
            model_name='stockledger',
            index=models.Index(fields=['transaction_type'], name='stock_ledger_trans_type_idx'),
        ),
        migrations.AddIndex(
            model_name='stockledger',
            index=models.Index(fields=['created_at'], name='stock_ledger_created_idx'),
        ),
    ]
