#!/usr/bin/env python
import os
import django
from decimal import Decimal

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'stockroom.settings')
django.setup()

from products.models import Product, Category, Ingredient, UnitOfMeasure, IngredientCategory
from stock.models import Property, StockLedger
from accounts.models import User

admin = User.objects.filter(username='admin').first()
if not admin:
    raise SystemExit('Admin user not found; run seed_default_users first')

property_main = Property.objects.filter(code='MAIN').first()
if not property_main:
    property_main = Property.objects.create(code='MAIN', name='Main Property')

units_map = {u.abbreviation: u for u in UnitOfMeasure.objects.all()}

created = 0
for p in Product.objects.all():
    # ensure Ingredient exists
    ing, _ = Ingredient.objects.get_or_create(
        name=p.name,
        defaults={
            'category': None,
            'base_unit': units_map.get(p.unit) or UnitOfMeasure.objects.first(),
            'cost_per_base_unit': Decimal(str(p.unit_cost or p.price or 0)),
        }
    )
    # create ledger receive entry if not exists
    qty = Decimal(str(p.current_stock or 0))
    if qty > 0:
        # Avoid duplicate: check if ledger entry exists with same ref and qty
        exists = StockLedger.objects.filter(property=property_main, ingredient=ing, quantity_entered=qty, transaction_type='receive').exists()
        if not exists:
            unit = units_map.get(p.unit) or UnitOfMeasure.objects.first()
            sl = StockLedger.objects.create(
                property=property_main,
                ingredient=ing,
                transaction_type='receive',
                quantity_entered=qty,
                unit_entered=unit,
                unit_cost=Decimal(str(p.unit_cost or p.price or 0)),
                recorded_by=admin,
            )
            created += 1

print(f'Created {created} initial ledger receive entries')
